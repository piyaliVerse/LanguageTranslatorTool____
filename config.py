"""
core/config.py

Centralized application configuration.

All runtime settings (API keys, provider choice, limits) are loaded from
environment variables (or a local .env file) via pydantic-settings, so no
secret or environment-specific value is ever hardcoded in the source.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed application settings.

    Attributes:
        app_name: Human-readable application name, used in logs and API docs.
        environment: Deployment environment, affects logging verbosity.
        translation_provider: Which translation backend to use at runtime.
        azure_translator_key: Subscription key for Azure Translator Text API.
            Required only when translation_provider == "azure".
        azure_translator_region: Azure resource region (e.g. "eastus").
            Required only when translation_provider == "azure".
        azure_translator_endpoint: Base URL for the Azure Translator API.
        request_timeout_seconds: Max seconds to wait for a provider response.
        max_text_length: Maximum number of characters accepted per request,
            used to protect the API from abuse and excessive provider cost.
        cache_max_size: Maximum number of entries kept in the in-memory
            translation cache (implemented in Phase 2).
        log_level: Root logging level for the application.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AI Language Translator"
    environment: Literal["development", "staging", "production"] = "development"

    translation_provider: Literal["azure", "free"] = "free"

    azure_translator_key: str | None = Field(default=None)
    azure_translator_region: str | None = Field(default=None)
    azure_translator_endpoint: str = "https://api.cognitive.microsofttranslator.com"

    request_timeout_seconds: float = Field(default=10.0, gt=0)
    max_text_length: int = Field(default=5000, gt=0)
    cache_max_size: int = Field(default=512, gt=0)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("azure_translator_key", "azure_translator_region")
    @classmethod
    def _strip_blank_to_none(cls, value: str | None) -> str | None:
        """Treat empty/whitespace-only env values as unset rather than ''.

        Args:
            value: Raw string pulled from the environment, or None.

        Returns:
            None if the value is missing or blank, otherwise the stripped
            string.
        """
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    def validate_provider_credentials(self) -> None:
        """Raise a clear error early if the selected provider is misconfigured.

        This is called once at application startup so a missing API key
        fails fast with an actionable message instead of surfacing as a
        confusing error on the first translation request.

        Raises:
            ValueError: If translation_provider is "azure" but the API key
                or region has not been supplied.
        """
        if self.translation_provider == "azure":
            missing = [
                name
                for name, value in (
                    ("AZURE_TRANSLATOR_KEY", self.azure_translator_key),
                    ("AZURE_TRANSLATOR_REGION", self.azure_translator_region),
                )
                if value is None
            ]
            if missing:
                raise ValueError(
                    "translation_provider is set to 'azure' but the following "
                    f"environment variables are missing: {', '.join(missing)}. "
                    "Set them in your .env file or switch translation_provider "
                    "to 'free' for local testing without an API key."
                )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached, process-wide Settings instance.

    Using lru_cache means the .env file and environment are parsed exactly
    once per process, and every module that calls get_settings() shares the
    same immutable configuration object.

    Returns:
        The singleton Settings instance for this process.
    """
    return Settings()
