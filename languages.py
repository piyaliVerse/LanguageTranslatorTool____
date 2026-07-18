"""
utils/languages.py

Registry of supported languages.

This list intentionally covers the languages guaranteed to be supported by
both major providers targeted in this project (Azure Translator and Google
Translate), so switching providers in Phase 2 never breaks a language the
UI already offers. Extend SUPPORTED_LANGUAGES if you confirm a provider
supports additional codes.
"""

from typing import Final

# Maps ISO 639-1 code -> human-readable display name.
SUPPORTED_LANGUAGES: Final[dict[str, str]] = {
    "auto": "Detect language",
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "nl": "Dutch",
    "ru": "Russian",
    "zh": "Chinese (Simplified)",
    "ja": "Japanese",
    "ko": "Korean",
    "ar": "Arabic",
    "hi": "Hindi",
    "bn": "Bengali",
    "ur": "Urdu",
    "tr": "Turkish",
    "vi": "Vietnamese",
    "th": "Thai",
    "pl": "Polish",
    "sv": "Swedish",
    "el": "Greek",
    "he": "Hebrew",
    "id": "Indonesian",
    "ta": "Tamil",
    "te": "Telugu",
    "mr": "Marathi",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "kn": "Kannada",
    "ml": "Malayalam",
}

# "auto" is a valid *source* selection (auto-detect) but is never a valid
# target: you cannot translate "into" auto-detect.
TARGET_LANGUAGES: Final[dict[str, str]] = {
    code: name for code, name in SUPPORTED_LANGUAGES.items() if code != "auto"
}


def is_supported_source(code: str) -> bool:
    """Check whether a code is a valid source language (including "auto").

    Args:
        code: ISO 639-1 language code to check, case-insensitive.

    Returns:
        True if the code is recognized as a source language.
    """
    return code.lower() in SUPPORTED_LANGUAGES


def is_supported_target(code: str) -> bool:
    """Check whether a code is a valid target language (excludes "auto").

    Args:
        code: ISO 639-1 language code to check, case-insensitive.

    Returns:
        True if the code is recognized as a target language.
    """
    return code.lower() in TARGET_LANGUAGES
