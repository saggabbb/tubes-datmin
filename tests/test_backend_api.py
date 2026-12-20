"""Tests for the FastAPI REST backend (`backend/main.py`)."""

from __future__ import annotations

import os

from fastapi.testclient import TestClient
import pytest

import backend.main as backend_main

client = TestClient(backend_main.app)


@pytest.fixture(autouse=True)
def _isolate_backend_cache(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        backend_main,
        "DEFAULT_INDEX_PATH",
        str(tmp_path / "api_search_index.json"),
    )
    backend_main._INDEX_MEM_CACHE["key"] = None
    backend_main._INDEX_MEM_CACHE["index"] = None
    backend_main._DOC_TEXT_CACHE.clear()


def test_health_endpoint() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["index_version"] == "1.0"
    assert len(body["config_hash"]) == 64


def test_corpus_listing_and_caching(tmp_path) -> None:
    resp = client.get("/api/corpus", params={"folder": "documents"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_docs"] == 60
    assert len(body["files"]) == 60
    assert body["rebuilt"] is True
    assert body["failed_files"] == {}

    # Second call hits cached index without rebuilding
    resp2 = client.get("/api/corpus", params={"folder": "documents"})
    assert resp2.status_code == 200
    assert resp2.json()["rebuilt"] is False

    # Empty folder + unsupported file + corrupt file handling
    custom_dir = tmp_path / "custom_docs"
    custom_dir.mkdir()
    empty_resp = client.get("/api/corpus", params={"folder": str(custom_dir)})
    assert empty_resp.status_code == 200
    assert empty_resp.json()["total_docs"] == 0
    assert "Tidak ada dokumen" in empty_resp.json()["status_message"]

    (custom_dir / "catatan.doc").write_text("lama", encoding="utf-8")
    (custom_dir / "rusak.pdf").write_bytes(b"corrupt pdf")
    (custom_dir / "valid.txt").write_text("Pemerintah mengumumkan kebijakan ekonomi.", encoding="utf-8")
    mixed_resp = client.get("/api/corpus", params={"folder": str(custom_dir)})
    assert mixed_resp.status_code == 200
    mixed = mixed_resp.json()
    assert mixed["total_docs"] == 1
    assert mixed["ignored_files"] == ["catatan.doc"]
    assert "rusak.pdf" in mixed["failed_files"]


def test_preprocess_corpus_document_and_security() -> None:
    resp = client.get(
        "/api/documents/berita_01_politik_anggaran_pendidikan.txt/preprocess",
        params={"folder": "documents"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "corpus"
    assert body["metrics"]["unique_stem_count"] > 0
    assert len(body["trace_rows"]) > 0
    assert len(body["unique_stems"]) == body["metrics"]["unique_stem_count"]

    # Path traversal rejected
    bad = client.get("/api/documents/..%2Fapp.py/preprocess", params={"folder": "documents"})
    assert bad.status_code in (400, 404)


def test_upload_preprocess_temporary_only(tmp_path) -> None:
    corpus_dir = tmp_path / "docs"
    corpus_dir.mkdir()
    (corpus_dir / "a.txt").write_text("Berita olahraga nasional.", encoding="utf-8")

    # Build corpus index first
    before = client.get("/api/corpus", params={"folder": str(corpus_dir)}).json()
    assert before["total_docs"] == 1

    # Upload temporary TXT file
    upload_resp = client.post(
        "/api/upload/preprocess",
        files={"file": ("sementara.txt", b"Pemerintah mengumumkan perbaikan kebijakan digital.", "text/plain")},
    )
    assert upload_resp.status_code == 200
    body = upload_resp.json()
    assert body["source"] == "upload_temporary"
    assert "umum" in body["stages"]["stemming"]
    assert "baik" in body["stages"]["stemming"]

    # Corpus index must remain unchanged
    after = client.get("/api/corpus", params={"folder": str(corpus_dir)}).json()
    assert after["total_docs"] == 1

    # Unsupported extension rejected with 400
    bad_ext = client.post(
        "/api/upload/preprocess",
        files={"file": ("lama.doc", b"abc", "application/msword")},
    )
    assert bad_ext.status_code == 400

    # Corrupt PDF rejected with 422
    bad_pdf = client.post(
        "/api/upload/preprocess",
        files={"file": ("rusak.pdf", b"not a valid pdf", "application/pdf")},
    )
    assert bad_pdf.status_code == 422


def test_search_and_evaluate_endpoints() -> None:
    # Blank query rejected with 400
    blank = client.post("/api/search", json={"query": "   ", "folder": "documents"})
    assert blank.status_code == 400

    # Stopword-only query returns empty_after_preprocessing flag cleanly
    stop_only = client.post(
        "/api/search",
        json={"query": "yang dan di menurut 2026", "folder": "documents"},
    )
    assert stop_only.status_code == 200
    assert stop_only.json()["query_empty_after_preprocessing"] is True
    assert stop_only.json()["results"] == []

    # Real query returns BM25 rankings
    search_resp = client.post(
        "/api/search",
        json={
            "query": "ekonomi digital umkm",
            "folder": "documents",
            "k1": 1.5,
            "b": 0.75,
            "top_n": 10,
        },
    )
    assert search_resp.status_code == 200
    data = search_resp.json()
    assert len(data["results"]) == 10
    assert "tfidf_results" not in data
    assert data["results"][0]["filename"] == "berita_38_ekonomi_digital_umkm_ekspor.docx"
    assert data["results"][0]["score"] > 0
    assert data["results"][0]["snippet"] != ""

    # Evaluate Precision & Recall for BM25
    eval_resp = client.post(
        "/api/evaluate",
        json={
            "query": "ekonomi digital umkm",
            "folder": "documents",
            "k1": 1.5,
            "b": 0.75,
            "top_n": 10,
            "relevant_docs": ["berita_38_ekonomi_digital_umkm_ekspor.docx"],
            "positive_only": True,
        },
    )
    assert eval_resp.status_code == 200
    ev = eval_resp.json()
    assert "tfidf" not in ev
    assert ev["bm25"]["tp"] == 1
    assert ev["bm25"]["recall"] == 1.0
    assert ev["bm25"]["precision"] > 0.0
