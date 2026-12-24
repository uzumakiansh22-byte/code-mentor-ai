"""Centralized Supabase client factory, error type, and health check."""

from __future__ import annotations

import logging
from typing import Any

import httpx
from supabase import Client, ClientOptions, create_client

from config.settings import Settings, get_settings

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Structured database/auth error matching service error conventions."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "database_error",
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(message)

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": False,
            "service": "database",
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            },
        }


def is_supabase_configured(settings: Settings | None = None) -> bool:
    """Return True when required Supabase URL and anon key are configured."""
    cfg = settings or get_settings()
    return cfg.supabase_configured


def _require_credentials(settings: Settings | None = None) -> tuple[str, str]:
    cfg = settings or get_settings()
    url = (cfg.supabase_url or "").strip().rstrip("/")
    anon_key = (cfg.supabase_anon_key or "").strip()
    if not url or not anon_key:
        raise DatabaseError(
            "Supabase is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY in backend/.env.",
            code="database_not_configured",
        )
    return url, anon_key


def get_auth_client(settings: Settings | None = None) -> Client:
    """Create a Supabase client using only the public anon key for token verification."""
    url, anon_key = _require_credentials(settings)
    return create_client(
        url,
        anon_key,
        options=ClientOptions(
            auto_refresh_token=False,
            persist_session=False,
            postgrest_client_timeout=15.0,
        ),
    )


def get_user_db_client(access_token: str, settings: Settings | None = None) -> Client:
    """
    Create a user-scoped Supabase client carrying the caller's verified JWT.

    Because the request uses the anon key plus the caller's Authorization header,
    PostgreSQL Row Level Security (RLS) is enforced directly via auth.uid().
    """
    url, anon_key = _require_credentials(settings)
    token = (access_token or "").strip()
    if not token:
        raise DatabaseError("Missing access token.", code="unauthorized")
    client = create_client(
        url,
        anon_key,
        options=ClientOptions(
            auto_refresh_token=False,
            persist_session=False,
            postgrest_client_timeout=15.0,
            headers={"Authorization": f"Bearer {token}"},
        ),
    )
    client.postgrest.auth(token)
    return client


def check_database_health(settings: Settings | None = None) -> dict[str, Any]:
    """
    Verify Supabase connectivity without exposing credentials or user records.
    """
    cfg = settings or get_settings()
    if not cfg.supabase_configured:
        return {
            "status": "not_configured",
            "configured": False,
            "database": "supabase_postgresql",
            "reachable": False,
            "message": "SUPABASE_URL and SUPABASE_ANON_KEY are not configured in backend/.env.",
        }

    url = (cfg.supabase_url or "").strip().rstrip("/")
    anon_key = (cfg.supabase_anon_key or "").strip()
    headers = {"apikey": anon_key, "Authorization": f"Bearer {anon_key}"}

    try:
        with httpx.Client(timeout=8.0) as http:
            auth_resp = http.get(f"{url}/auth/v1/health", headers=headers)
            rest_resp = http.get(f"{url}/rest/v1/", headers=headers)
        auth_ok = auth_resp.status_code == 200
        rest_ok = rest_resp.status_code in (200, 401, 404)
        reachable = auth_ok and rest_ok
        return {
            "status": "healthy" if reachable else "degraded",
            "configured": True,
            "database": "supabase_postgresql",
            "reachable": reachable,
            "auth_status": auth_resp.status_code,
            "rest_status": rest_resp.status_code,
        }
    except httpx.TimeoutException:
        logger.warning("Supabase health check timed out")
        return {
            "status": "unreachable",
            "configured": True,
            "database": "supabase_postgresql",
            "reachable": False,
            "message": "Timed out while reaching Supabase.",
        }
    except Exception as exc:
        logger.warning("Supabase health check failed: %s", type(exc).__name__)
        return {
            "status": "unreachable",
            "configured": True,
            "database": "supabase_postgresql",
            "reachable": False,
            "message": f"Could not reach Supabase ({type(exc).__name__}).",
        }
