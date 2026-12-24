"""Provider-agnostic AI service with Gemini primary and NVIDIA fallback.

Both providers expose an OpenAI-compatible API, so changing providers only
requires environment variables instead of changing application logic.
"""

from dataclasses import dataclass
from functools import lru_cache
import logging
import time
from typing import Any

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI, RateLimitError

from config.settings import Settings, get_settings
from utils.ai_helpers import (
    build_success_response,
    extract_json_object,
    validate_code_and_language,
    validate_message,
)
from utils.exceptions import GeminiServiceError

logger = logging.getLogger(__name__)

STRICT_JSON_PREFIX = (
    "You are a strict JSON API. Return ONLY valid JSON. Do not use markdown or code fences. "
    "Do not add explanation outside JSON. All strings must be properly closed. "
)


@dataclass(frozen=True)
class Provider:
    name: str
    api_key: str
    model: str
    base_url: str


class AIService:
    """Shared CodeMentor operations backed by configurable AI providers."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        configured = {
            "gemini": Provider(
                "gemini",
                (self.settings.gemini_api_key or "").strip(),
                self.settings.gemini_model.strip(),
                self.settings.gemini_base_url.strip(),
            ),
            "nvidia": Provider(
                "nvidia",
                (self.settings.nvidia_api_key or "").strip(),
                self.settings.nvidia_model.strip(),
                self.settings.nvidia_base_url.strip(),
            ),
        }
        primary = self.settings.primary_ai_provider.strip().lower()
        if primary not in configured:
            raise GeminiServiceError(
                f"Unsupported primary AI provider: {primary}.",
                code="provider_unavailable",
                service="ai",
            )
        order = [primary] + [name for name in ("gemini", "nvidia") if name != primary]
        self.providers = [
            configured[name]
            for name in order
            if configured[name].api_key and (name == primary or self.settings.enable_ai_fallback)
        ]
        if not self.providers:
            raise GeminiServiceError(
                "No AI provider is configured.",
                code="provider_unavailable",
                service="ai",
            )

        timeout = float(getattr(self.settings, "ai_request_timeout", 35.0) or 35.0)
        # Disable OpenAI SDK implicit retries so timeouts/503s/429s trigger fast,
        # deterministic fallback instead of stalling past the frontend timeout.
        self._clients: dict[str, OpenAI] = {
            provider.name: OpenAI(
                api_key=provider.api_key,
                base_url=provider.base_url,
                timeout=timeout,
                max_retries=0,
            )
            for provider in self.providers
        }
        logger.info("AI provider order: %s (timeout=%.1fs)", " -> ".join(p.name for p in self.providers), timeout)

    def explain_code(self, code: str, language: str) -> dict[str, Any]:
        validate_code_and_language(code, language, GeminiServiceError)
        system_prompt = STRICT_JSON_PREFIX + (
            "Explain code clearly. Return JSON: "
            '{"summary":"string","how_it_works":"string",'
            '"key_concepts":["string"],"tips":["string"]}'
        )
        payload, provider = self._request_json(
            "explanation",
            system_prompt,
            f"Explain this {language} code:\n```{language}\n{code}\n```",
            max_tokens=1200,
        )
        return build_success_response(
            provider,
            "explain_code",
            language,
            {
                "summary": str(payload.get("summary") or "").strip(),
                "how_it_works": str(payload.get("how_it_works") or "").strip(),
                "key_concepts": self._as_string_list(payload.get("key_concepts")),
                "tips": self._as_string_list(payload.get("tips")),
            },
        )

    def generate_interview_questions(self, code: str, language: str, *, count: int = 5) -> dict[str, Any]:
        validate_code_and_language(code, language, GeminiServiceError)
        system_prompt = STRICT_JSON_PREFIX + (
            "You are a technical interviewer. Generate concise coding interview questions. "
            f"Return exactly {count} questions as JSON: "
            '{"questions":[{"question":"string","answer":"string","difficulty":"easy"}]}'
        )
        payload, provider = self._request_json(
            "interview",
            system_prompt,
            f"Create exactly {count} interview questions for this {language} code:\n```{language}\n{code}\n```",
            max_tokens=1600,
        )
        normalized = self._normalize_questions(payload.get("questions"))
        return build_success_response(
            provider,
            "generate_interview_questions",
            language,
            {
                "success": bool(normalized),
                "count": len(normalized),
                "questions": normalized,
                **({} if normalized else {"error": "No interview questions generated."}),
            },
        )

    def optimize_code(self, code: str, language: str) -> dict[str, Any]:
        validate_code_and_language(code, language, GeminiServiceError)
        system_prompt = STRICT_JSON_PREFIX + (
            "Optimize code and explain tradeoffs. Return JSON: "
            '{"optimized_code":"string","difficulty_level":"Easy|Medium|Hard",'
            '"flowchart_syntax":"string","improvements":[{"title":"string",'
            '"description":"string","impact":"high|medium|low"}],'
            '"complexity_comparison":{"original":{"time":"string","space":"string",'
            '"notes":"string"},"optimized":{"time":"string","space":"string",'
            '"notes":"string"},"verdict":"string"}}'
        )
        payload, provider = self._request_json(
            "optimization",
            system_prompt,
            f"Optimize this {language} code:\n```{language}\n{code}\n```",
            max_tokens=2000,
        )
        return build_success_response(
            provider,
            "optimize_code",
            language,
            {
                "optimized_code": str(payload.get("optimized_code") or ""),
                "difficulty_level": str(payload.get("difficulty_level") or "Medium"),
                "flowchart_syntax": str(payload.get("flowchart_syntax") or ""),
                "improvements": payload.get("improvements") if isinstance(payload.get("improvements"), list) else [],
                "complexity_comparison": (
                    payload.get("complexity_comparison")
                    if isinstance(payload.get("complexity_comparison"), dict)
                    else self._empty_complexity()
                ),
            },
        )

    def mentor_chat(
        self,
        message: str,
        *,
        history: list[dict[str, str]] | None = None,
        code: str | None = None,
        language: str | None = None,
        previous_analysis: str | None = None,
    ) -> dict[str, Any]:
        validate_message(message, GeminiServiceError)
        has_code = bool(code and code.strip())
        system_prompt = STRICT_JSON_PREFIX + (
            "You are CodeMentor AI. Return JSON: "
            '{"reply":"string","follow_up_questions":["string"],"resources":["string"]}'
        )
        context = [message.strip()]
        if previous_analysis and previous_analysis.strip():
            context.append(f"Previous analysis:\n{previous_analysis.strip()}")
        if has_code:
            lang = (language or "text").strip()
            context.append(f"Current code ({lang}):\n```{lang}\n{code.strip()}\n```")
        messages = self._format_history(history)
        messages.append({"role": "user", "content": "\n\n".join(context)})
        payload, provider = self._request_json(
            "mentor_chat",
            system_prompt,
            messages,
            max_tokens=1000,
            temperature=0.5,
        )
        return build_success_response(
            provider,
            "mentor_chat",
            language or "general",
            {
                "reply": str(payload.get("reply") or "").strip(),
                "follow_up_questions": self._as_string_list(payload.get("follow_up_questions")),
                "resources": self._as_string_list(payload.get("resources")),
                "mode": "code_context" if has_code else "general",
            },
        )

    def _request_json(
        self,
        section: str,
        system_prompt: str,
        user_content: str | list[dict[str, str]],
        *,
        max_tokens: int,
        temperature: float = 0.4,
    ) -> tuple[dict[str, Any], str]:
        errors: list[tuple[str, GeminiServiceError]] = []
        base_messages = (
            user_content
            if isinstance(user_content, list)
            else [{"role": "user", "content": user_content}]
        )
        for index, provider in enumerate(self.providers):
            try:
                raw, finish_reason = self._chat_completion(
                    provider,
                    section,
                    system_prompt,
                    base_messages,
                    max_tokens,
                    temperature,
                )
                payload = extract_json_object(raw)
                if payload is None:
                    detail = "Response may have been truncated." if finish_reason == "length" else "Malformed JSON output."
                    raise GeminiServiceError(
                        f"{provider.name.title()} returned invalid JSON.",
                        code="invalid_response",
                        service=provider.name,
                        details={"reason": detail, "finish_reason": finish_reason},
                    )
                self._validate_payload(section, payload, provider.name)
                if index > 0:
                    logger.info("AI fallback succeeded: %s served %s", provider.name, section)
                return payload, provider.name
            except GeminiServiceError as exc:
                errors.append((provider.name, exc))
                if index + 1 < len(self.providers):
                    next_name = self.providers[index + 1].name
                    logger.warning(
                        "%s failed for %s (%s: %s); falling back to %s",
                        provider.name,
                        section,
                        exc.code,
                        exc.message,
                        next_name,
                    )
                else:
                    logger.error(
                        "%s failed for %s (%s: %s); no fallback providers left",
                        provider.name,
                        section,
                        exc.code,
                        exc.message,
                    )

        if len(errors) == 1:
            raise errors[0][1]
        if errors:
            summary = "; ".join(f"{name}: {err.message}" for name, err in errors)
            last_code = errors[-1][1].code
            raise GeminiServiceError(
                f"All configured AI providers failed ({summary}).",
                code=last_code,
                service="ai",
                details={"attempts": [{"provider": name, "code": err.code, "message": err.message} for name, err in errors]},
            )
        raise GeminiServiceError("All AI providers failed.", code="provider_unavailable", service="ai")

    def _chat_completion(
        self,
        provider: Provider,
        section: str,
        system_prompt: str,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
    ) -> tuple[str, str | None]:
        logger.info("AI request: provider=%s section=%s model=%s", provider.name, section, provider.model)
        current_messages = messages
        for attempt in range(2):
            started = time.perf_counter()
            response = self._create_completion(provider, system_prompt, current_messages, max_tokens, temperature)
            elapsed = time.perf_counter() - started
            content, finish_reason = self._extract_content_and_finish(response)
            if content:
                logger.info(
                    "AI response: provider=%s section=%s elapsed=%.2fs finish=%s chars=%d",
                    provider.name,
                    section,
                    elapsed,
                    finish_reason,
                    len(content),
                )
                return content, finish_reason
            logger.warning(
                "%s returned an empty response for %s (elapsed=%.2fs, finish=%s); retry %d/2",
                provider.name,
                section,
                elapsed,
                finish_reason,
                attempt + 1,
            )
            current_messages = self._shorten_messages(current_messages)
        raise GeminiServiceError(
            f"{provider.name.title()} returned an empty response.",
            code="empty_content",
            service=provider.name,
        )

    def _create_completion(
        self,
        provider: Provider,
        system_prompt: str,
        messages: list[dict[str, str]],
        max_tokens: int,
        temperature: float,
    ) -> Any:
        client = self._clients[provider.name]
        request_options: dict[str, Any] = {
            # Both Gemini and current NVIDIA Nemotron endpoints support JSON mode.
            # If a model variant rejects response_format with HTTP 400, we retry once
            # with prompt-only JSON instructions below.
            "response_format": {"type": "json_object"},
        }
        if provider.name == "nvidia":
            # Nemotron reasoning variants can consume the whole token budget
            # on reasoning_content before emitting content. Disable thinking.
            request_options["extra_body"] = {
                "chat_template_kwargs": {"enable_thinking": False}
            }

        payload = {
            "model": provider.model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            return client.chat.completions.create(**payload, **request_options)
        except APIStatusError as exc:
            # If a model variant rejects response_format, retry once without it.
            if (
                "response_format" in request_options
                and exc.status_code == 400
                and "response_format" in str(exc).lower()
            ):
                logger.warning(
                    "%s model %s rejected response_format; retrying with prompt-only JSON",
                    provider.name,
                    provider.model,
                )
                fallback_options = {k: v for k, v in request_options.items() if k != "response_format"}
                try:
                    return client.chat.completions.create(**payload, **fallback_options)
                except Exception as retry_exc:
                    raise self._translate_provider_exception(provider, retry_exc) from retry_exc
            raise self._translate_provider_exception(provider, exc) from exc
        except Exception as exc:
            raise self._translate_provider_exception(provider, exc) from exc

    @staticmethod
    def _translate_provider_exception(provider: Provider, exc: Exception) -> GeminiServiceError:
        label = provider.name.title()
        if isinstance(exc, GeminiServiceError):
            return exc
        if isinstance(exc, APITimeoutError):
            return GeminiServiceError(
                f"{label} request timed out.",
                code="timeout",
                service=provider.name,
            )
        if isinstance(exc, RateLimitError):
            return GeminiServiceError(
                f"{label} rate limit reached.",
                code="rate_limit",
                service=provider.name,
                details={"status_code": 429},
            )
        if isinstance(exc, APIConnectionError):
            return GeminiServiceError(
                f"Could not connect to {label}.",
                code="connection_error",
                service=provider.name,
            )
        if isinstance(exc, APIStatusError):
            status = exc.status_code
            if status == 401:
                message = f"Invalid or missing {label} API key."
            elif status == 402:
                message = f"{label} account has insufficient credits."
            elif status == 403:
                message = f"{label} API access was denied."
            elif status == 404:
                message = f"{label} model '{provider.model}' is unavailable or not found."
            elif status == 429:
                message = f"{label} rate limit reached."
            elif status in (500, 502, 503, 504):
                message = f"{label} is temporarily unavailable."
            else:
                message = f"{label} API error (HTTP {status})."
            return GeminiServiceError(
                message,
                code="rate_limit" if status == 429 else "api_error",
                service=provider.name,
                details={"status_code": status},
            )
        return GeminiServiceError(
            f"Unexpected {label} error.",
            code="api_error",
            service=provider.name,
            details={"type": type(exc).__name__},
        )

    @staticmethod
    def _validate_payload(section: str, payload: dict[str, Any], provider_name: str) -> None:
        """Reject empty or schema-mismatched JSON payloads so fallback can run."""
        label = provider_name.title()
        if section == "explanation":
            if not str(payload.get("summary") or "").strip() and not str(payload.get("how_it_works") or "").strip():
                raise GeminiServiceError(
                    f"{label} returned an empty explanation.",
                    code="invalid_response",
                    service=provider_name,
                )
        elif section == "interview":
            questions = payload.get("questions")
            if not isinstance(questions, list) or not AIService._normalize_questions(questions):
                raise GeminiServiceError(
                    f"{label} returned an invalid or empty interview question list.",
                    code="invalid_response",
                    service=provider_name,
                )
        elif section == "optimization":
            has_code = bool(str(payload.get("optimized_code") or "").strip())
            has_improvements = isinstance(payload.get("improvements"), list) and bool(payload.get("improvements"))
            if not has_code and not has_improvements:
                raise GeminiServiceError(
                    f"{label} returned an empty optimization response.",
                    code="invalid_response",
                    service=provider_name,
                )
        elif section == "mentor_chat":
            if not str(payload.get("reply") or "").strip():
                raise GeminiServiceError(
                    f"{label} returned an empty chat reply.",
                    code="invalid_response",
                    service=provider_name,
                )

    @staticmethod
    def _normalize_questions(questions: Any) -> list[dict[str, str]]:
        if not isinstance(questions, list):
            return []
        normalized: list[dict[str, str]] = []
        for item in questions:
            if isinstance(item, dict) and str(item.get("question", "")).strip():
                normalized.append(
                    {
                        "question": str(item["question"]).strip(),
                        "answer": str(item.get("answer") or item.get("hint") or "").strip(),
                        "difficulty": str(item.get("difficulty") or "easy").strip().lower(),
                    }
                )
        return normalized

    @staticmethod
    def _as_string_list(value: Any) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()]

    @staticmethod
    def _extract_content_and_finish(response: Any) -> tuple[str, str | None]:
        choices = getattr(response, "choices", None)
        if not choices or not getattr(choices[0], "message", None):
            return "", None
        choice = choices[0]
        content = (choice.message.content or "").strip()
        finish_reason = getattr(choice, "finish_reason", None)
        return content, finish_reason

    @staticmethod
    def _shorten_messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
        return [{**message, "content": message.get("content", "")[:2500]} for message in messages]

    @staticmethod
    def _empty_complexity() -> dict[str, Any]:
        return {
            "original": {"time": "", "space": "", "notes": ""},
            "optimized": {"time": "", "space": "", "notes": ""},
            "verdict": "",
        }

    @staticmethod
    def _format_history(history: list[dict[str, str]] | None) -> list[dict[str, str]]:
        formatted = []
        for index, turn in enumerate(history or []):
            role = turn.get("role", "").strip().lower()
            content = turn.get("content", "").strip()
            if not content or role not in ("user", "assistant", "model"):
                raise GeminiServiceError(f"History entry {index} is invalid.", code="invalid_input", service="ai")
            formatted.append({"role": "assistant" if role in ("assistant", "model") else "user", "content": content})
        return formatted


@lru_cache
def get_ai_service() -> AIService:
    return AIService()
