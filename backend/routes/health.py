"""
Health check endpoint for monitoring and deployment (e.g. Render).
"""

from fastapi import APIRouter

from config.settings import get_settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict:
    """Simple check that the API is running."""
    settings = get_settings()
    return {
        "status": "healthy",
        "app": settings.app_name,
    }
