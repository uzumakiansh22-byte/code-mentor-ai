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
    "your_gemini_api_key_here",
    "your_nvidia_api_key_here",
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
    "gemini_api_key": "GEMINI_API_KEY",
    "nvidia_api_key": "NVIDIA_API_KEY",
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
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- AI providers ---
    primary_ai_provider: str = "gemini"
    enable_ai_fallback: bool = True
    ai_request_timeout: float = Field(default=35.0, ge=5.0, le=120.0, description="Per-provider request timeout in seconds")
    gemini_api_key: str | None = Field(default=None, description="Google Gemini API key")
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    nvidia_api_key: str | None = Field(default=None, description="NVIDIA API key")
    nvidia_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"

    # --- Supabase PostgreSQL & Auth (optional at startup; required for persistent data) ---
    supabase_url: str | None = Field(default=None, description="Supabase project URL")
    supabase_anon_key: str | None = Field(default=None, description="Supabase public anon key")
    supabase_service_role_key: str | None = Field(default=None, description="Optional backend-only service role key")
    supabase_jwt_secret: str | None = Field(default=None, description="Optional legacy HS256 JWT secret")
    database_url: str | None = Field(default=None, description="Optional direct PostgreSQL URI for migration tooling")

    @property
    def supabase_configured(self) -> bool:
        """True when both SUPABASE_URL and SUPABASE_ANON_KEY are configured."""
        return bool((self.supabase_url or "").strip() and (self.supabase_anon_key or "").strip())

    @property
    def cors_origins_list(self) -> list[str]:
        """Turn 'http://a.com,http://b.com' into ['http://a.com', 'http://b.com']."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @field_validator("gemini_api_key", "nvidia_api_key", mode="before")
    @classmethod
    def validate_api_key(cls, value: str | None, info) -> str | None:
        """Normalize optional provider keys and reject obvious placeholders."""
        if value is None or not str(value).strip():
            return None
        env_name = ENV_NAMES.get(info.field_name, info.field_name.upper())
        cleaned = value.strip()
        if _is_placeholder(cleaned):
            raise ValueError(f"{env_name} still contains a placeholder value")
        if len(cleaned) < 10:
            raise ValueError(f"{env_name} looks too short — check that it is correct")

        return cleaned


def _load_env_file() -> None:
    """Load .env from the backend folder (does not override existing env vars)."""
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE, override=False)
    elif not any(key in __import__("os").environ for key in ("GEMINI_API_KEY", "NVIDIA_API_KEY")):
        raise ConfigurationError(
            f"Missing configuration file: {ENV_FILE}",
            details=[
                "Copy .env.example to .env in the backend folder",
                "Fill in GEMINI_API_KEY or NVIDIA_API_KEY",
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
        if not settings.gemini_api_key and not settings.nvidia_api_key:
            raise ConfigurationError(
                "No AI provider key is configured.",
                details=["Add GEMINI_API_KEY or NVIDIA_API_KEY to backend/.env"],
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
