"""Inverted index construction and BM25 similarity scoring."""

from __future__ import annotations

from collections import Counter
import math
from typing import Dict, Iterable, List, Tuple


def build_inverted_index(
    documents_tokens: Dict[str, List[str]],
) -> Dict[str, Dict[str, int]]:
    """Build inverted index mapping term -> {filename: term_frequency}."""
    inverted_index: Dict[str, Dict[str, int]] = {}
    for filename, tokens in documents_tokens.items():
        if not tokens:
            continue
        term_counts = Counter(tokens)
        for term, freq in term_counts.items():
            postings = inverted_index.setdefault(term, {})
            postings[filename] = int(freq)
    return inverted_index


def compute_doc_lengths(documents_tokens: Dict[str, List[str]]) -> Dict[str, int]:
    """Compute token count |D| for every document (including 0-token documents)."""
    return {filename: len(tokens) for filename, tokens in documents_tokens.items()}


def compute_avgdl(doc_lengths: Dict[str, int]) -> float:
    """Compute average document length across the corpus."""
    if not doc_lengths:
        return 0.0
    return float(sum(doc_lengths.values()) / len(doc_lengths))


def compute_idf(
    inverted_index: Dict[str, Dict[str, int]],
    total_docs: int,
) -> Dict[str, float]:
    """Compute Lucene-style smoothed BM25 IDF: ln(1 + (N - n(q) + 0.5) / (n(q) + 0.5)).

    Guarantees non-negative IDF values even when a term appears in more than N/2 documents.
    """
    if total_docs <= 0:
        return {}

    idf: Dict[str, float] = {}
    for term, postings in inverted_index.items():
        df = sum(1 for freq in postings.values() if freq > 0)
        numerator = total_docs - df + 0.5
        denominator = df + 0.5
        ratio = max(0.0, numerator / denominator)
        idf[term] = math.log(1.0 + ratio)
    return idf


def bm25_score(
    query_tokens: List[str],
    filename: str,
    inverted_index: Dict[str, Dict[str, int]],
    idf: Dict[str, float],
    doc_lengths: Dict[str, int],
    avgdl: float,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    """Compute BM25 relevance score for one document against preprocessed query tokens.

    Duplicate query terms policy:
    Every occurrence in `query_tokens` is summed directly (matching SDD Section 8
    pseudocode: `for term in query_tokens:`), meaning repeated query terms act as
    additive query-term weight (qtf).
    """
    if avgdl <= 0.0 or not query_tokens:
        return 0.0
    if filename not in doc_lengths:
        return 0.0

    doc_length = doc_lengths[filename]
    score = 0.0
    norm_factor = 1.0 - b + b * (doc_length / avgdl)

    for term in query_tokens:
        term_idf = idf.get(term)
        if term_idf is None:
            continue
        freq = inverted_index.get(term, {}).get(filename, 0)
        if freq <= 0:
            continue
        numerator = freq * (k1 + 1.0)
        denominator = freq + k1 * norm_factor
        if denominator <= 0.0:
            continue
        score += term_idf * (numerator / denominator)

    return float(score)


def rank_documents(
    query_tokens: List[str],
    inverted_index: Dict[str, Dict[str, int]],
    idf: Dict[str, float],
    doc_lengths: Dict[str, int],
    avgdl: float,
    k1: float = 1.5,
    b: float = 0.75,
) -> List[Tuple[str, float]]:
    """Score all documents in the index and sort descending by BM25 score."""
    if not doc_lengths:
        return []

    results: List[Tuple[str, float]] = [
        (
            filename,
            bm25_score(
                query_tokens=query_tokens,
                filename=filename,
                inverted_index=inverted_index,
                idf=idf,
                doc_lengths=doc_lengths,
                avgdl=avgdl,
                k1=k1,
                b=b,
            ),
        )
        for filename in doc_lengths
    ]
    results.sort(key=lambda item: (-item[1], item[0]))
    return results


def evaluate_precision_recall(
    retrieved_docs: List[str],
    relevant_docs: Iterable[str],
) -> Dict[str, float | int]:
    """Compute Precision and Recall for retrieved documents against manual ground truth."""
    retrieved_set = set(retrieved_docs)
    relevant_set = set(relevant_docs)
    tp = len(retrieved_set & relevant_set)

    precision = float(tp / len(retrieved_set)) if retrieved_set else 0.0
    recall = float(tp / len(relevant_set)) if relevant_set else 0.0

    return {
        "tp": tp,
        "retrieved_count": len(retrieved_set),
        "relevant_count": len(relevant_set),
        "precision": precision,
        "recall": recall,
    }
