"""
POST /api/explain - explain code using the configured AI providers.

Request body: { "language": "python", "code": "..." }
"""

from fastapi import APIRouter

from routes.common import ExplainRequest, gemini_error_to_http, internal_server_error
from utils.exceptions import GeminiServiceError
from utils.gemini_service import get_gemini_service

router = APIRouter(prefix="/explain", tags=["Explain"])


@router.post(
    "",
    summary="Explain code",
    description="Send code to Gemini with NVIDIA fallback and receive a structured explanation.",
)
def explain_code(request: ExplainRequest) -> dict:
    """
    Flow:
        1. Validate language + code (Pydantic)
        2. Call the configured AI provider via explain_code()
        3. Return explanation JSON
    """
    try:
        ai_service = get_gemini_service()
        return ai_service.explain_code(code=request.code, language=request.language)
    except GeminiServiceError as exc:
        raise gemini_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error(
            "ai",
            "An unexpected error occurred while explaining code.",
            exc,
        ) from exc
