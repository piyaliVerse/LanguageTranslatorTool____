"""
tests/test_text_preprocessing.py

Unit tests for app.utils.text_preprocessing.

Run with: pytest backend/tests/test_text_preprocessing.py -v
"""

import pytest

from app.utils.exceptions import InvalidInputError, UnsupportedLanguageError
from app.utils.text_preprocessing import (
    normalize_text,
    validate_language_pair,
    validate_text,
)


class TestNormalizeText:
    def test_strips_leading_and_trailing_whitespace(self) -> None:
        assert normalize_text("   hello world   ") == "hello world"

    def test_collapses_internal_whitespace(self) -> None:
        assert normalize_text("hello    my    friend") == "hello my friend"

    def test_preserves_explicit_newlines(self) -> None:
        assert normalize_text("line one\nline two") == "line one\nline two"

    def test_collapses_whitespace_within_each_line(self) -> None:
        assert normalize_text("line   one\n line   two ") == "line one\nline two"

    def test_empty_string_normalizes_to_empty(self) -> None:
        assert normalize_text("   ") == ""


class TestValidateText:
    def test_valid_text_passes_through_normalized(self) -> None:
        assert validate_text("  Hello there  ", max_length=100) == "Hello there"

    def test_empty_text_raises(self) -> None:
        with pytest.raises(InvalidInputError):
            validate_text("", max_length=100)

    def test_whitespace_only_text_raises(self) -> None:
        with pytest.raises(InvalidInputError):
            validate_text("     ", max_length=100)

    def test_none_text_raises(self) -> None:
        with pytest.raises(InvalidInputError):
            validate_text(None, max_length=100)  # type: ignore[arg-type]

    def test_text_over_max_length_raises(self) -> None:
        with pytest.raises(InvalidInputError):
            validate_text("a" * 10, max_length=5)

    def test_text_at_exact_max_length_passes(self) -> None:
        text = "a" * 5
        assert validate_text(text, max_length=5) == text


class TestValidateLanguagePair:
    def test_valid_pair_returns_lowercased_codes(self) -> None:
        assert validate_language_pair("EN", "Fr") == ("en", "fr")

    def test_auto_source_is_allowed(self) -> None:
        assert validate_language_pair("auto", "es") == ("auto", "es")

    def test_unsupported_source_raises(self) -> None:
        with pytest.raises(UnsupportedLanguageError):
            validate_language_pair("xx", "en")

    def test_unsupported_target_raises(self) -> None:
        with pytest.raises(UnsupportedLanguageError):
            validate_language_pair("en", "xx")

    def test_auto_as_target_raises(self) -> None:
        with pytest.raises(UnsupportedLanguageError):
            validate_language_pair("en", "auto")

    def test_identical_source_and_target_raises(self) -> None:
        with pytest.raises(InvalidInputError):
            validate_language_pair("en", "en")

    def test_identical_source_and_target_case_insensitive_raises(self) -> None:
        with pytest.raises(InvalidInputError):
            validate_language_pair("EN", "en")
