"""Unit tests for modules.preprocessing."""

from __future__ import annotations

import pytest

from modules.preprocessing import (
    CUSTOM_STOPWORDS,
    case_folding,
    get_final_tokens,
    get_preprocessing_config_hash,
    preprocess_pipeline,
    remove_stopwords,
    stem,
    tokenize,
    trace_preprocessing_tokens,
)


def test_case_folding_removes_punctuation_and_numbers() -> None:
    raw = "Pemerintah RI No. 12/2026: Ekonomi tumbuh 5,4%!"
    folded = case_folding(raw)
    assert folded == "pemerintah ri no ekonomi tumbuh"
    assert case_folding("   12345 !!!   ") == ""

    with pytest.raises(TypeError):
        case_folding(None)  # type: ignore[arg-type]


def test_tokenize_regex_handles_multiple_spaces() -> None:
    cleaned = "ekonomi   digital\tindonesia\n   berkembang"
    assert tokenize(cleaned) == ["ekonomi", "digital", "indonesia", "berkembang"]
    assert tokenize("") == []


def test_remove_stopwords_sastrawi_and_custom() -> None:
    tokens = [
        "menurut",
        "menteri",
        "ekonomi",
        "yang",
        "dilansir",
        "dikutip",
        "terkait",
        "pertumbuhan",
        "ekonomi",
    ]
    filtered = remove_stopwords(tokens)
    assert filtered == ["menteri", "ekonomi", "pertumbuhan", "ekonomi"]

    for word in CUSTOM_STOPWORDS:
        assert remove_stopwords([word]) == []


def test_stem_ecs_sastrawi_cases() -> None:
    # Includes classic ECS cases such as suffix restoration (-kan -> +k / full restore)
    words = [
        "mengumumkan",
        "perbaikan",
        "pertunjukan",
        "berkelanjutan",
        "kebijakan",
        "kesejahteraan",
        "perekonomian",
    ]
    expected = [
        "umum",
        "baik",
        "tunjuk",
        "lanjut",
        "bijak",
        "sejahtera",
        "ekonomi",
    ]
    assert stem(words) == expected
    # Call again to exercise memoization cache path
    assert stem(words) == expected


def test_preprocess_pipeline_and_get_final_tokens() -> None:
    text = "Menurut laporan 2026, pemerintah mengumumkan perbaikan kebijakan ekonomi digital."
    stages = preprocess_pipeline(text)

    assert list(stages.keys()) == ["case_folding", "tokenizing", "filtering", "stemming"]
    assert stages["case_folding"] == [
        "menurut",
        "laporan",
        "pemerintah",
        "mengumumkan",
        "perbaikan",
        "kebijakan",
        "ekonomi",
        "digital",
    ]
    assert "menurut" in stages["tokenizing"]
    assert "menurut" not in stages["filtering"]
    assert stages["stemming"] == ["lapor", "perintah", "umum", "baik", "bijak", "ekonomi", "digital"]
    assert get_final_tokens(stages) == stages["stemming"]

    with pytest.raises(KeyError):
        get_final_tokens({"filtering": ["uji"]})


def test_query_yielding_empty_tokens() -> None:
    stages = preprocess_pipeline("12345 !!! yang dan di menurut terkait")
    assert stages["stemming"] == []
    assert get_final_tokens(stages) == []


def test_config_hash_changes_with_custom_stopwords() -> None:
    h1 = get_preprocessing_config_hash()
    h2 = get_preprocessing_config_hash(custom_stopwords=list(CUSTOM_STOPWORDS) + ["tambahan"])
    assert h1 != h2


def test_trace_preprocessing_tokens_for_ui() -> None:
    rows = trace_preprocessing_tokens("Menurut 2026, perbaikan.")
    assert len(rows) == 3
    assert rows[0]["Filtering"] == "(stopword / terbuang)"
    assert rows[1]["Case Folding"] == "(dihapus)"
    assert rows[2]["Stemming (ECS)"] == "baik"
