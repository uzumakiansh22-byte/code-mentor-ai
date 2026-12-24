"""
Health check endpoints for monitoring and deployment.
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from config.settings import get_settings
from database.client import check_database_health

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict:
    """Simple check that the API is running."""
    settings = get_settings()
    return {
        "status": "healthy",
        "app": settings.app_name,
    }


@router.get("/health/db")
def database_health_check():
    """Verify Supabase PostgreSQL configuration and reachability."""
    result = check_database_health()
    status_code = 200 if result.get("status") == "healthy" else 503
    return JSONResponse(status_code=status_code, content=result)
