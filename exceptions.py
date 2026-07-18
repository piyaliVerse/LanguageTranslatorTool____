"""
utils/exceptions.py

Custom exception hierarchy for the translation service.

Using specific exception types (rather than generic Exception/ValueError
everywhere) lets the API layer map each failure mode to the correct HTTP
status code and lets calling code catch precisely what it expects.
"""


class TranslatorError(Exception):
    """Base class for all application-specific errors."""


class InvalidInputError(TranslatorError):
    """Raised when user-supplied text or language codes fail validation.

    Examples: empty text, text exceeding the configured max length,
    unsupported or malformed language codes, identical source and target
    languages.
    """


class UnsupportedLanguageError(InvalidInputError):
    """Raised when a requested language code is not in the supported set."""

    def __init__(self, language_code: str) -> None:
        """Initialize with the offending code for a clear error message.

        Args:
            language_code: The invalid ISO 639-1 code supplied by the caller.
        """
        self.language_code = language_code
        super().__init__(
            f"Unsupported language code: {language_code!r}. "
            "Call the /languages endpoint for the supported list."
        )


class TranslationProviderError(TranslatorError):
    """Raised when the underlying translation API fails or is unreachable.

    Covers network failures, timeouts, authentication failures, rate
    limiting, and malformed provider responses.
    """


class ProviderConfigurationError(TranslatorError):
    """Raised when a translation provider is selected but misconfigured.

    Example: translation_provider is 'azure' but no API key was supplied.
    """
