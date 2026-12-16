"""End-to-end integration tests (modules + 60-doc corpus + Streamlit AppTest)."""

from __future__ import annotations

import os
import time

import pytest
from streamlit.testing.v1 import AppTest

from modules.preprocessing import get_final_tokens, preprocess_pipeline
from modules.similarity import rank_documents
from modules.utils import load_or_build_index

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORPUS_DIR = os.path.join(BASE_DIR, "documents")
APP_PATH = os.path.join(BASE_DIR, "app.py")


def test_end_to_end_corpus_indexing_and_retrieval_performance(tmp_path) -> None:
    index_path = str(tmp_path / "corpus_index.json")

    t_start = time.perf_counter()
    index, rebuilt = load_or_build_index(CORPUS_DIR, index_path)
    build_elapsed = time.perf_counter() - t_start

    assert rebuilt is True
    assert index["total_docs"] == 60
    assert index["failed_files"] == {}
    assert build_elapsed < 30.0  # SDD Section 14 non-functional target

    # Second load should hit persistent JSON quickly
    index_cached, rebuilt_again = load_or_build_index(CORPUS_DIR, index_path)
    assert rebuilt_again is False
    assert index_cached["total_docs"] == 60

    queries_and_expected = [
        ("ekonomi digital umkm ekspor", "ekonomi_digital_umkm_ekspor"),
        ("sepak bola kualifikasi asia", "timnas_sepakbola"),
        ("telemedisin puskesmas pulau terpencil", "telemedisin_daerah_terpencil"),
        ("pengawasan dana desa korupsi", "pencegahan_korupsi_daerah"),
        ("kecerdasan buatan bahasa indonesia", "kecerdasan_buatan_indonesia"),
    ]

    for query, expected_slug in queries_and_expected:
        t_q = time.perf_counter()
        q_tokens = get_final_tokens(preprocess_pipeline(query))
        ranked = rank_documents(
            query_tokens=q_tokens,
            inverted_index=index_cached["inverted_index"],
            idf=index_cached["idf"],
            doc_lengths=index_cached["doc_lengths"],
            avgdl=index_cached["avgdl"],
            k1=1.5,
            b=0.75,
        )
        q_elapsed = time.perf_counter() - t_q

        assert q_elapsed < 2.0  # SDD Section 14 non-functional target
        assert len(ranked) == 60
        # Verify strictly descending scores
        scores = [s for _, s in ranked]
        assert scores == sorted(scores, reverse=True)
        # Expected target document should appear in top 3 with positive score
        top3_names = [name for name, score in ranked[:3] if score > 0]
        assert any(expected_slug in name for name in top3_names), (
            f"Expected '{expected_slug}' in top 3 for '{query}', got {ranked[:5]}"
        )


def test_streamlit_ui_search_and_slider_interaction(tmp_path, monkeypatch) -> None:
    # Use isolated index file path inside tmp_path so tests don't pollute repo data/
    import app as app_module

    monkeypatch.setattr(app_module, "DEFAULT_INDEX_PATH", str(tmp_path / "ui_index.json"))

    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    assert not at.exception

    # Initial empty query warning & disabled search button
    assert any("Masukkan query terlebih dahulu" in w.value for w in at.warning)
    search_btn = [b for b in at.button if b.label == "Cari"][0]
    assert search_btn.disabled is True

    # Enter query and run search
    at.text_input(key="query_text_input").set_value("ekonomi digital umkm")
    at.run()
    assert not at.exception

    search_btn = [b for b in at.button if b.label == "Cari"][0]
    assert search_btn.disabled is False
    search_btn.click().run()
    assert not at.exception

    # Locate Section 8 BM25 ranking dataframe by its exact columns
    bm25_dfs = [
        df.value
        for df in at.dataframe
        if list(df.value.columns)
        == ["Peringkat", "Nama Dokumen", "Skor BM25", "Panjang Dokumen (Token)", "Term Query Cocok"]
    ]
    assert len(bm25_dfs) == 1
    ranking_df = bm25_dfs[0]
    assert len(ranking_df) == 10
    assert ranking_df.iloc[0]["Skor BM25"] > 0
    assert any("ekonomi_digital_umkm_ekspor" in name for name in ranking_df["Nama Dokumen"].head(3))

    # Verify optional comparison panel (Section 9) also rendered TF-IDF comparison table
    tfidf_dfs = [
        df.value
        for df in at.dataframe
        if list(df.value.columns) == ["Rank", "Dokumen", "Skor Cosine", "Rank BM25"]
    ]
    assert len(tfidf_dfs) == 1
    assert tfidf_dfs[0].iloc[0]["Skor Cosine"] > 0

    # Verify optional evaluation panel (Section 10) computes Precision & Recall
    gt_target = ranking_df.iloc[0]["Nama Dokumen"]
    at.multiselect(key="ground_truth_docs").set_value([gt_target]).run()
    assert not at.exception
    eval_dfs = [
        df.value
        for df in at.dataframe
        if list(df.value.columns)
        == ["Metode", "Terambil", "Relevan (Ground Truth)", "True Positive", "Precision", "Recall"]
    ]
    assert len(eval_dfs) == 1
    assert eval_dfs[0].iloc[0]["True Positive"] == 1
    assert eval_dfs[0].iloc[0]["Recall"] == 1.0

    # Adjust b slider to 0.0 and ensure UI updates cleanly without errors
    b_slider = [s for s in at.slider if "Parameter b" in s.label][0]
    b_slider.set_value(0.0).run()
    assert not at.exception
    updated_df = [
        df.value
        for df in at.dataframe
        if list(df.value.columns)
        == ["Peringkat", "Nama Dokumen", "Skor BM25", "Panjang Dokumen (Token)", "Term Query Cocok"]
    ][0]
    assert updated_df.iloc[0]["Skor BM25"] > 0


def test_streamlit_ui_empty_folder_and_invalid_files(tmp_path, monkeypatch) -> None:
    import app as app_module

    monkeypatch.setattr(app_module, "DEFAULT_INDEX_PATH", str(tmp_path / "empty_ui_index.json"))

    empty_dir = tmp_path / "empty_docs"
    empty_dir.mkdir()

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    assert not at.exception

    # Switch folder input to empty directory
    at.text_input[0].set_value(str(empty_dir)).run()
    assert not at.exception
    assert any("Tidak ada dokumen ditemukan di folder ini" in w.value for w in at.warning)
    # Search section must be hidden when no documents exist
    assert not any(b.label == "Cari" for b in at.button)

    # Add an unsupported file and a corrupt PDF + 1 valid TXT
    (empty_dir / "catatan.doc").write_text("format lama", encoding="utf-8")
    (empty_dir / "rusak.pdf").write_bytes(b"corrupt pdf bytes")
    (empty_dir / "valid.txt").write_text("Berita ekonomi berjalan baik.", encoding="utf-8")

    at.text_input[0].set_value(str(empty_dir)).run()
    assert not at.exception
    assert any("format tidak didukung" in w.value for w in at.warning)
    assert any("gagal dibaca" in e.value for e in at.error)
    assert any(b.label == "Cari" for b in at.button)
