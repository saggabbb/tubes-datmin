"""Unit tests for modules.similarity including manual BM25 verification."""

from __future__ import annotations

import math

import pytest

from modules.similarity import (
    bm25_score,
    build_inverted_index,
    compute_avgdl,
    compute_doc_lengths,
    compute_idf,
    evaluate_precision_recall,
    rank_documents,
    rank_tfidf_cosine,
)


@pytest.fixture()
def small_corpus_tokens() -> dict[str, list[str]]:
    return {
        "d1.txt": ["ekonomi", "digital", "tumbuh", "ekonomi"],  # len = 4
        "d2.txt": ["ekonomi", "rakyat"],                        # len = 2
        "d3.txt": ["olahraga", "nasional", "sehat"],            # len = 3
    }


def test_doc_lengths_and_avgdl(small_corpus_tokens) -> None:
    doc_lengths = compute_doc_lengths(small_corpus_tokens)
    assert doc_lengths == {"d1.txt": 4, "d2.txt": 2, "d3.txt": 3}
    assert compute_avgdl(doc_lengths) == pytest.approx(3.0)
    assert compute_avgdl({}) == 0.0


def test_smoothed_idf_manual_and_non_negative(small_corpus_tokens) -> None:
    inv = build_inverted_index(small_corpus_tokens)
    idf = compute_idf(inv, total_docs=len(small_corpus_tokens))

    # n("ekonomi") = 2, N = 3 -> ln(1 + (3 - 2 + 0.5) / (2 + 0.5)) = ln(1.6)
    assert idf["ekonomi"] == pytest.approx(math.log(1.6))
    # n("digital") = 1, N = 3 -> ln(1 + (3 - 1 + 0.5) / (1 + 0.5)) = ln(8/3)
    assert idf["digital"] == pytest.approx(math.log(1.0 + 2.5 / 1.5))

    # Even when term appears in ALL documents (df == N), smoothed IDF remains > 0
    all_docs_inv = {"umum": {"a.txt": 1, "b.txt": 1, "c.txt": 1}}
    all_docs_idf = compute_idf(all_docs_inv, total_docs=3)
    assert all_docs_idf["umum"] == pytest.approx(math.log(1.0 + 0.5 / 3.5))
    assert all_docs_idf["umum"] > 0.0
    assert compute_idf(inv, total_docs=0) == {}


def test_bm25_matches_manual_calculation(small_corpus_tokens) -> None:
    inv = build_inverted_index(small_corpus_tokens)
    doc_lengths = compute_doc_lengths(small_corpus_tokens)
    avgdl = compute_avgdl(doc_lengths)
    idf = compute_idf(inv, total_docs=len(small_corpus_tokens))

    k1 = 1.5
    b = 0.75
    query = ["ekonomi", "digital"]

    # Manual calculation for d1.txt (|D|=4, avgdl=3)
    idf_ekonomi = math.log(1.0 + (3 - 2 + 0.5) / (2 + 0.5))
    idf_digital = math.log(1.0 + (3 - 1 + 0.5) / (1 + 0.5))
    norm_d1 = 1.0 - b + b * (4.0 / 3.0)
    expected_d1 = (
        idf_ekonomi * (2 * (k1 + 1)) / (2 + k1 * norm_d1)
        + idf_digital * (1 * (k1 + 1)) / (1 + k1 * norm_d1)
    )

    # Manual calculation for d2.txt (|D|=2, avgdl=3)
    norm_d2 = 1.0 - b + b * (2.0 / 3.0)
    expected_d2 = idf_ekonomi * (1 * (k1 + 1)) / (1 + k1 * norm_d2)

    assert bm25_score(query, "d1.txt", inv, idf, doc_lengths, avgdl, k1, b) == pytest.approx(
        expected_d1
    )
    assert bm25_score(query, "d2.txt", inv, idf, doc_lengths, avgdl, k1, b) == pytest.approx(
        expected_d2
    )
    assert bm25_score(query, "d3.txt", inv, idf, doc_lengths, avgdl, k1, b) == 0.0

    ranked = rank_documents(query, inv, idf, doc_lengths, avgdl, k1, b)
    assert [name for name, _ in ranked] == ["d1.txt", "d2.txt", "d3.txt"]
    assert ranked[0][1] == pytest.approx(expected_d1)
    assert ranked[1][1] == pytest.approx(expected_d2)
    assert ranked[2][1] == 0.0


def test_bm25_repeated_query_terms_policy(small_corpus_tokens) -> None:
    inv = build_inverted_index(small_corpus_tokens)
    doc_lengths = compute_doc_lengths(small_corpus_tokens)
    avgdl = compute_avgdl(doc_lengths)
    idf = compute_idf(inv, total_docs=len(small_corpus_tokens))

    single = bm25_score(["ekonomi"], "d1.txt", inv, idf, doc_lengths, avgdl, 1.5, 0.75)
    repeated = bm25_score(["ekonomi", "ekonomi"], "d1.txt", inv, idf, doc_lengths, avgdl, 1.5, 0.75)
    assert repeated == pytest.approx(2.0 * single)


def test_bm25_length_normalization_parameter_b() -> None:
    corpus = {
        "short.txt": ["ai", "berita"],                  # len = 2
        "long.txt": ["ai", "berita", "satu", "dua", "tiga", "empat"],  # len = 6
    }
    inv = build_inverted_index(corpus)
    doc_lengths = compute_doc_lengths(corpus)
    avgdl = compute_avgdl(doc_lengths)
    idf = compute_idf(inv, total_docs=2)

    # With b=0, length normalization is disabled -> identical f produces identical score
    s_short_b0 = bm25_score(["ai"], "short.txt", inv, idf, doc_lengths, avgdl, k1=1.5, b=0.0)
    s_long_b0 = bm25_score(["ai"], "long.txt", inv, idf, doc_lengths, avgdl, k1=1.5, b=0.0)
    assert s_short_b0 == pytest.approx(s_long_b0)

    # With b=0.75, shorter document scores higher
    s_short_b75 = bm25_score(["ai"], "short.txt", inv, idf, doc_lengths, avgdl, k1=1.5, b=0.75)
    s_long_b75 = bm25_score(["ai"], "long.txt", inv, idf, doc_lengths, avgdl, k1=1.5, b=0.75)
    assert s_short_b75 > s_long_b75


def test_bm25_empty_doc_empty_corpus_and_empty_query() -> None:
    corpus = {
        "valid.txt": ["berita", "ekonomi"],
        "kosong.txt": [],
    }
    inv = build_inverted_index(corpus)
    doc_lengths = compute_doc_lengths(corpus)
    avgdl = compute_avgdl(doc_lengths)
    idf = compute_idf(inv, total_docs=len(corpus))

    assert doc_lengths["kosong.txt"] == 0
    assert bm25_score(["ekonomi"], "kosong.txt", inv, idf, doc_lengths, avgdl, 1.5, 0.75) == 0.0
    assert bm25_score([], "valid.txt", inv, idf, doc_lengths, avgdl, 1.5, 0.75) == 0.0

    # Empty corpus guard (avgdl == 0)
    assert bm25_score(["ekonomi"], "valid.txt", {}, {}, {}, 0.0, 1.5, 0.75) == 0.0
    assert rank_documents(["ekonomi"], {}, {}, {}, 0.0, 1.5, 0.75) == []


def test_tfidf_cosine_and_precision_recall(small_corpus_tokens) -> None:
    inv = build_inverted_index(small_corpus_tokens)
    doc_lengths = compute_doc_lengths(small_corpus_tokens)

    tfidf_ranked = rank_tfidf_cosine(["ekonomi", "digital"], inv, doc_lengths)
    assert [name for name, _ in tfidf_ranked] == ["d1.txt", "d2.txt", "d3.txt"]
    assert 0.0 < tfidf_ranked[1][1] < tfidf_ranked[0][1] <= 1.0
    assert tfidf_ranked[2][1] == 0.0
    assert rank_tfidf_cosine([], inv, doc_lengths)[0][1] == 0.0
    assert rank_tfidf_cosine(["ekonomi"], {}, {}) == []

    metrics = evaluate_precision_recall(["d1.txt", "d2.txt", "d3.txt"], ["d1.txt", "d4.txt"])
    assert metrics["tp"] == 1
    assert metrics["precision"] == pytest.approx(1.0 / 3.0)
    assert metrics["recall"] == pytest.approx(0.5)
    assert evaluate_precision_recall([], ["d1.txt"])["precision"] == 0.0
    assert evaluate_precision_recall(["d1.txt"], [])["recall"] == 0.0
