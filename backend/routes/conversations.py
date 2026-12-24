"""Authenticated CRUD routes for persistent mentor conversations and messages."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, field_validator

from database.auth import AuthenticatedUser, get_current_user
from database.client import DatabaseError, get_user_db_client
from database.repository import DatabaseRepository
from routes.common import MAX_MESSAGE_LENGTH, internal_server_error, service_error_to_http

router = APIRouter(prefix="/conversations", tags=["Conversations"])


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New mentor chat", max_length=200)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        return cleaned or "New mentor chat"


class ConversationUpdateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be empty")
        return cleaned


class MessageCreateRequest(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=MAX_MESSAGE_LENGTH)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("content must not be empty")
        return cleaned


def _get_repo(user: AuthenticatedUser) -> DatabaseRepository:
    client = get_user_db_client(user.access_token)
    return DatabaseRepository(client, user)


@router.get("", summary="List current user's conversations")
def list_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        items = _get_repo(user).list_conversations(limit=limit, offset=offset)
        return {"success": True, "conversations": items}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not list conversations.", exc) from exc


@router.post("", status_code=201, summary="Create a conversation")
def create_conversation(
    request: ConversationCreateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        conversation = _get_repo(user).create_conversation(request.title)
        return {"success": True, "conversation": conversation}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not create conversation.", exc) from exc


@router.get("/{conversation_id}", summary="Get a conversation with its messages")
def get_conversation(
    conversation_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        repo = _get_repo(user)
        conversation = repo.get_conversation(conversation_id)
        messages = repo.list_messages(conversation_id)
        return {"success": True, "conversation": conversation, "messages": messages}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not fetch conversation.", exc) from exc


@router.patch("/{conversation_id}", summary="Rename a conversation")
def update_conversation(
    conversation_id: str,
    request: ConversationUpdateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        conversation = _get_repo(user).update_conversation_title(conversation_id, request.title)
        return {"success": True, "conversation": conversation}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not update conversation.", exc) from exc


@router.delete("/{conversation_id}", summary="Delete a conversation and its messages")
def delete_conversation(
    conversation_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        _get_repo(user).delete_conversation(conversation_id)
        return {"success": True, "deleted": True, "id": conversation_id}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not delete conversation.", exc) from exc


@router.get("/{conversation_id}/messages", summary="List messages in a conversation")
def list_messages(
    conversation_id: str,
    limit: int = Query(default=200, ge=1, le=500),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        messages = _get_repo(user).list_messages(conversation_id, limit=limit)
        return {"success": True, "messages": messages}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not list messages.", exc) from exc


@router.post("/{conversation_id}/messages", status_code=201, summary="Save a message in a conversation")
def create_message(
    conversation_id: str,
    request: MessageCreateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        message = _get_repo(user).add_message(conversation_id, request.role, request.content)
        return {"success": True, "message": message}
    except DatabaseError as exc:
        raise service_error_to_http(exc) from exc
    except Exception as exc:
        raise internal_server_error("database", "Could not save message.", exc) from exc
