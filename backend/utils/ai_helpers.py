"""
Shared helpers for provider-agnostic AI services.
"""

import json
import logging
import re
from typing import Any, Callable, TypeVar

ErrorType = TypeVar("ErrorType", bound=Exception)
logger = logging.getLogger(__name__)

_THINK_TAG_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_FENCE_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL | re.IGNORECASE)
_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")


def _try_parse_dict(text: str) -> dict[str, Any] | None:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def extract_json_object(raw_text: str) -> dict[str, Any] | None:
    """
    Extract and parse a JSON object from a model reply.

    Attempts direct parsing first so markdown fences inside JSON string values
    are preserved, then strips reasoning blocks / outer fences / surrounding prose.
    Returns None when no valid JSON object can be parsed.
    """
    if not raw_text or not raw_text.strip():
        return None

    cleaned = raw_text.strip()

    # 1. Direct parse (preserves any ``` code blocks embedded inside JSON strings).
    parsed = _try_parse_dict(cleaned)
    if parsed is not None:
        return parsed

    # 2. Remove <think>...</think> reasoning blocks if emitted by a model variant.
    without_think = _THINK_TAG_RE.sub("", cleaned).strip()
    if without_think != cleaned:
        parsed = _try_parse_dict(without_think)
        if parsed is not None:
            return parsed
        cleaned = without_think

    # 3. Extract JSON object wrapped in an outer markdown code fence.
    fence_match = _FENCE_JSON_RE.search(cleaned)
    if fence_match:
        candidate = fence_match.group(1).strip()
        parsed = _try_parse_dict(candidate)
        if parsed is not None:
            return parsed
        cleaned = candidate

    # 4. Slice between the outermost braces (handles prose before/after JSON).
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        repaired = cleaned[start : end + 1]
        parsed = _try_parse_dict(repaired)
        if parsed is not None:
            return parsed

        # 5. Last resort: strip trailing commas before } or ].
        no_trailing = _TRAILING_COMMA_RE.sub(r"\1", repaired)
        if no_trailing != repaired:
            parsed = _try_parse_dict(no_trailing)
            if parsed is not None:
                return parsed

    logger.warning("AI invalid JSON raw preview: %s", raw_text[:500])
    return None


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
        service_name: Label for error messages (e.g. "Gemini").
        default: Fallback dictionary returned when parsing fails.
    """
    fallback = default or {
        "success": False,
        "error": f"{service_name} returned invalid JSON.",
    }
    parsed = extract_json_object(raw_text)
    return parsed if parsed is not None else fallback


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
