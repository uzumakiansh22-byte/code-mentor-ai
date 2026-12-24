"""
POST /api/analyze — full code analysis pipeline.

Runs static analysis and configurable AI sections in parallel.
"""

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from database.auth import AuthenticatedUser, get_optional_user
from database.client import get_user_db_client
from database.repository import DatabaseRepository
from routes.common import CodeRequest, internal_server_error
from utils.analyzer import get_code_analyzer
from utils.exceptions import AnalyzerError, GeminiServiceError
from utils.gemini_service import get_gemini_service

router = APIRouter(prefix="/analyze", tags=["Analyze"])
logger = logging.getLogger(__name__)


def _extract_service_data(response: dict[str, Any]) -> dict[str, Any]:
    """Return the `data` object from an AI success envelope."""
    if response.get("success") and isinstance(response.get("data"), dict):
        return response["data"]
    return response


def _log_task_error(label: str, exc: Exception) -> None:
    """Log a task failure without aborting the whole analyze response."""
    if isinstance(exc, (GeminiServiceError, AnalyzerError)):
        logger.warning("%s task failed during /api/analyze (%s): %s", label, exc.code, exc.message)
    else:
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
    Run static analysis and configurable AI tasks concurrently.
    """
    analyzer = get_code_analyzer()
    ai_service = get_gemini_service()

    logger.info("Starting parallel /api/analyze pipeline for language=%s", language)
    analyzer_result, explain_result, interview_result, optimize_result = await asyncio.gather(
        asyncio.to_thread(analyzer.analyze, code, language),
        asyncio.to_thread(ai_service.explain_code, code, language),
        asyncio.to_thread(ai_service.generate_interview_questions, code, language),
        asyncio.to_thread(ai_service.optimize_code, code, language),
        return_exceptions=True,
    )

    errors: dict[str, str] = {}
    providers: dict[str, Any] = {
        "ai": "skipped",
        "analyzer": "failed",
    }
    section_providers: dict[str, str] = {}
    data: dict[str, Any] = {}

    if isinstance(analyzer_result, Exception):
        _log_task_error("Analyzer", analyzer_result)
        errors["analysis"] = _error_message(analyzer_result)
        data["analysis"] = _empty_bugs()
    else:
        logger.info("Analyzer succeeded for /api/analyze")
        providers["analyzer"] = "success"
        data["analysis"] = analyzer_result

    ai_errors: list[str] = []
    ai_success_count = 0

    ai_sections = (
        ("explanation", "AI explanation", explain_result, _empty_explanation),
        ("interview", "AI interview", interview_result, _empty_interview),
        ("optimization", "AI optimization", optimize_result, _empty_optimization),
    )
    for key, label, result, empty_factory in ai_sections:
        if isinstance(result, Exception):
            _log_task_error(label, result)
            ai_errors.append(f"{'interview_questions' if key == 'interview' else key}: {_error_message(result)}")
            data[key] = empty_factory()
        else:
            provider_used = str(result.get("service") or "ai")
            section_providers[key] = provider_used
            ai_success_count += 1
            data[key] = _extract_service_data(result)
            logger.info("%s succeeded for /api/analyze (provider=%s)", label, provider_used)

    providers["ai"] = "success" if ai_success_count else "failed"
    if section_providers:
        providers["ai_sections"] = section_providers

    if ai_errors:
        errors["ai"] = "; ".join(ai_errors)

    useful_result = any(
        providers[provider] == "success"
        for provider in ("analyzer", "ai")
    )
    if not useful_result:
        raise RuntimeError("Analyzer and all AI providers failed.")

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
        "Run static analysis and AI explanation, interview questions, "
        "and optimization in parallel."
    ),
)
async def analyze_code(
    request: CodeRequest,
    user: AuthenticatedUser | None = Depends(get_optional_user),
) -> dict[str, Any]:
    """
    Flow:
        1. Validate language + code (Pydantic)
        2. Run analyzer + AI provider tasks in parallel
        3. Persist result for authenticated users (best-effort)
        4. Merge into a single dashboard response
    """
    try:
        response = await _run_parallel_analysis(request.code, request.language)
        if user is not None:
            try:
                repo = DatabaseRepository(get_user_db_client(user.access_token), user)
                saved = await asyncio.to_thread(
                    repo.save_code_analysis,
                    analysis_type="full",
                    programming_language=request.language,
                    input_code=request.code,
                    result=response,
                )
                await asyncio.to_thread(
                    repo.log_activity,
                    activity_type="analysis",
                    input_data={"language": request.language, "code_length": len(request.code)},
                    output_data={
                        "analysis_id": saved.get("id"),
                        "partial": response.get("partial", False),
                        "providers": response.get("providers", {}),
                    },
                )
                response["saved_analysis_id"] = saved.get("id")
            except Exception as db_exc:
                logger.warning("Could not persist analysis for user: %s", type(db_exc).__name__)
        return response
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error in /api/analyze")
        raise internal_server_error(
            "analyze",
            "An unexpected error occurred during full code analysis.",
            exc,
        ) from exc
