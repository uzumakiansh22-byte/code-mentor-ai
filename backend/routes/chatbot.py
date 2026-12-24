"""
POST /api/chat - AI Mentor chatbot powered by Gemini with NVIDIA fallback.

Request body:
{
  "message": "...",
  "currentCode": "...",       // optional
  "language": "python",       // optional
  "previousAnalysis": "..."   // optional
}
"""

import logging

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator

from database.auth import AuthenticatedUser, get_optional_user
from database.client import get_user_db_client
from database.repository import DatabaseRepository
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
logger = logging.getLogger(__name__)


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
    conversation_id: str | None = Field(
        default=None,
        alias="conversationId",
        max_length=64,
        description="Optional Supabase conversation UUID for persisting authenticated chats",
    )

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("message must not be empty or whitespace only")
        return cleaned

    @field_validator("current_code", "language", "previous_analysis", "conversation_id")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        return strip_optional_field(value)


@router.post(
    "",
    summary="AI Mentor chat",
    description=(
        "Chat with the CodeMentor AI. Uses Gemini mentor mode with NVIDIA fallback. "
        "With currentCode, answers reference the user's code; "
        "without it, provides general explanations."
    ),
)
def mentor_chat(
    request: ChatRequest,
    user: AuthenticatedUser | None = Depends(get_optional_user),
) -> dict:
    """
    Flow:
        1. Validate message (required) and optional context fields
        2. Call the configured AI provider mentor_chat() with code / analysis context
        3. Persist turn for authenticated users when conversationId is provided (best-effort)
        4. Return structured JSON reply
    """
    try:
        gemini = get_gemini_service()
        response = gemini.mentor_chat(
            message=request.message,
            code=request.current_code,
            language=request.language,
            previous_analysis=request.previous_analysis,
        )
        if user is not None:
            try:
                repo = DatabaseRepository(get_user_db_client(user.access_token), user)
                cid = request.conversation_id
                if cid:
                    repo.add_message(cid, "user", request.message)
                    reply = str(response.get("data", {}).get("reply") or "").strip()
                    if reply:
                        repo.add_message(cid, "assistant", reply)
                    response["conversation_id"] = cid
                repo.log_activity(
                    activity_type="chat",
                    input_data={"conversation_id": cid, "language": request.language, "has_code": bool(request.current_code)},
                    output_data={"service": response.get("service")},
                )
            except Exception as db_exc:
                logger.warning("Could not persist chat message for user: %s", type(db_exc).__name__)
        return response
    except GeminiServiceError as exc:
        raise gemini_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error(
            "ai",
            "An unexpected error occurred in the mentor chat.",
            exc,
        ) from exc
