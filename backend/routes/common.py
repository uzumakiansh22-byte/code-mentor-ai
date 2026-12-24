"""
Shared constants, request schemas, and error helpers for API routes.
"""

from typing import Any, Protocol

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator

# Payload limits shared by code-based endpoints
MAX_CODE_LENGTH = 50_000
MAX_LANGUAGE_LENGTH = 50

# Chat-specific limits (used by chatbot route)
MAX_MESSAGE_LENGTH = 10_000
MAX_ANALYSIS_LENGTH = 20_000

# Maps service error codes to HTTP status.
BASE_STATUS_BY_CODE: dict[str, int] = {
    "invalid_input": 400,
    "invalid_parameter": 400,
    "unauthorized": 401,
    "invalid_token": 401,
    "forbidden": 403,
    "not_found": 404,
    "conflict": 409,
    "rate_limit": 429,
    "connection_error": 503,
    "provider_unavailable": 503,
    "database_not_configured": 503,
    "auth_unavailable": 503,
    "timeout": 504,
    "api_error": 502,
    "database_error": 502,
    "json_parse_error": 502,
    "empty_content": 502,
    "invalid_response": 502,
}

AI_EXTRA_STATUS_BY_CODE: dict[str, int] = {
    "blocked_response": 502,
}


class ServiceError(Protocol):
    """Protocol for service-layer errors."""

    code: str

    def to_dict(self) -> dict[str, Any]: ...


def strip_required_code_field(value: str) -> str:
    """Strip and reject empty strings (used for language and code fields)."""
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("must not be empty or whitespace only")
    return cleaned


def strip_optional_field(value: str | None) -> str | None:
    """Strip optional strings; empty after strip becomes None."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class CodeRequest(BaseModel):
    """Shared body for endpoints that accept language + code."""

    language: str = Field(
        ...,
        min_length=1,
        max_length=MAX_LANGUAGE_LENGTH,
        description="Programming language (e.g. python, javascript)",
        examples=["python"],
    )
    code: str = Field(
        ...,
        min_length=1,
        max_length=MAX_CODE_LENGTH,
        description="Source code",
    )

    @field_validator("language", "code")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        return strip_required_code_field(value)


class ExplainRequest(CodeRequest):
    """JSON body for POST /explain."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=MAX_CODE_LENGTH,
        description="Source code to explain",
    )


class OptimizeRequest(CodeRequest):
    """JSON body for POST /optimize."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=MAX_CODE_LENGTH,
        description="Source code to optimize",
    )


def service_error_to_http(
    error: ServiceError,
    *,
    extra_status_by_code: dict[str, int] | None = None,
) -> HTTPException:
    """Convert a service-layer error into a FastAPI HTTPException."""
    status_by_code = {**BASE_STATUS_BY_CODE, **(extra_status_by_code or {})}
    status_code = status_by_code.get(error.code, 500)
    return HTTPException(status_code=status_code, detail=error.to_dict())


def gemini_error_to_http(error: ServiceError) -> HTTPException:
    """Map provider errors to stable API status codes."""
    return service_error_to_http(error, extra_status_by_code=AI_EXTRA_STATUS_BY_CODE)


def internal_server_error(service: str, message: str, exc: Exception) -> HTTPException:
    """Build a consistent 500 response for unexpected route errors."""
    return HTTPException(
        status_code=500,
        detail={
            "success": False,
            "service": service,
            "error": {
                "code": "internal_error",
                "message": message,
                "details": {"type": type(exc).__name__},
            },
        },
    )
