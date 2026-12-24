"""
Central place to register all API routers on the FastAPI app.

Add new route modules here when you create them.
"""

from fastapi import APIRouter, FastAPI

from config.settings import get_settings
from routes import (
    analyze,
    bugs,
    chatbot,
    conversations,
    explain,
    health,
    history,
    interview,
    optimize,
)


def register_routes(app: FastAPI) -> None:
    """
    Attach every route module to the application.

    - /health          → monitoring (no /api prefix)
    - /api/explain     → feature routes (prefix from settings)
    - /api/bugs        → etc.
    """
    settings = get_settings()

    # Health check at root level (common for deploy platforms)
    app.include_router(health.router)

    # Group feature routes under /api
    api_router = APIRouter(prefix=settings.api_prefix)
    api_router.include_router(analyze.router)
    api_router.include_router(explain.router)
    api_router.include_router(bugs.router)
    api_router.include_router(optimize.router)
    api_router.include_router(interview.router)
    api_router.include_router(chatbot.router)
    api_router.include_router(conversations.router)
    api_router.include_router(history.router)

    app.include_router(api_router)
