"""Unit tests for modules.utils persistent JSON indexing and invalidation."""

from __future__ import annotations

import os
import time

import pytest

from modules.preprocessing import CUSTOM_STOPWORDS
from modules.utils import (
    CorruptedIndexError,
    load_index,
    load_or_build_index,
    save_index,
)


def test_index_lifecycle_create_load_add_modify_delete(tmp_path) -> None:
    corpus_dir = tmp_path / "docs"
    corpus_dir.mkdir()
    index_path = str(tmp_path / "index" / "search_index.json")

    doc1 = corpus_dir / "doc1.txt"
    doc2 = corpus_dir / "doc2.txt"
    doc1.write_text("Pemerintah mengumumkan kebijakan ekonomi digital.", encoding="utf-8")
    doc2.write_text("Tim nasional sepak bola menggelar pemusatan latihan.", encoding="utf-8")

    # 1. First build
    idx1, rebuilt1 = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt1 is True
    assert idx1["total_docs"] == 2
    assert os.path.isfile(index_path)

    # 2. Load cached index without changes
    idx2, rebuilt2 = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt2 is False
    assert idx2["built_at"] == idx1["built_at"]
    assert idx2["total_docs"] == 2

    # 3. New document added -> invalidates & rebuilds
    doc3 = corpus_dir / "doc3.txt"
    doc3.write_text("Rumah sakit menguji kecerdasan buatan radiologi.", encoding="utf-8")
    idx3, rebuilt3 = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt3 is True
    assert idx3["total_docs"] == 3
    assert "doc3.txt" in idx3["doc_lengths"]

    # 4. Document modified (ensure mtime/size changes) -> invalidates & rebuilds
    time.sleep(0.02)
    doc1.write_text(
        "Pemerintah mengumumkan kebijakan ekonomi digital dan ekspor UMKM nasional.",
        encoding="utf-8",
    )
    idx4, rebuilt4 = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt4 is True
    assert "ekspor" in idx4["inverted_index"]

    # 5. Document deleted -> invalidates & rebuilds
    doc2.unlink()
    idx5, rebuilt5 = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt5 is True
    assert idx5["total_docs"] == 2
    assert "doc2.txt" not in idx5["doc_lengths"]


def test_config_change_invalidates_index(tmp_path) -> None:
    corpus_dir = tmp_path / "docs"
    corpus_dir.mkdir()
    index_path = str(tmp_path / "search_index.json")

    (corpus_dir / "doc1.txt").write_text("Laporan ekonomi digital nasional.", encoding="utf-8")

    idx1, rebuilt1 = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt1 is True
    assert "lapor" in idx1["inverted_index"]

    # Adding "laporan" as custom stopword changes config_hash and triggers rebuild
    idx2, rebuilt2 = load_or_build_index(
        str(corpus_dir),
        index_path,
        custom_stopwords=list(CUSTOM_STOPWORDS) + ["laporan"],
    )
    assert rebuilt2 is True
    assert idx2["config_hash"] != idx1["config_hash"]
    assert "lapor" not in idx2["inverted_index"]


def test_corrupt_index_json_detected_and_rebuilt(tmp_path) -> None:
    corpus_dir = tmp_path / "docs"
    corpus_dir.mkdir()
    (corpus_dir / "doc1.txt").write_text("Berita teknologi informasi.", encoding="utf-8")
    index_path = tmp_path / "search_index.json"

    # Malformed JSON
    index_path.write_text("{corrupt json", encoding="utf-8")
    with pytest.raises(CorruptedIndexError):
        load_index(str(index_path))

    idx_rebuilt, rebuilt = load_or_build_index(str(corpus_dir), str(index_path))
    assert rebuilt is True
    assert idx_rebuilt["total_docs"] == 1

    # Valid JSON but invalid schema/missing keys
    index_path.write_text('{"version": "1.0"}', encoding="utf-8")
    with pytest.raises(CorruptedIndexError):
        load_index(str(index_path))

    # Validation check on save_index as well
    with pytest.raises(CorruptedIndexError):
        save_index({"version": "1.0"}, str(index_path))

    with pytest.raises(FileNotFoundError):
        load_index(str(tmp_path / "missing.json"))


def test_corrupt_document_in_folder_is_skipped_not_fatal(tmp_path) -> None:
    corpus_dir = tmp_path / "docs"
    corpus_dir.mkdir()
    (corpus_dir / "valid.txt").write_text("Berita ekonomi berjalan lancar.", encoding="utf-8")
    (corpus_dir / "rusak.pdf").write_bytes(b"not a real pdf")
    index_path = str(tmp_path / "search_index.json")

    idx, rebuilt = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt is True
    assert idx["total_docs"] == 1
    assert "valid.txt" in idx["doc_lengths"]
    assert "rusak.pdf" in idx["failed_files"]

    # Second load remains cached while preserving failed_files warning info
    idx2, rebuilt2 = load_or_build_index(str(corpus_dir), index_path)
    assert rebuilt2 is False
    assert "rusak.pdf" in idx2["failed_files"]
