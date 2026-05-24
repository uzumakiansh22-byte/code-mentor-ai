"""
POST /api/analyze — full code analysis pipeline.

Runs static analysis and OpenRouter AI sections in parallel.
"""

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, HTTPException

from routes.common import CodeRequest, internal_server_error
from utils.analyzer import get_code_analyzer
from utils.exceptions import AnalyzerError, GeminiServiceError
from utils.gemini_service import get_gemini_service

router = APIRouter(prefix="/analyze", tags=["Analyze"])
logger = logging.getLogger(__name__)


def _extract_service_data(response: dict[str, Any]) -> dict[str, Any]:
    """Return the `data` object from an OpenRouter success envelope."""
    if response.get("success") and isinstance(response.get("data"), dict):
        return response["data"]
    return response


def _log_task_error(label: str, exc: Exception) -> None:
    """Log a task failure without aborting the whole analyze response."""
    logger.error(
        "%s task failed during /api/analyze",
        label,
        exc_info=(type(exc), exc, exc.__traceback__),
    )


def _error_message(exc: Exception) -> str:
    """Return a useful, client-safe error message."""
    if isinstance(exc, GeminiServiceError):
        return exc.message
    if isinstance(exc, AnalyzerError):
        return exc.message
    return f"{type(exc).__name__}: {exc}"


def _empty_bugs() -> dict[str, list[dict[str, Any]]]:
    return {"bugs": [], "security": [], "style": []}


def _empty_explanation() -> dict[str, Any]:
    return {
        "summary": "",
        "how_it_works": "",
        "key_concepts": [],
        "tips": [],
    }


def _empty_interview() -> dict[str, Any]:
    return {
        "success": False,
        "count": 0,
        "questions": [],
        "error": "No interview questions generated.",
    }


def _empty_optimization() -> dict[str, Any]:
    return {
        "optimized_code": "",
        "difficulty_level": "",
        "flowchart_syntax": "",
        "improvements": [],
        "complexity_comparison": {
            "original": {"time": "", "space": "", "notes": ""},
            "optimized": {"time": "", "space": "", "notes": ""},
            "verdict": "",
        },
    }


async def _run_parallel_analysis(code: str, language: str) -> dict[str, Any]:
    """
    Run analyzer and OpenRouter tasks concurrently.

    All four operations are independent and can execute in parallel.
    """
    analyzer = get_code_analyzer()
    gemini = get_gemini_service()

    logger.info("Analyzer starts for /api/analyze")
    analyzer_task = asyncio.to_thread(analyzer.analyze, code, language)

    try:
        analyzer_result = await analyzer_task
    except Exception as exc:
        analyzer_result = exc

    errors: dict[str, str] = {}
    providers = {
        "openrouter": "skipped",
        "analyzer": "failed",
    }

    data: dict[str, Any] = {}

    if isinstance(analyzer_result, Exception):
        _log_task_error("Analyzer", analyzer_result)
        errors["analysis"] = _error_message(analyzer_result)
        data["analysis"] = _empty_bugs()
    else:
        logger.info("Analyzer succeeded for /api/analyze")
        providers["analyzer"] = "success"
        data["analysis"] = analyzer_result

    openrouter_errors: list[str] = []
    openrouter_success_count = 0

    logger.info("OpenRouter explanation starts for /api/analyze")
    try:
        explain_result = await asyncio.to_thread(gemini.explain_code, code, language)
    except Exception as exc:
        explain_result = exc

    if isinstance(explain_result, Exception):
        _log_task_error("OpenRouter explanation", explain_result)
        openrouter_errors.append(f"explanation: {_error_message(explain_result)}")
        data["explanation"] = _empty_explanation()
    else:
        logger.info("OpenRouter explanation succeeded for /api/analyze")
        openrouter_success_count += 1
        data["explanation"] = _extract_service_data(explain_result)

    logger.info("OpenRouter interview starts for /api/analyze")
    try:
        interview_result = await asyncio.to_thread(
            gemini.generate_interview_questions,
            code,
            language,
        )
    except Exception as exc:
        interview_result = exc

    if isinstance(interview_result, Exception):
        _log_task_error("OpenRouter interview", interview_result)
        openrouter_errors.append(f"interview_questions: {_error_message(interview_result)}")
        data["interview"] = _empty_interview()
    else:
        logger.info("OpenRouter interview succeeded for /api/analyze")
        openrouter_success_count += 1
        data["interview"] = _extract_service_data(interview_result)
        logger.info("Interview payload: %s", data["interview"])

    logger.info("OpenRouter optimization starts for /api/analyze")
    try:
        optimize_result = await asyncio.to_thread(gemini.optimize_code, code, language)
    except Exception as exc:
        optimize_result = exc

    if isinstance(optimize_result, Exception):
        _log_task_error("OpenRouter optimization", optimize_result)
        logger.info("OpenRouter failed for /api/analyze")
        providers["openrouter"] = "failed"
        errors["openrouter"] = _error_message(optimize_result)
        data["optimization"] = _empty_optimization()
    else:
        logger.info("OpenRouter succeeded for /api/analyze")
        openrouter_success_count += 1
        data["optimization"] = _extract_service_data(optimize_result)

    if openrouter_success_count:
        providers["openrouter"] = "success"
    else:
        providers["openrouter"] = "failed"

    if openrouter_errors:
        errors["openrouter"] = "; ".join(openrouter_errors)

    useful_result = any(
        providers[provider] == "success"
        for provider in ("analyzer", "openrouter")
    )
    if not useful_result:
        raise RuntimeError("Analyzer and OpenRouter all failed.")

    partial = bool(errors)

    return {
        "success": True,
        "partial": partial,
        "data": data,
        "errors": errors,
        "providers": providers,
        # Backward-compatible fields used by the current frontend.
        "explanation": data["explanation"],
        "bugs": data["analysis"],
        "optimization": data["optimization"],
        "interview_questions": data["interview"],
    }


@router.post(
    "",
    summary="Full code analysis",
    description=(
        "Run static analysis and OpenRouter explanation, interview questions, "
        "and optimization in parallel."
    ),
)
async def analyze_code(request: CodeRequest) -> dict[str, Any]:
    """
    Flow:
        1. Validate language + code (Pydantic)
        2. Run analyzer + OpenRouter concurrently
        3. Merge into a single dashboard response
    """
    try:
        return await _run_parallel_analysis(request.code, request.language)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error in /api/analyze")
        raise internal_server_error(
            "analyze",
            "An unexpected error occurred during full code analysis.",
            exc,
        ) from exc
