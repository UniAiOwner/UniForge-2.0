from __future__ import annotations

from unimemory.retriever import UnifiedRetriever


def test_analyze_query_preserves_hindi_devanagari_words_and_marks() -> None:
    assert UnifiedRetriever.analyze_query("नमस्ते दुनिया में UniForge") == [
        "नमस्ते",
        "दुनिया",
        "में",
        "UniForge",
    ]


def test_analyze_query_supports_mixed_scripts_and_arabic() -> None:
    assert UnifiedRetriever.analyze_query("हिंदी English retrieval مرحبا بالعالم") == [
        "हिंदी",
        "English",
        "retrieval",
        "مرحبا",
        "بالعالم",
    ]


def test_analyze_query_normalizes_and_deduplicates_unicode_tokens() -> None:
    assert UnifiedRetriever.analyze_query("UniForge UNIFORGE प्रोजेक्ट_नाम") == [
        "UniForge",
        "प्रोजेक्ट_नाम",
    ]


def test_analyze_query_respects_non_positive_token_limit() -> None:
    assert UnifiedRetriever.analyze_query("Hindi हिंदी", max_tokens=0) == []
