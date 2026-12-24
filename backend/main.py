"""
CodeMentor AI — FastAPI entry point.

Run locally:
    cd backend
    pip install -r requirements.txt
    copy .env.example .env
    python main.py

Or with uvicorn directly:
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.exceptions import ConfigurationError
from config.settings import ENV_FILE, get_settings
from routes import register_routes

if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once at startup and once at shutdown."""
    settings = get_settings()
    print(f"Starting {settings.app_name} (debug={settings.debug})")
    print("Primary AI provider:", settings.primary_ai_provider)
    print("Gemini model:", settings.gemini_model)
    print("NVIDIA model:", settings.nvidia_model)
    print("NVIDIA fallback configured:", bool(settings.nvidia_api_key and settings.enable_ai_fallback))
    print("Supabase database configured:", settings.supabase_configured)
    yield
    print(f"Shutting down {settings.app_name}")


def create_app() -> FastAPI:
    """
    Build and configure the FastAPI application.
    Separating this from `app` makes testing and reuse easier.
    """
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description="AI-powered coding mentor API",
        version="0.1.0",
        debug=settings.debug,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_routes(application)

    return application


def _handle_configuration_error(error: ConfigurationError) -> None:
    """Print a friendly message and stop the process."""
    print("\n[Configuration Error]", file=sys.stderr)
    print(error, file=sys.stderr)
    print(f"\nExpected .env file at: {ENV_FILE}", file=sys.stderr)
    sys.exit(1)


try:
    app = create_app()
except ConfigurationError as config_error:
    _handle_configuration_error(config_error)


if __name__ == "__main__":
    import uvicorn

    try:
        settings = get_settings()
    except ConfigurationError as config_error:
        _handle_configuration_error(config_error)

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
