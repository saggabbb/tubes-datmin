"""Persistent JSON index serialization, validation, and invalidation helpers."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import tempfile
from typing import Any, Dict, Iterable, List, Optional, Tuple

from modules.file_reader import FileReadError, read_document, scan_folder
from modules.preprocessing import (
    get_final_tokens,
    get_preprocessing_config_hash,
    preprocess_pipeline,
)
from modules.similarity import (
    build_inverted_index,
    compute_avgdl,
    compute_doc_lengths,
    compute_idf,
)

INDEX_FORMAT_VERSION = "1.0"

REQUIRED_INDEX_KEYS = (
    "version",
    "built_at",
    "config_hash",
    "source_files",
    "inverted_index",
    "doc_lengths",
    "avgdl",
    "idf",
    "total_docs",
)


class CorruptedIndexError(ValueError):
    """Raised when a saved index file is malformed JSON or fails schema validation."""


def validate_index(index: Any) -> Dict[str, Any]:
    """Validate structure, version, and field types of a search index dictionary."""
    if not isinstance(index, dict):
        raise CorruptedIndexError("Struktur index harus berupa objek JSON (dict).")

    missing = [key for key in REQUIRED_INDEX_KEYS if key not in index]
    if missing:
        raise CorruptedIndexError(f"Index tidak valid, kunci hilang: {', '.join(missing)}")

    if index["version"] != INDEX_FORMAT_VERSION:
        raise CorruptedIndexError(
            f"Versi format index tidak cocok: '{index['version']}' != '{INDEX_FORMAT_VERSION}'."
        )

    if not isinstance(index["built_at"], str) or not index["built_at"]:
        raise CorruptedIndexError("Field 'built_at' harus berupa string tidak kosong.")

    if not isinstance(index["config_hash"], str) or not index["config_hash"]:
        raise CorruptedIndexError("Field 'config_hash' harus berupa string tidak kosong.")

    source_files = index["source_files"]
    if not isinstance(source_files, dict):
        raise CorruptedIndexError("Field 'source_files' harus berupa dict.")
    for fname, meta in source_files.items():
        if not isinstance(fname, str) or not isinstance(meta, dict):
            raise CorruptedIndexError("Entri 'source_files' tidak valid.")
        if not isinstance(meta.get("size"), int) or isinstance(meta.get("size"), bool):
            raise CorruptedIndexError(f"Metadata 'size' tidak valid untuk '{fname}'.")
        if not isinstance(meta.get("mtime"), (int, float)) or isinstance(meta.get("mtime"), bool):
            raise CorruptedIndexError(f"Metadata 'mtime' tidak valid untuk '{fname}'.")

    inverted_index = index["inverted_index"]
    if not isinstance(inverted_index, dict):
        raise CorruptedIndexError("Field 'inverted_index' harus berupa dict.")
    for term, postings in inverted_index.items():
        if not isinstance(term, str) or not isinstance(postings, dict):
            raise CorruptedIndexError("Entri 'inverted_index' tidak valid.")
        for fname, freq in postings.items():
            if not isinstance(fname, str) or not isinstance(freq, int) or isinstance(freq, bool) or freq < 0:
                raise CorruptedIndexError(f"Frekuensi posting tidak valid untuk term '{term}'.")

    doc_lengths = index["doc_lengths"]
    if not isinstance(doc_lengths, dict):
        raise CorruptedIndexError("Field 'doc_lengths' harus berupa dict.")
    for fname, length in doc_lengths.items():
        if not isinstance(fname, str) or not isinstance(length, int) or isinstance(length, bool) or length < 0:
            raise CorruptedIndexError(f"Panjang dokumen tidak valid untuk '{fname}'.")

    avgdl = index["avgdl"]
    if not isinstance(avgdl, (int, float)) or isinstance(avgdl, bool) or avgdl < 0:
        raise CorruptedIndexError("Field 'avgdl' harus berupa angka non-negatif.")

    idf = index["idf"]
    if not isinstance(idf, dict):
        raise CorruptedIndexError("Field 'idf' harus berupa dict.")
    for term, value in idf.items():
        if not isinstance(term, str) or not isinstance(value, (int, float)) or isinstance(value, bool):
            raise CorruptedIndexError(f"Nilai IDF tidak valid untuk term '{term}'.")

    total_docs = index["total_docs"]
    if not isinstance(total_docs, int) or isinstance(total_docs, bool) or total_docs < 0:
        raise CorruptedIndexError("Field 'total_docs' harus berupa integer non-negatif.")
    if total_docs != len(doc_lengths):
        raise CorruptedIndexError(
            f"Inkonsistensi index: total_docs ({total_docs}) != len(doc_lengths) ({len(doc_lengths)})."
        )

    return index


def save_index(index: Dict[str, Any], path: str) -> None:
    """Validate and atomically persist search index dictionary to a JSON file."""
    validate_index(index)
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(prefix=".idx_", suffix=".tmp", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(index, handle, indent=2, ensure_ascii=False)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def load_index(path: str) -> Dict[str, Any]:
    """Load and validate search index from a JSON file."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File index tidak ditemukan: '{path}'")

    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
        raise CorruptedIndexError(f"File index JSON rusak atau tidak dapat dibaca: {exc}") from exc

    return validate_index(data)


def is_index_valid(
    index: Dict[str, Any],
    current_source_files: Dict[str, Dict[str, Any]],
    current_config_hash: str,
    expected_folder: Optional[str] = None,
) -> bool:
    """Check whether loaded index matches current folder metadata, config hash, and schema."""
    try:
        validate_index(index)
    except CorruptedIndexError:
        return False

    if index["config_hash"] != current_config_hash:
        return False

    if expected_folder is not None:
        stored_folder = index.get("folder_path")
        if stored_folder != os.path.abspath(expected_folder):
            return False

    saved_sources = index["source_files"]
    if set(saved_sources.keys()) != set(current_source_files.keys()):
        return False

    for fname, current_meta in current_source_files.items():
        saved_meta = saved_sources[fname]
        if saved_meta["size"] != current_meta["size"]:
            return False
        if abs(float(saved_meta["mtime"]) - float(current_meta["mtime"])) > 1e-6:
            return False

    return True


def build_search_index(
    folder_path: str,
    custom_stopwords: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """Scan folder, read and preprocess all valid documents, and build BM25 index."""
    scan = scan_folder(folder_path)
    valid_files: List[str] = scan["valid_files"]
    ignored_files: List[str] = scan["ignored_files"]
    file_metadata = scan["file_metadata"]

    source_files: Dict[str, Dict[str, Any]] = {
        fname: {"size": meta["size"], "mtime": meta["mtime"]}
        for fname, meta in file_metadata.items()
    }

    documents_tokens: Dict[str, List[str]] = {}
    failed_files: Dict[str, str] = {}

    for fname in valid_files:
        full_path = os.path.join(folder_path, fname)
        try:
            raw_text = read_document(full_path)
            stages = preprocess_pipeline(raw_text, custom_stopwords=custom_stopwords)
            documents_tokens[fname] = get_final_tokens(stages)
        except (FileReadError, OSError, ValueError) as exc:
            failed_files[fname] = str(exc)

    inverted_index = build_inverted_index(documents_tokens)
    doc_lengths = compute_doc_lengths(documents_tokens)
    avgdl = compute_avgdl(doc_lengths)
    total_docs = len(doc_lengths)
    idf = compute_idf(inverted_index, total_docs)

    return {
        "version": INDEX_FORMAT_VERSION,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config_hash": get_preprocessing_config_hash(custom_stopwords=custom_stopwords),
        "folder_path": os.path.abspath(folder_path),
        "source_files": source_files,
        "failed_files": failed_files,
        "ignored_files": ignored_files,
        "inverted_index": inverted_index,
        "doc_lengths": doc_lengths,
        "avgdl": avgdl,
        "idf": idf,
        "total_docs": total_docs,
    }


def load_or_build_index(
    folder_path: str,
    index_path: str,
    custom_stopwords: Optional[Iterable[str]] = None,
) -> Tuple[Dict[str, Any], bool]:
    """Load persisted index if valid, otherwise rebuild and persist to index_path.

    Returns (index_dict, rebuilt) where rebuilt is True if index was freshly built.
    """
    scan = scan_folder(folder_path)
    current_source_files = {
        fname: {"size": meta["size"], "mtime": meta["mtime"]}
        for fname, meta in scan["file_metadata"].items()
    }
    current_config_hash = get_preprocessing_config_hash(custom_stopwords=custom_stopwords)

    try:
        existing = load_index(index_path)
        if is_index_valid(
            existing,
            current_source_files=current_source_files,
            current_config_hash=current_config_hash,
            expected_folder=folder_path,
        ):
            # Sync ignored_files list even when valid docs didn't change
            existing["ignored_files"] = scan["ignored_files"]
            return existing, False
    except (FileNotFoundError, CorruptedIndexError):
        pass

    fresh_index = build_search_index(folder_path, custom_stopwords=custom_stopwords)
    save_index(fresh_index, index_path)
    return fresh_index, True
