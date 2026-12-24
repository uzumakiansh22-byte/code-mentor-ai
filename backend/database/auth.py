"""FastAPI authentication dependencies backed by Supabase Auth token verification."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from fastapi import Depends, Header, HTTPException
from supabase_auth.errors import AuthApiError, AuthError

from config.settings import Settings, get_settings
from database.client import DatabaseError, get_auth_client, is_supabase_configured

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Verified Supabase user derived strictly from the validated Bearer JWT."""

    id: str
    email: str
    access_token: str
    username: str | None = None


def _auth_http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail=DatabaseError(message, code=code).to_dict(),
    )


def _extract_bearer_token(authorization: str | None) -> str | None:
    if authorization is None or not authorization.strip():
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise _auth_http_error(401, "invalid_token", "Authorization header must use Bearer <token> format.")
    return parts[1].strip()


def _verify_token(token: str, settings: Settings) -> AuthenticatedUser:
    try:
        client = get_auth_client(settings)
        response = client.auth.get_user(token)
        user = getattr(response, "user", None)
        if user is None or not getattr(user, "id", None):
            raise _auth_http_error(401, "invalid_token", "Invalid or expired authentication token.")
        metadata = getattr(user, "user_metadata", None) or {}
        username = metadata.get("username") if isinstance(metadata, dict) else None
        return AuthenticatedUser(
            id=str(user.id),
            email=str(getattr(user, "email", "") or ""),
            access_token=token,
            username=str(username).strip() if username else None,
        )
    except HTTPException:
        raise
    except DatabaseError as exc:
        raise _auth_http_error(503, exc.code, exc.message) from exc
    except (AuthApiError, AuthError) as exc:
        logger.info("Supabase token rejected: %s", type(exc).__name__)
        raise _auth_http_error(401, "invalid_token", "Invalid or expired authentication token.") from exc
    except Exception as exc:
        logger.warning("Unexpected Supabase token verification error: %s", type(exc).__name__)
        raise _auth_http_error(503, "auth_unavailable", "Authentication service is temporarily unavailable.") from exc


def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser:
    """Require a valid Supabase Bearer token and return the verified user."""
    if not is_supabase_configured(settings):
        raise _auth_http_error(
            503,
            "database_not_configured",
            "Supabase is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY in backend/.env.",
        )
    token = _extract_bearer_token(authorization)
    if not token:
        raise _auth_http_error(401, "unauthorized", "Authentication required. Sign in to access saved data.")
    return _verify_token(token, settings)


def get_optional_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedUser | None:
    """
    Return the verified user when a Bearer token is supplied, or None for guests.

    If a caller explicitly sends an Authorization header, it is still validated
    so invalid/spoofed tokens are always rejected with HTTP 401.
    """
    token = _extract_bearer_token(authorization)
    if not token:
        return None
    if not is_supabase_configured(settings):
        raise _auth_http_error(
            503,
            "database_not_configured",
            "Supabase is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY in backend/.env.",
        )
    return _verify_token(token, settings)
