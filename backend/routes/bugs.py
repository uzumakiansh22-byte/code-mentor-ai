"""
POST /api/bugs — static analysis using pylint, flake8, and bandit.

Request body: { "language": "python", "code": "..." }

Response: { "bugs": [], "security": [], "style": [] }
"""

from fastapi import APIRouter, HTTPException

from routes.common import CodeRequest, internal_server_error, service_error_to_http
from utils.analyzer import get_code_analyzer
from utils.exceptions import AnalyzerError

router = APIRouter(prefix="/bugs", tags=["Bugs"])

# Analyzer-specific HTTP status mappings
ANALYZER_EXTRA_STATUS_BY_CODE: dict[str, int] = {
    "tool_not_found": 503,
    "timeout": 504,
    "parse_error": 502,
}


def analyzer_error_to_http(error: AnalyzerError) -> HTTPException:
    """Map AnalyzerError codes to HTTP status codes."""
    return service_error_to_http(
        error,
        extra_status_by_code=ANALYZER_EXTRA_STATUS_BY_CODE,
    )


@router.post(
    "",
    summary="Analyze code for bugs, security, and style issues",
    description=(
        "Run pylint (bugs), flake8 (style), and bandit (security) on the submitted code. "
        "Python is fully supported; other languages return empty lists."
    ),
)
def analyze_bugs(request: CodeRequest) -> dict:
    """
    Flow:
        1. Validate language + code (Pydantic via CodeRequest)
        2. Run CodeAnalyzer (pylint, flake8, bandit)
        3. Return { bugs, security, style }
    """
    try:
        analyzer = get_code_analyzer()
        return analyzer.analyze(code=request.code, language=request.language)
    except AnalyzerError as exc:
        raise analyzer_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error(
            "analyzer",
            "An unexpected error occurred while analyzing code.",
            exc,
        ) from exc
