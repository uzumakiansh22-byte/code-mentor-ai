"""Reusable repository for user-scoped Supabase PostgreSQL operations."""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from postgrest.exceptions import APIError
from supabase import Client

from database.auth import AuthenticatedUser
from database.client import DatabaseError

logger = logging.getLogger(__name__)

VALID_ANALYSIS_TYPES = {"full", "explain", "debug", "optimize", "interview"}
VALID_MESSAGE_ROLES = {"user", "assistant"}
VALID_ACTIVITY_TYPES = {"analysis", "explain", "debug", "optimize", "interview", "chat", "search"}


def _validate_uuid(value: str, label: str = "id") -> str:
    try:
        return str(UUID(str(value).strip()))
    except (ValueError, TypeError) as exc:
        raise DatabaseError(f"Invalid {label} format.", code="invalid_input") from exc


def _translate_api_error(exc: APIError, context: str) -> DatabaseError:
    code = getattr(exc, "code", None)
    message = str(getattr(exc, "message", "") or exc)
    logger.warning("Supabase PostgREST error in %s (code=%s): %s", context, code, message[:200])
    if code == "23505":
        return DatabaseError("A record with that value already exists.", code="conflict")
    if code in ("23503", "22P02", "23514"):
        return DatabaseError("Invalid data or reference.", code="invalid_input")
    if code == "42501":
        return DatabaseError("You do not have permission to access this record.", code="forbidden")
    if code == "PGRST116":
        return DatabaseError("Record not found.", code="not_found")
    return DatabaseError(f"Database operation failed during {context}.", code="database_error")


class DatabaseRepository:
    """
    User-scoped CRUD layer over Supabase PostgreSQL.

    Every query executes with the caller's verified JWT so PostgreSQL RLS
    enforces row ownership, AND explicitly filters/sets `user_id = self.user.id`.
    """

    def __init__(self, client: Client, user: AuthenticatedUser) -> None:
        self.client = client
        self.user = user

    # ------------------------------------------------------------------
    # Profiles
    # ------------------------------------------------------------------

    def get_profile(self) -> dict[str, Any] | None:
        try:
            resp = (
                self.client.table("profiles")
                .select("id, username, email, created_at, updated_at")
                .eq("id", self.user.id)
                .maybe_single()
                .execute()
            )
            return resp.data if resp and resp.data else None
        except APIError as exc:
            raise _translate_api_error(exc, "get_profile") from exc

    def update_profile(self, *, username: str | None) -> dict[str, Any]:
        cleaned = username.strip() if isinstance(username, str) else None
        if cleaned is not None and (len(cleaned) < 2 or len(cleaned) > 50):
            raise DatabaseError("Username must be between 2 and 50 characters.", code="invalid_input")
        try:
            resp = (
                self.client.table("profiles")
                .update({"username": cleaned})
                .eq("id", self.user.id)
                .execute()
            )
            if not resp.data:
                # Provision profile row if the signup trigger didn't run (e.g., pre-existing user).
                insert_resp = (
                    self.client.table("profiles")
                    .upsert({"id": self.user.id, "email": self.user.email, "username": cleaned})
                    .execute()
                )
                return insert_resp.data[0]
            return resp.data[0]
        except APIError as exc:
            raise _translate_api_error(exc, "update_profile") from exc

    # ------------------------------------------------------------------
    # Conversations
    # ------------------------------------------------------------------

    def create_conversation(self, title: str = "New mentor chat") -> dict[str, Any]:
        cleaned = (title or "New mentor chat").strip()[:200] or "New mentor chat"
        try:
            resp = (
                self.client.table("conversations")
                .insert({"user_id": self.user.id, "title": cleaned})
                .execute()
            )
            if not resp.data:
                raise DatabaseError("Could not create conversation.", code="database_error")
            return resp.data[0]
        except APIError as exc:
            raise _translate_api_error(exc, "create_conversation") from exc

    def list_conversations(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        try:
            resp = (
                self.client.table("conversations")
                .select("id, user_id, title, created_at, updated_at")
                .eq("user_id", self.user.id)
                .order("updated_at", desc=True)
                .range(safe_offset, safe_offset + safe_limit - 1)
                .execute()
            )
            return list(resp.data or [])
        except APIError as exc:
            raise _translate_api_error(exc, "list_conversations") from exc

    def get_conversation(self, conversation_id: str) -> dict[str, Any]:
        cid = _validate_uuid(conversation_id, "conversation_id")
        try:
            resp = (
                self.client.table("conversations")
                .select("id, user_id, title, created_at, updated_at")
                .eq("id", cid)
                .eq("user_id", self.user.id)
                .maybe_single()
                .execute()
            )
            if not resp or not resp.data:
                raise DatabaseError("Conversation not found.", code="not_found")
            return resp.data
        except APIError as exc:
            raise _translate_api_error(exc, "get_conversation") from exc

    def update_conversation_title(self, conversation_id: str, title: str) -> dict[str, Any]:
        cid = _validate_uuid(conversation_id, "conversation_id")
        cleaned = (title or "").strip()[:200]
        if not cleaned:
            raise DatabaseError("Conversation title cannot be empty.", code="invalid_input")
        try:
            resp = (
                self.client.table("conversations")
                .update({"title": cleaned})
                .eq("id", cid)
                .eq("user_id", self.user.id)
                .execute()
            )
            if not resp.data:
                raise DatabaseError("Conversation not found.", code="not_found")
            return resp.data[0]
        except APIError as exc:
            raise _translate_api_error(exc, "update_conversation_title") from exc

    def delete_conversation(self, conversation_id: str) -> bool:
        cid = _validate_uuid(conversation_id, "conversation_id")
        try:
            resp = (
                self.client.table("conversations")
                .delete()
                .eq("id", cid)
                .eq("user_id", self.user.id)
                .execute()
            )
            if not resp.data:
                raise DatabaseError("Conversation not found.", code="not_found")
            return True
        except APIError as exc:
            raise _translate_api_error(exc, "delete_conversation") from exc

    # ------------------------------------------------------------------
    # Chat Messages
    # ------------------------------------------------------------------

    def list_messages(self, conversation_id: str, *, limit: int = 200) -> list[dict[str, Any]]:
        cid = _validate_uuid(conversation_id, "conversation_id")
        # Confirm ownership first so missing/other-user conversations cleanly return 404.
        self.get_conversation(cid)
        safe_limit = max(1, min(limit, 500))
        try:
            resp = (
                self.client.table("chat_messages")
                .select("id, conversation_id, user_id, role, content, created_at")
                .eq("conversation_id", cid)
                .eq("user_id", self.user.id)
                .order("created_at", desc=False)
                .limit(safe_limit)
                .execute()
            )
            return list(resp.data or [])
        except APIError as exc:
            raise _translate_api_error(exc, "list_messages") from exc

    def add_message(self, conversation_id: str, role: str, content: str) -> dict[str, Any]:
        cid = _validate_uuid(conversation_id, "conversation_id")
        normalized_role = (role or "").strip().lower()
        if normalized_role not in VALID_MESSAGE_ROLES:
            raise DatabaseError("Message role must be 'user' or 'assistant'.", code="invalid_input")
        cleaned = (content or "").strip()
        if not cleaned:
            raise DatabaseError("Message content cannot be empty.", code="invalid_input")
        # Verify conversation exists and belongs to the authenticated user.
        self.get_conversation(cid)
        try:
            resp = (
                self.client.table("chat_messages")
                .insert(
                    {
                        "conversation_id": cid,
                        "user_id": self.user.id,
                        "role": normalized_role,
                        "content": cleaned,
                    }
                )
                .execute()
            )
            if not resp.data:
                raise DatabaseError("Could not save message.", code="database_error")
            return resp.data[0]
        except APIError as exc:
            raise _translate_api_error(exc, "add_message") from exc

    # ------------------------------------------------------------------
    # Code Analysis History
    # ------------------------------------------------------------------

    def save_code_analysis(
        self,
        *,
        analysis_type: str,
        programming_language: str,
        input_code: str,
        result: dict[str, Any],
    ) -> dict[str, Any]:
        atype = (analysis_type or "").strip().lower()
        if atype not in VALID_ANALYSIS_TYPES:
            raise DatabaseError(
                f"Invalid analysis_type. Must be one of: {', '.join(sorted(VALID_ANALYSIS_TYPES))}.",
                code="invalid_input",
            )
        lang = (programming_language or "").strip().lower()[:50]
        if not lang:
            raise DatabaseError("Programming language is required.", code="invalid_input")
        if not input_code or not input_code.strip():
            raise DatabaseError("Input code cannot be empty.", code="invalid_input")
        try:
            resp = (
                self.client.table("code_analysis")
                .insert(
                    {
                        "user_id": self.user.id,
                        "analysis_type": atype,
                        "programming_language": lang,
                        "input_code": input_code,
                        "result": result if isinstance(result, dict) else {"value": result},
                    }
                )
                .execute()
            )
            if not resp.data:
                raise DatabaseError("Could not save code analysis.", code="database_error")
            return resp.data[0]
        except APIError as exc:
            raise _translate_api_error(exc, "save_code_analysis") from exc

    def list_code_analyses(
        self,
        *,
        analysis_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        try:
            query = (
                self.client.table("code_analysis")
                .select("id, user_id, analysis_type, programming_language, input_code, result, created_at")
                .eq("user_id", self.user.id)
            )
            if analysis_type:
                atype = analysis_type.strip().lower()
                if atype not in VALID_ANALYSIS_TYPES:
                    raise DatabaseError("Invalid analysis_type filter.", code="invalid_input")
                query = query.eq("analysis_type", atype)
            resp = (
                query.order("created_at", desc=True)
                .range(safe_offset, safe_offset + safe_limit - 1)
                .execute()
            )
            return list(resp.data or [])
        except APIError as exc:
            raise _translate_api_error(exc, "list_code_analyses") from exc

    def get_code_analysis(self, analysis_id: str) -> dict[str, Any]:
        aid = _validate_uuid(analysis_id, "analysis_id")
        try:
            resp = (
                self.client.table("code_analysis")
                .select("id, user_id, analysis_type, programming_language, input_code, result, created_at")
                .eq("id", aid)
                .eq("user_id", self.user.id)
                .maybe_single()
                .execute()
            )
            if not resp or not resp.data:
                raise DatabaseError("Analysis record not found.", code="not_found")
            return resp.data
        except APIError as exc:
            raise _translate_api_error(exc, "get_code_analysis") from exc

    def delete_code_analysis(self, analysis_id: str) -> bool:
        aid = _validate_uuid(analysis_id, "analysis_id")
        try:
            resp = (
                self.client.table("code_analysis")
                .delete()
                .eq("id", aid)
                .eq("user_id", self.user.id)
                .execute()
            )
            if not resp.data:
                raise DatabaseError("Analysis record not found.", code="not_found")
            return True
        except APIError as exc:
            raise _translate_api_error(exc, "delete_code_analysis") from exc

    # ------------------------------------------------------------------
    # Search / Activity History
    # ------------------------------------------------------------------

    def log_activity(
        self,
        *,
        activity_type: str,
        input_data: dict[str, Any],
        output_data: dict[str, Any],
    ) -> dict[str, Any]:
        atype = (activity_type or "").strip().lower()
        if atype not in VALID_ACTIVITY_TYPES:
            raise DatabaseError("Invalid activity_type.", code="invalid_input")
        try:
            resp = (
                self.client.table("search_history")
                .insert(
                    {
                        "user_id": self.user.id,
                        "activity_type": atype,
                        "input_data": input_data if isinstance(input_data, dict) else {},
                        "output_data": output_data if isinstance(output_data, dict) else {},
                    }
                )
                .execute()
            )
            if not resp.data:
                raise DatabaseError("Could not log activity.", code="database_error")
            return resp.data[0]
        except APIError as exc:
            raise _translate_api_error(exc, "log_activity") from exc

    def list_search_history(self, *, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        try:
            resp = (
                self.client.table("search_history")
                .select("id, user_id, activity_type, input_data, output_data, created_at")
                .eq("user_id", self.user.id)
                .order("created_at", desc=True)
                .range(safe_offset, safe_offset + safe_limit - 1)
                .execute()
            )
            return list(resp.data or [])
        except APIError as exc:
            raise _translate_api_error(exc, "list_search_history") from exc
