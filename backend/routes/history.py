"""Authenticated routes for user profile, code analysis history, and activity history."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from database.auth import AuthenticatedUser, get_current_user
from database.client import DatabaseError, get_user_db_client
from database.repository import DatabaseRepository
from routes.common import MAX_CODE_LENGTH, MAX_LANGUAGE_LENGTH, internal_server_error, service_error_to_http

router = APIRouter(prefix="/history", tags=["History"])


class ProfileUpdateRequest(BaseModel):
    username: str | None = Field(default=None, max_length=50)


class AnalysisSaveRequest(BaseModel):
    analysis_type: str = Field(..., pattern="^(full|explain|debug|optimize|interview)$")
    programming_language: str = Field(..., min_length=1, max_length=MAX_LANGUAGE_LENGTH)
    input_code: str = Field(..., min_length=1, max_length=MAX_CODE_LENGTH)
    result: dict[str, Any] = Field(default_factory=dict)


def _get_repo(user: AuthenticatedUser) -> DatabaseRepository:
    client = get_user_db_client(user.access_token)
    return DatabaseRepository(client, user)


@router.get("/profile", summary="Get current user's profile")
def get_profile(user: AuthenticatedUser = Depends(get_current_user)) -> dict:
    try:
        profile = _get_repo(user).get_profile()
        return {"success": True, "profile": profile}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not load profile.", exc) from exc


@router.patch("/profile", summary="Update current user's profile username")
def update_profile(
    request: ProfileUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        profile = _get_repo(user).update_profile(username=request.username)
        return {"success": True, "profile": profile}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not update profile.", exc) from exc


@router.get("/analyses", summary="List saved code analyses for the current user")
def list_analyses(
    analysis_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        items = _get_repo(user).list_code_analyses(
            analysis_type=analysis_type,
            limit=limit,
            offset=offset,
        )
        return {"success": True, "analyses": items}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not list code analyses.", exc) from exc


@router.post("/analyses", status_code=201, summary="Save a code analysis record")
def save_analysis(
    request: AnalysisSaveRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        record = _get_repo(user).save_code_analysis(
            analysis_type=request.analysis_type,
            programming_language=request.programming_language,
            input_code=request.input_code,
            result=request.result,
        )
        return {"success": True, "analysis": record}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not save code analysis.", exc) from exc


@router.get("/analyses/{analysis_id}", summary="Get a saved code analysis record")
def get_analysis(
    analysis_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        record = _get_repo(user).get_code_analysis(analysis_id)
        return {"success": True, "analysis": record}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not fetch code analysis.", exc) from exc


@router.delete("/analyses/{analysis_id}", summary="Delete a saved code analysis record")
def delete_analysis(
    analysis_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        _get_repo(user).delete_code_analysis(analysis_id)
        return {"success": True, "deleted": True, "id": analysis_id}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not delete code analysis.", exc) from exc


@router.get("/activity", summary="List search/activity history for the current user")
def list_activity(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        items = _get_repo(user).list_search_history(limit=limit, offset=offset)
        return {"success": True, "activity": items}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not list activity history.", exc) from exc
