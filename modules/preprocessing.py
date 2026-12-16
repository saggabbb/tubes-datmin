"""Indonesian text preprocessing pipeline using Sastrawi stopwords and ECS stemmer."""

from __future__ import annotations

from functools import lru_cache
import hashlib
from importlib import metadata
import json
import re
from typing import Dict, FrozenSet, Iterable, List, Optional, Tuple

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

PIPELINE_ORDER: Tuple[str, ...] = (
    "case_folding",
    "tokenizing",
    "filtering",
    "stemming",
)

CUSTOM_STOPWORDS: Tuple[str, ...] = (
    "menurut",
    "diketahui",
    "dikutip",
    "dilansir",
    "disebutkan",
    "diberitakan",
    "sebagaimana",
    "tersebut",
    "kata",
    "ujar",
    "terkait",
)

_TOKEN_REGEX = re.compile(r"\w+")
_NON_LETTER_SPACE_REGEX = re.compile(r"[^a-z\s]")
_MULTI_SPACE_REGEX = re.compile(r"\s+")

_STEM_CACHE: Dict[str, str] = {}


@lru_cache(maxsize=1)
def _get_sastrawi_base_stopwords() -> FrozenSet[str]:
    return frozenset(StopWordRemoverFactory().get_stop_words())


@lru_cache(maxsize=1)
def _get_sastrawi_stemmer():
    """Return singleton Sastrawi ECS stemmer instance.

    Note: PySastrawi 1.2.1 implements Nazief & Adriani + Confix Stripping (CS) +
    Enhanced Confix Stripping (ECS loop_pengembalian_akhiran) + Sastrawi rules.
    """
    return StemmerFactory().create_stemmer()


def get_sastrawi_version() -> str:
    """Return installed PySastrawi distribution version string."""
    try:
        return metadata.version("PySastrawi")
    except metadata.PackageNotFoundError:
        return "unknown"


def get_stopword_set(custom_stopwords: Optional[Iterable[str]] = None) -> FrozenSet[str]:
    """Return combined Sastrawi base stopwords and custom news stopwords."""
    extra = CUSTOM_STOPWORDS if custom_stopwords is None else tuple(custom_stopwords)
    normalized_extra = {word.strip().lower() for word in extra if word and word.strip()}
    return _get_sastrawi_base_stopwords() | frozenset(normalized_extra)


def get_preprocessing_config_hash(
    custom_stopwords: Optional[Iterable[str]] = None,
) -> str:
    """Compute SHA-256 hash of custom stopwords, PySastrawi version, and pipeline order."""
    extra = CUSTOM_STOPWORDS if custom_stopwords is None else tuple(custom_stopwords)
    payload = {
        "custom_stopwords": sorted({w.strip().lower() for w in extra if w and w.strip()}),
        "sastrawi_version": get_sastrawi_version(),
        "pipeline_order": list(PIPELINE_ORDER),
    }
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def case_folding(text: str) -> str:
    """Lowercase text and remove characters other than letters and spaces."""
    if not isinstance(text, str):
        raise TypeError("Input text untuk case_folding harus bertipe str.")
    lowered = text.lower()
    letters_only = _NON_LETTER_SPACE_REGEX.sub(" ", lowered)
    return _MULTI_SPACE_REGEX.sub(" ", letters_only).strip()


def tokenize(text: str) -> List[str]:
    """Split cleaned text into tokens using regex \\w+."""
    if not isinstance(text, str):
        raise TypeError("Input text untuk tokenize harus bertipe str.")
    return _TOKEN_REGEX.findall(text)


def remove_stopwords(
    tokens: List[str],
    custom_stopwords: Optional[Iterable[str]] = None,
) -> List[str]:
    """Filter out Indonesian Sastrawi and custom news stopwords while preserving order."""
    stopwords = get_stopword_set(custom_stopwords)
    return [token for token in tokens if token and token not in stopwords]


def stem(tokens: List[str]) -> List[str]:
    """Stem tokens to base words using Sastrawi (ECS) with unique-token memoization."""
    stemmer = _get_sastrawi_stemmer()
    stemmed_tokens: List[str] = []
    for token in tokens:
        if not token:
            continue
        cached = _STEM_CACHE.get(token)
        if cached is None:
            cached = stemmer.stem(token).strip()
            _STEM_CACHE[token] = cached
        if cached:
            stemmed_tokens.append(cached)
    return stemmed_tokens


def preprocess_pipeline(
    text: str,
    custom_stopwords: Optional[Iterable[str]] = None,
) -> Dict[str, List[str]]:
    """Run full preprocessing pipeline in fixed order and return per-stage outputs."""
    folded_text = case_folding(text)
    tokens = tokenize(folded_text)
    filtered_tokens = remove_stopwords(tokens, custom_stopwords=custom_stopwords)
    stemmed_tokens = stem(filtered_tokens)

    return {
        "case_folding": folded_text.split() if folded_text else [],
        "tokenizing": tokens,
        "filtering": filtered_tokens,
        "stemming": stemmed_tokens,
    }


def get_final_tokens(stages: Dict[str, List[str]]) -> List[str]:
    """Extract final stemmed tokens from preprocess_pipeline output."""
    if "stemming" not in stages:
        raise KeyError("Output preprocessing tidak memiliki kunci 'stemming'.")
    return list(stages["stemming"])


def trace_preprocessing_tokens(
    text: str,
    custom_stopwords: Optional[Iterable[str]] = None,
) -> List[Dict[str, str]]:
    """Trace each raw whitespace token across all four preprocessing stages for UI display."""
    rows: List[Dict[str, str]] = []
    for raw_token in text.split():
        folded = case_folding(raw_token)
        tokenized = tokenize(folded)
        filtered = remove_stopwords(tokenized, custom_stopwords=custom_stopwords)
        stemmed = stem(filtered)
        rows.append(
            {
                "Token Asli": raw_token,
                "Case Folding": folded if folded else "(dihapus)",
                "Tokenizing": ", ".join(tokenized) if tokenized else "-",
                "Filtering": ", ".join(filtered) if filtered else "(stopword / terbuang)",
                "Stemming (ECS)": ", ".join(stemmed) if stemmed else "-",
            }
        )
    return rows
