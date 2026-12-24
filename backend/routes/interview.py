"""
POST /api/interview - generate interview questions using the configured AI providers.

Request body: { "language": "python", "code": "..." }
"""

from fastapi import APIRouter

from routes.common import CodeRequest, gemini_error_to_http, internal_server_error
from utils.exceptions import GeminiServiceError
from utils.gemini_service import get_gemini_service

router = APIRouter(prefix="/interview", tags=["Interview"])


@router.post(
    "",
    summary="Generate interview questions",
    description="Send code to Gemini with NVIDIA fallback and receive coding interview questions.",
)
def generate_interview_questions(request: CodeRequest) -> dict:
    """
    Flow:
        1. Validate language + code (Pydantic)
        2. Call the configured AI provider via generate_interview_questions()
        3. Return structured interview questions JSON
    """
    try:
        ai_service = get_gemini_service()
        return ai_service.generate_interview_questions(code=request.code, language=request.language)
    except GeminiServiceError as exc:
        raise gemini_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error(
            "ai",
            "An unexpected error occurred while generating interview questions.",
            exc,
        ) from exc
