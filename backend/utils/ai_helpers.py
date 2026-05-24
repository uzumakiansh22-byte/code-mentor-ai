"""
Shared helpers for OpenRouter-backed AI services.
"""

import json
import logging
import re
from typing import Any, Callable, TypeVar

ErrorType = TypeVar("ErrorType", bound=Exception)
logger = logging.getLogger(__name__)


def parse_json_response(
    raw_text: str,
    error_cls: Callable[..., ErrorType],
    *,
    service_name: str,
    default: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Parse JSON from a model reply; strip markdown fences if present.

    Args:
        raw_text: Raw text from the AI model.
        error_cls: Service error class.
        service_name: Label for error messages (e.g. "OpenRouter").
    """
    fallback = default or {
        "success": False,
        "error": f"{service_name} returned invalid JSON.",
    }

    if not raw_text or not raw_text.strip():
        return fallback

    cleaned = raw_text.strip()
    cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    fence_match = re.search(
        r"```(?:json)?\s*(\{.*\})\s*```",
        cleaned,
        re.DOTALL,
    )
    if fence_match:
        cleaned = fence_match.group(1)

    data: Any
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            repaired = cleaned[start : end + 1]
            try:
                data = json.loads(repaired)
            except json.JSONDecodeError:
                logger.warning("OpenRouter invalid JSON raw preview: %s", raw_text[:500])
                return fallback
        else:
            logger.warning("OpenRouter invalid JSON raw preview: %s", raw_text[:500])
            return fallback

    if not isinstance(data, dict):
        logger.warning("OpenRouter invalid JSON raw preview: %s", raw_text[:500])
        return fallback

    return data


def build_success_response(
    service: str,
    action: str,
    language: str,
    data: dict[str, Any],
) -> dict[str, Any]:
    """Build a consistent JSON success payload for AI service methods."""
    return {
        "success": True,
        "service": service,
        "action": action,
        "language": language.strip().lower(),
        "data": data,
    }


def validate_code_and_language(
    code: str,
    language: str,
    error_cls: Callable[..., ErrorType],
) -> None:
    """Validate code + language inputs for AI service methods."""
    if not code or not code.strip():
        raise error_cls(
            "Code cannot be empty.",
            code="invalid_input",
        )
    if not language or not language.strip():
        raise error_cls(
            "Programming language is required.",
            code="invalid_input",
        )


def validate_message(
    message: str,
    error_cls: Callable[..., ErrorType],
) -> None:
    """Validate a chat message for AI mentor methods."""
    if not message or not message.strip():
        raise error_cls(
            "Message cannot be empty.",
            code="invalid_input",
        )
