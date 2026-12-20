"""FastAPI REST API wrapping the core ECS + BM25 modules in `modules/`."""

from __future__ import annotations

from collections import Counter
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.schemas import (
    CorpusFileItem,
    CorpusResponse,
    EvaluateRequest,
    HealthResponse,
    SearchRequest,
)
from modules.file_reader import (
    FileReadError,
    UnsupportedFormatError,
    read_document,
    read_document_bytes,
    scan_folder,
)
from modules.preprocessing import (
    get_final_tokens,
    get_preprocessing_config_hash,
    get_sastrawi_version,
    preprocess_pipeline,
    trace_preprocessing_tokens,
)
from modules.similarity import (
    evaluate_precision_recall,
    rank_documents,
)
from modules.utils import (
    INDEX_FORMAT_VERSION,
    build_search_index,
    load_or_build_index,
    save_index,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INDEX_PATH = os.path.join(BASE_DIR, "data", "search_index.json")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB guard (SDD target ~5 MB per news article)

_INDEX_MEM_CACHE: Dict[str, Any] = {"key": None, "index": None}
_DOC_TEXT_CACHE: Dict[Tuple[str, int, float], str] = {}


def _get_cors_origins() -> List[str]:
    env_origins = os.environ.get("CORS_ORIGINS", "").strip()
    if env_origins:
        return [o.strip() for o in env_origins.split(",") if o.strip()]
    return [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


app = FastAPI(
    title="Sistem Temu Balik Dokumen Berita — ECS + BM25 API",
    description=(
        "REST API backend untuk ekstraksi dokumen (PDF/DOCX/TXT), preprocessing "
        "(Case Folding, Tokenizing, Stopword Filtering, Stemming ECS via Sastrawi), "
        "inverted index persisten, pemeringkatan BM25, dan evaluasi Precision/Recall."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _resolve_folder(folder: str) -> str:
    cleaned = (folder or "documents").strip() or "documents"
    resolved = (
        os.path.abspath(cleaned)
        if os.path.isabs(cleaned)
        else os.path.abspath(os.path.join(BASE_DIR, cleaned))
    )
    if not os.path.exists(resolved):
        raise HTTPException(status_code=404, detail=f"Folder tidak ditemukan: '{cleaned}'")
    if not os.path.isdir(resolved):
        raise HTTPException(status_code=400, detail=f"Path bukan direktori: '{cleaned}'")
    return resolved


def _get_index_file_stamp(index_path: str) -> Tuple[bool, float, int]:
    if not os.path.isfile(index_path):
        return (False, 0.0, 0)
    stat = os.stat(index_path)
    return (True, float(stat.st_mtime), int(stat.st_size))


def _load_or_build_cached_index(
    folder_path: str,
    force_refresh: bool = False,
) -> Tuple[Dict[str, Any], bool, Dict[str, Any]]:
    scan = scan_folder(folder_path)
    folder_signature = tuple(
        (fname, meta["size"], meta["mtime"])
        for fname, meta in sorted(scan["file_metadata"].items())
    )
    config_hash = get_preprocessing_config_hash()
    index_stamp = _get_index_file_stamp(DEFAULT_INDEX_PATH)
    cache_key = (folder_path, folder_signature, config_hash, index_stamp)

    if not force_refresh and _INDEX_MEM_CACHE["key"] == cache_key and _INDEX_MEM_CACHE["index"] is not None:
        cached = dict(_INDEX_MEM_CACHE["index"])
        cached["ignored_files"] = scan["ignored_files"]
        return cached, False, scan

    if force_refresh:
        index_data = build_search_index(folder_path)
        save_index(index_data, DEFAULT_INDEX_PATH)
        rebuilt = True
    else:
        index_data, rebuilt = load_or_build_index(
            folder_path=folder_path,
            index_path=DEFAULT_INDEX_PATH,
        )

    new_stamp = _get_index_file_stamp(DEFAULT_INDEX_PATH)
    _INDEX_MEM_CACHE["key"] = (folder_path, folder_signature, config_hash, new_stamp)
    _INDEX_MEM_CACHE["index"] = index_data
    return index_data, rebuilt, scan


def _read_cached_doc_text(file_path: str, size: int, mtime: float) -> str:
    key = (file_path, size, mtime)
    cached = _DOC_TEXT_CACHE.get(key)
    if cached is not None:
        return cached
    text = read_document(file_path)
    if len(_DOC_TEXT_CACHE) > 256:
        _DOC_TEXT_CACHE.clear()
    _DOC_TEXT_CACHE[key] = text
    return text


def _build_preprocess_payload(
    filename: str,
    raw_text: str,
    source: str,
    notice: Optional[str] = None,
) -> Dict[str, Any]:
    stages = preprocess_pipeline(raw_text)
    trace_rows = trace_preprocessing_tokens(raw_text)
    final_tokens = get_final_tokens(stages)
    stem_counts = Counter(final_tokens)
    sorted_stems = sorted(stem_counts.items(), key=lambda item: (-item[1], item[0]))

    payload: Dict[str, Any] = {
        "filename": filename,
        "source": source,
        "raw_text": raw_text,
        "metrics": {
            "token_count_raw": len(stages["tokenizing"]),
            "token_count_filtered": len(stages["filtering"]),
            "token_count_stemmed": len(final_tokens),
            "unique_stem_count": len(stem_counts),
        },
        "stages": stages,
        "trace_rows": [
            {
                "original": row["Token Asli"],
                "case_folding": row["Case Folding"],
                "tokenizing": row["Tokenizing"],
                "filtering": row["Filtering"],
                "stemming": row["Stemming (ECS)"],
            }
            for row in trace_rows
        ],
        "unique_stems": [
            {"stem": term, "frequency": freq}
            for term, freq in sorted_stems
        ],
    }
    if notice:
        payload["notice"] = notice
    return payload


@app.get("/api/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return backend health, Sastrawi version, and current preprocessing config hash."""
    return HealthResponse(
        status="ok",
        sastrawi_version=get_sastrawi_version(),
        config_hash=get_preprocessing_config_hash(),
        index_version=INDEX_FORMAT_VERSION,
    )


@app.get("/api/corpus", response_model=CorpusResponse)
def get_corpus(
    folder: str = Query(default="documents", description="Folder korpus dokumen"),
    force_refresh: bool = Query(default=False, description="Paksa bangun ulang index"),
) -> CorpusResponse:
    """Scan folder, validate/build persistent search index, and return file metadata."""
    resolved_folder = _resolve_folder(folder)
    index_data, rebuilt, scan = _load_or_build_cached_index(
        resolved_folder, force_refresh=force_refresh
    )

    failed_files: Dict[str, str] = index_data.get("failed_files", {})
    doc_lengths: Dict[str, int] = index_data.get("doc_lengths", {})
    file_items: List[CorpusFileItem] = []

    for fname in scan["valid_files"]:
        meta = scan["file_metadata"][fname]
        is_failed = fname in failed_files
        file_items.append(
            CorpusFileItem(
                filename=fname,
                ext=meta["ext"].upper(),
                size=meta["size"],
                mtime=meta["mtime"],
                token_count=None if is_failed else doc_lengths.get(fname),
                failed=is_failed,
                error=failed_files.get(fname),
            )
        )

    if index_data["total_docs"] == 0 and not scan["valid_files"]:
        status_message = "Tidak ada dokumen ditemukan di folder ini."
    elif rebuilt:
        status_message = "Index baru dibangun dan disimpan ke file JSON persisten."
    else:
        status_message = "Index dimuat dari file JSON persisten (valid)."

    return CorpusResponse(
        folder_path=resolved_folder,
        rebuilt=rebuilt,
        status_message=status_message,
        version=index_data["version"],
        built_at=index_data["built_at"],
        config_hash=index_data["config_hash"],
        total_docs=index_data["total_docs"],
        avgdl=float(index_data["avgdl"]),
        files=file_items,
        ignored_files=scan["ignored_files"],
        failed_files=failed_files,
    )


@app.get("/api/documents/{filename}/preprocess")
def preprocess_corpus_document(
    filename: str,
    folder: str = Query(default="documents", description="Folder korpus dokumen"),
) -> Dict[str, Any]:
    """Read a valid document from the corpus folder and return full preprocessing details."""
    if os.path.basename(filename) != filename or filename in ("", ".", ".."):
        raise HTTPException(status_code=400, detail="Nama file tidak valid.")

    resolved_folder = _resolve_folder(folder)
    scan = scan_folder(resolved_folder)
    if filename not in scan["file_metadata"]:
        raise HTTPException(
            status_code=404,
            detail=f"Dokumen '{filename}' tidak ditemukan pada folder korpus.",
        )

    meta = scan["file_metadata"][filename]
    file_path = os.path.join(resolved_folder, filename)
    try:
        raw_text = _read_cached_doc_text(file_path, meta["size"], meta["mtime"])
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileReadError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return _build_preprocess_payload(
        filename=filename,
        raw_text=raw_text,
        source="corpus",
    )


@app.post("/api/upload/preprocess")
async def preprocess_uploaded_document(
    file: UploadFile = File(...),
) -> Dict[str, Any]:
    """Preview and preprocess an uploaded file in memory without indexing it persistently."""
    filename = os.path.basename(file.filename or "")
    if not filename:
        raise HTTPException(status_code=400, detail="Nama file unggahan kosong.")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Ukuran file melebihi batas maksimal 10 MB.",
        )

    try:
        raw_text = read_document_bytes(file_bytes, filename)
    except UnsupportedFormatError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileReadError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return _build_preprocess_payload(
        filename=filename,
        raw_text=raw_text,
        source="upload_temporary",
        notice=(
            "File unggahan diproses sementara untuk pratinjau preprocessing saja "
            "dan tidak dimasukkan ke index pencarian persisten."
        ),
    )


@app.post("/api/search")
def search_documents(payload: SearchRequest) -> Dict[str, Any]:
    """Run BM25 ranking against the indexed corpus."""
    query_text = payload.query.strip()
    if not query_text:
        raise HTTPException(status_code=400, detail="Masukkan query terlebih dahulu.")

    t_start = time.perf_counter()
    resolved_folder = _resolve_folder(payload.folder)
    index_data, _, scan = _load_or_build_cached_index(resolved_folder)

    if index_data["total_docs"] == 0:
        raise HTTPException(
            status_code=400,
            detail="Tidak ada dokumen terindeks di folder ini untuk dilakukan pencarian.",
        )

    query_stages = preprocess_pipeline(query_text)
    query_tokens = get_final_tokens(query_stages)

    if not query_tokens:
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        return {
            "query": query_text,
            "folder_path": resolved_folder,
            "parameters": {"k1": payload.k1, "b": payload.b, "top_n": payload.top_n},
            "query_stages": query_stages,
            "query_tokens": [],
            "query_empty_after_preprocessing": True,
            "warning": (
                "Query tidak menghasilkan kata dasar setelah stopword removal/pembersihan. "
                "Coba gunakan kata kunci yang lebih spesifik."
            ),
            "total_docs": index_data["total_docs"],
            "avgdl": index_data["avgdl"],
            "positive_count": 0,
            "elapsed_ms": round(elapsed_ms, 2),
            "results": [],
        }

    inverted_index = index_data["inverted_index"]
    idf = index_data["idf"]
    doc_lengths = index_data["doc_lengths"]
    avgdl = float(index_data["avgdl"])

    ranked = rank_documents(
        query_tokens=query_tokens,
        inverted_index=inverted_index,
        idf=idf,
        doc_lengths=doc_lengths,
        avgdl=avgdl,
        k1=payload.k1,
        b=payload.b,
    )

    unique_query_terms = list(dict.fromkeys(query_tokens))
    meta_map = scan["file_metadata"]
    effective_top_n = min(payload.top_n, len(ranked))

    results = []
    for rank_idx, (fname, score) in enumerate(ranked[:effective_top_n], start=1):
        matched_terms = [
            {"term": term, "freq": inverted_index[term][fname]}
            for term in unique_query_terms
            if fname in inverted_index.get(term, {})
        ]
        snippet = ""
        if score > 0.0 and fname in meta_map:
            meta = meta_map[fname]
            try:
                raw_text = _read_cached_doc_text(
                    os.path.join(resolved_folder, fname),
                    meta["size"],
                    meta["mtime"],
                )
                flat = " ".join(raw_text.split())
                snippet = flat[:320] + ("..." if len(flat) > 320 else "")
            except (FileReadError, FileNotFoundError):
                snippet = ""

        results.append(
            {
                "rank": rank_idx,
                "filename": fname,
                "ext": meta_map[fname]["ext"].upper() if fname in meta_map else "",
                "score": round(score, 6),
                "doc_length": doc_lengths.get(fname, 0),
                "matched_terms": matched_terms,
                "snippet": snippet,
            }
        )

    positive_count = sum(1 for _, score in ranked if score > 0.0)
    elapsed_ms = (time.perf_counter() - t_start) * 1000.0

    return {
        "query": query_text,
        "folder_path": resolved_folder,
        "parameters": {"k1": payload.k1, "b": payload.b, "top_n": effective_top_n},
        "query_stages": query_stages,
        "query_tokens": query_tokens,
        "query_empty_after_preprocessing": False,
        "warning": None,
        "total_docs": index_data["total_docs"],
        "avgdl": avgdl,
        "positive_count": positive_count,
        "elapsed_ms": round(elapsed_ms, 2),
        "results": results,
    }


@app.post("/api/evaluate")
def evaluate_retrieval(payload: EvaluateRequest) -> Dict[str, Any]:
    """Compute Precision & Recall for BM25 against manual ground truth."""
    query_text = payload.query.strip()
    if not query_text:
        raise HTTPException(status_code=400, detail="Masukkan query terlebih dahulu.")
    if not payload.relevant_docs:
        raise HTTPException(
            status_code=400,
            detail="Pilih minimal satu dokumen relevan (ground truth).",
        )

    resolved_folder = _resolve_folder(payload.folder)
    index_data, _, _ = _load_or_build_cached_index(resolved_folder)
    if index_data["total_docs"] == 0:
        raise HTTPException(status_code=400, detail="Korpus kosong.")

    query_tokens = get_final_tokens(preprocess_pipeline(query_text))
    if not query_tokens:
        raise HTTPException(
            status_code=400,
            detail="Query tidak menghasilkan token valid setelah preprocessing.",
        )

    ranked_bm25 = rank_documents(
        query_tokens=query_tokens,
        inverted_index=index_data["inverted_index"],
        idf=index_data["idf"],
        doc_lengths=index_data["doc_lengths"],
        avgdl=float(index_data["avgdl"]),
        k1=payload.k1,
        b=payload.b,
    )

    k = min(payload.top_n, len(ranked_bm25))
    if payload.positive_only:
        bm25_retrieved = [fname for fname, score in ranked_bm25[:k] if score > 0.0]
    else:
        bm25_retrieved = [fname for fname, _ in ranked_bm25[:k]]

    bm25_metrics = evaluate_precision_recall(bm25_retrieved, payload.relevant_docs)

    return {
        "query": query_text,
        "top_n": k,
        "positive_only": payload.positive_only,
        "bm25": {
            **bm25_metrics,
            "precision": round(float(bm25_metrics["precision"]), 4),
            "recall": round(float(bm25_metrics["recall"]), 4),
        },
    }
