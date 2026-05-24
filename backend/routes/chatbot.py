"""
POST /api/chat - AI Mentor chatbot powered by OpenRouter.

Request body:
{
  "message": "...",
  "currentCode": "...",       // optional
  "language": "python",       // optional
  "previousAnalysis": "..."   // optional
}
"""

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, field_validator

from routes.common import (
    MAX_ANALYSIS_LENGTH,
    MAX_CODE_LENGTH,
    MAX_LANGUAGE_LENGTH,
    MAX_MESSAGE_LENGTH,
    gemini_error_to_http,
    internal_server_error,
    strip_optional_field,
)
from utils.exceptions import GeminiServiceError
from utils.gemini_service import get_gemini_service

router = APIRouter(prefix="/chat", tags=["AI Mentor"])


class ChatRequest(BaseModel):
    """JSON body for POST /chat (supports camelCase field names from the frontend)."""

    model_config = ConfigDict(populate_by_name=True)

    message: str = Field(
        ...,
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH,
        description="User's question to the mentor",
    )
    current_code: str | None = Field(
        default=None,
        alias="currentCode",
        max_length=MAX_CODE_LENGTH,
        description="Code the user is working on (optional)",
    )
    language: str | None = Field(
        default=None,
        max_length=MAX_LANGUAGE_LENGTH,
        description="Programming language when currentCode is provided",
    )
    previous_analysis: str | None = Field(
        default=None,
        alias="previousAnalysis",
        max_length=MAX_ANALYSIS_LENGTH,
        description="Summary from a previous explain/optimize/bugs run",
    )

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("message must not be empty or whitespace only")
        return cleaned

    @field_validator("current_code", "language", "previous_analysis")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        return strip_optional_field(value)


@router.post(
    "",
    summary="AI Mentor chat",
    description=(
        "Chat with the CodeMentor AI. Uses OpenRouter mentor mode. "
        "With currentCode, answers reference the user's code; "
        "without it, provides general explanations."
    ),
)
def mentor_chat(request: ChatRequest) -> dict:
    """
    Flow:
        1. Validate message (required) and optional context fields
        2. Call OpenRouter mentor_chat() with code / analysis context
        3. Return structured JSON reply
    """
    try:
        gemini = get_gemini_service()
        return gemini.mentor_chat(
            message=request.message,
            code=request.current_code,
            language=request.language,
            previous_analysis=request.previous_analysis,
        )
    except GeminiServiceError as exc:
        raise gemini_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error(
            "gemini",
            "An unexpected error occurred in the mentor chat.",
            exc,
        ) from exc
