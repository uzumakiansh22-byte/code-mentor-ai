"""
POST /api/optimize - optimize code using the configured AI providers.

Request body: { "language": "python", "code": "..." }
"""

from fastapi import APIRouter

from routes.common import OptimizeRequest, gemini_error_to_http, internal_server_error
from utils.exceptions import GeminiServiceError
from utils.gemini_service import get_gemini_service

router = APIRouter(prefix="/optimize", tags=["Optimize"])


@router.post(
    "",
    summary="Optimize code",
    description=(
        "Send code to Gemini with NVIDIA fallback and receive optimized code, "
        "improvements, and complexity comparison."
    ),
)
def optimize_code(request: OptimizeRequest) -> dict:
    """
    Flow:
        1. Validate language + code (Pydantic)
        2. Call the configured AI provider optimize_code()
        3. Return optimized code, improvements, and complexity comparison
    """
    try:
        gemini = get_gemini_service()
        return gemini.optimize_code(code=request.code, language=request.language)
    except GeminiServiceError as exc:
        raise gemini_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error(
            "ai",
            "An unexpected error occurred while optimizing code.",
            exc,
        ) from exc
