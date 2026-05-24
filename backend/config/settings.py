"""
Application settings loaded from a .env file via python-dotenv.

Copy .env.example to .env in the backend folder and fill in your keys.
"""

import logging
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from config.exceptions import ConfigurationError

logger = logging.getLogger(__name__)

# backend/ directory (parent of config/)
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

# Obvious placeholders that should not be used in production
_PLACEHOLDER_VALUES = {
    "",
    "changeme",
    "your_api_key",
    "your_openrouter_api_key",
    "your_openrouter_api_key_here",
    "your_key_here",
    "xxx",
}


def _is_placeholder(value: str) -> bool:
    """Detect common placeholder patterns from .env.example."""
    lower = value.strip().lower()
    if lower in _PLACEHOLDER_VALUES:
        return True
    if lower.startswith("your_") and ("key" in lower or "here" in lower):
        return True
    return False

# Map Python field names → .env variable names (for error messages)
ENV_NAMES = {
    "openrouter_api_key": "OPENROUTER_API_KEY",
    "mongodb_uri": "MONGODB_URI",
}


class Settings(BaseSettings):
    """All config values can be set in .env or the system environment."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "CodeMentor AI"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    api_prefix: str = "/api"
    cors_origins: str = "http://localhost:5173"

    # --- Secrets (required) ---
    openrouter_api_key: str = Field(
        ...,
        min_length=1,
        description="OpenRouter API key",
    )

    # --- Database (optional until history feature is implemented) ---
    mongodb_uri: str | None = Field(
        default=None,
        description="MongoDB connection URI (optional)",
    )

    # --- OpenRouter ---
    ai_provider: str = "OpenRouter"
    openrouter_model: str = "openrouter/free"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    @property
    def cors_origins_list(self) -> list[str]:
        """Turn 'http://a.com,http://b.com' into ['http://a.com', 'http://b.com']."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def mongodb_enabled(self) -> bool:
        """True when a usable MongoDB URI is configured."""
        return bool(self.mongodb_uri)

    @field_validator("mongodb_uri", mode="before")
    @classmethod
    def empty_mongodb_to_none(cls, value: str | None) -> str | None:
        """Treat missing or blank MONGODB_URI as not configured."""
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("openrouter_api_key")
    @classmethod
    def validate_api_key(cls, value: str, info) -> str:
        """Ensure API keys are present and not placeholder text."""
        env_name = ENV_NAMES.get(info.field_name, info.field_name.upper())
        cleaned = value.strip()

        if not cleaned:
            raise ValueError(f"{env_name} is required and cannot be empty")

        if _is_placeholder(cleaned):
            raise ValueError(f"{env_name} still contains a placeholder value")

        if len(cleaned) < 10:
            raise ValueError(f"{env_name} looks too short — check that it is correct")

        return cleaned

    @field_validator("mongodb_uri")
    @classmethod
    def validate_mongodb_uri(cls, value: str | None) -> str | None:
        """Validate MongoDB URI when provided; ignore placeholders."""
        if value is None:
            return None

        cleaned = value.strip()
        if not cleaned:
            return None

        if _is_placeholder(cleaned):
            logger.warning(
                "MONGODB_URI contains a placeholder value — "
                "MongoDB history is disabled."
            )
            return None

        valid_prefixes = ("mongodb://", "mongodb+srv://")
        if not cleaned.startswith(valid_prefixes):
            logger.warning(
                "MONGODB_URI must start with mongodb:// or mongodb+srv:// — "
                "MongoDB history is disabled."
            )
            return None

        return cleaned


def _load_env_file() -> None:
    """Load .env from the backend folder (does not override existing env vars)."""
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE, override=False)
    elif not any(
        key in __import__("os").environ
        for key in ("OPENROUTER_API_KEY",)
    ):
        raise ConfigurationError(
            f"Missing configuration file: {ENV_FILE}",
            details=[
                "Copy .env.example to .env in the backend folder",
                "Fill in OPENROUTER_API_KEY",
            ],
        )


def _format_validation_error(exc: ValidationError) -> ConfigurationError:
    """Convert Pydantic errors into a single readable ConfigurationError."""
    details: list[str] = []

    for error in exc.errors():
        field_path = error.get("loc", ())
        field_name = str(field_path[-1]) if field_path else "unknown"
        env_name = ENV_NAMES.get(field_name, field_name.upper())
        message = error.get("msg", "invalid value")
        details.append(f"{env_name}: {message}")

    return ConfigurationError(
        "Invalid configuration. Review your .env file or environment variables.",
        details=details,
    )


@lru_cache
def get_settings() -> Settings:
    """
    Load, validate, and return application settings.

    Raises ConfigurationError with clear messages if anything is wrong.
    """
    try:
        _load_env_file()
        settings = Settings()
        if not settings.mongodb_enabled:
            logger.warning(
                "MONGODB_URI is not configured — analysis history persistence "
                "is disabled. Add MONGODB_URI to .env when MongoDB is ready."
            )
        return settings
    except ConfigurationError:
        raise
    except ValidationError as exc:
        raise _format_validation_error(exc) from exc
    except Exception as exc:
        raise ConfigurationError(
            "Unexpected error while loading configuration.",
            details=[str(exc)],
        ) from exc
