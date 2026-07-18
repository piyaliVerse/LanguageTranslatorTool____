"""
utils/text_preprocessing.py

Input validation and normalization for translation requests.

This module is the "data pipeline" stage of this project: rather than
preprocessing a training dataset, it validates and cleans each incoming
piece of user text and language-pair selection before it is ever sent to
a translation provider. Centralizing this logic ensures the same rules
apply whether the request comes from the REST API, the Streamlit UI, or
a test.
"""

import unicodedata

from app.core.logging_config import get_logger
from app.utils.exceptions import InvalidInputError, UnsupportedLanguageError
from app.utils.languages import is_supported_source, is_supported_target

logger = get_logger(__name__)


def normalize_text(raw_text: str) -> str:
    """Clean and normalize raw user input text.

    Steps performed:
        1. Unicode NFC normalization (combines decomposed characters, e.g.
           accents typed as a separate combining character).
        2. Strip leading/trailing whitespace.
        3. Collapse internal runs of whitespace to a single space, while
           preserving explicit newlines the user typed (so multi-line
           input like an address or poem is not mangled).

    Args:
        raw_text: The unprocessed text exactly as submitted by the user.

    Returns:
        The normalized text.
    """
    normalized = unicodedata.normalize("NFC", raw_text)
    lines = normalized.split("\n")
    collapsed_lines = [" ".join(line.split()) for line in lines]
    return "\n".join(collapsed_lines).strip()


def validate_text(text: str, max_length: int) -> str:
    """Validate and normalize the text to be translated.

    Args:
        text: Raw input text from the user.
        max_length: Maximum allowed character count (post-normalization),
            typically sourced from Settings.max_text_length.

    Returns:
        The normalized, validated text, ready to send to a provider.

    Raises:
        InvalidInputError: If the text is empty after normalization, or
            exceeds max_length characters.
    """
    if text is None:
        raise InvalidInputError("Text to translate must not be None.")

    normalized = normalize_text(text)

    if not normalized:
        raise InvalidInputError("Text to translate must not be empty or whitespace-only.")

    if len(normalized) > max_length:
        raise InvalidInputError(
            f"Text length ({len(normalized)} characters) exceeds the maximum "
            f"allowed length of {max_length} characters."
        )

    return normalized


def validate_language_pair(source_lang: str, target_lang: str) -> tuple[str, str]:
    """Validate a source/target language pair.

    Args:
        source_lang: ISO 639-1 code, or "auto" to request language detection.
        target_lang: ISO 639-1 code identifying the desired output language.

    Returns:
        A (source_lang, target_lang) tuple with both codes lowercased.

    Raises:
        UnsupportedLanguageError: If either code is not in the supported
            registry, or if target_lang is "auto" (invalid as a target).
        InvalidInputError: If source_lang and target_lang are identical
            and neither is "auto" (translating a language into itself).
    """
    source_normalized = source_lang.strip().lower()
    target_normalized = target_lang.strip().lower()

    if not is_supported_source(source_normalized):
        raise UnsupportedLanguageError(source_lang)

    if not is_supported_target(target_normalized):
        raise UnsupportedLanguageError(target_lang)

    if source_normalized == target_normalized:
        raise InvalidInputError(
            "Source and target languages must differ "
            f"(both were {source_normalized!r})."
        )

    logger.debug(
        "Validated language pair: source=%s target=%s",
        source_normalized,
        target_normalized,
    )
    return source_normalized, target_normalized
