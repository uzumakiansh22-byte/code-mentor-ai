"""
OpenRouter AI service for explanation, optimization, interview questions, and chat.
"""

from functools import lru_cache
from typing import Any

from openai import APIConnectionError, APIStatusError, OpenAI, RateLimitError

from config.settings import Settings, get_settings
from utils.ai_helpers import (
    build_success_response,
    parse_json_response,
    validate_code_and_language,
    validate_message,
)
from utils.exceptions import GeminiServiceError

DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_OPENROUTER_MODEL = "openrouter/free"
STRICT_JSON_PREFIX = (
    "You are a strict JSON API. Return ONLY valid JSON. Do not use markdown. "
    "Do not use code fences. Do not add explanation outside JSON. "
    "All strings must be properly closed. If unsure, return an empty valid structure. "
)


class OpenRouterService:
    """Reusable wrapper around the OpenRouter OpenAI-compatible API."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._api_key = api_key or self._settings.openrouter_api_key
        self._model = model or self._settings.openrouter_model
        self._base_url = base_url or self._settings.openrouter_base_url
        self._client: OpenAI | None = None

        print("OpenRouter selected model:", self._model)
        print("OpenRouter API key configured:", bool(self._api_key))

    @property
    def client(self) -> OpenAI:
        """Lazy OpenRouter client."""
        if self._client is None:
            self._client = OpenAI(
                api_key=self._api_key,
                base_url=self._base_url,
                timeout=30.0,
            )
        return self._client

    def explain_code(self, code: str, language: str) -> dict[str, Any]:
        validate_code_and_language(code, language, GeminiServiceError)
        system_prompt = (
            STRICT_JSON_PREFIX +
            "You explain code clearly. Respond only with JSON: "
            '{"summary":"string","how_it_works":"string",'
            '"key_concepts":["string"],"tips":["string"]}'
        )
        user_prompt = f"Explain this {language} code:\n```{language}\n{code}\n```"
        payload = self._request_json(
            "explanation",
            system_prompt,
            user_prompt,
            max_tokens=1200,
        )
        return build_success_response(
            "openrouter",
            "explain_code",
            language=language,
            data={
                "summary": payload.get("summary", ""),
                "how_it_works": payload.get("how_it_works", ""),
                "key_concepts": payload.get("key_concepts", []),
                "tips": payload.get("tips", []),
            },
        )

    def generate_interview_questions(
        self,
        code: str,
        language: str,
        *,
        count: int = 5,
    ) -> dict[str, Any]:
        validate_code_and_language(code, language, GeminiServiceError)
        system_prompt = (
            "You are a technical interviewer. Return ONLY valid JSON. "
            "Do not use markdown. Do not use code fences. "
            "Do not add explanation outside JSON. All strings must be properly closed. "
            "If unsure, return an empty valid structure. "
            "Generate concise coding interview questions based on the provided code. "
            "Return at least 5 questions. JSON format: "
            '{"questions":[{"question":"string","answer":"string","difficulty":"easy"}]}'
        )
        user_prompt = (
            f"Create exactly {count} interview questions for this {language} code:\n"
            f"```{language}\n{code}\n```"
        )
        payload = self._request_json(
            "interview",
            system_prompt,
            user_prompt,
            max_tokens=1200,
        )
        questions = payload.get("questions", [])
        if not isinstance(questions, list):
            raise GeminiServiceError(
                "OpenRouter returned an invalid questions format.",
                code="invalid_response",
            )
        normalized_questions = []
        for item in questions:
            if not isinstance(item, dict):
                continue
            question = str(item.get("question", "")).strip()
            if not question:
                continue
            normalized_questions.append(
                {
                    "question": question,
                    "answer": str(item.get("answer") or item.get("hint") or "").strip(),
                    "difficulty": str(item.get("difficulty") or "easy").strip().lower(),
                }
            )
        return build_success_response(
            "openrouter",
            "generate_interview_questions",
            language=language,
            data={
                "success": bool(normalized_questions),
                "count": len(normalized_questions),
                "questions": normalized_questions,
                **(
                    {}
                    if normalized_questions
                    else {"error": "No interview questions generated."}
                ),
            },
        )

    def optimize_code(self, code: str, language: str) -> dict[str, Any]:
        validate_code_and_language(code, language, GeminiServiceError)
        system_prompt = (
            STRICT_JSON_PREFIX +
            "You optimize code and explain tradeoffs. Respond only with JSON: "
            '{"optimized_code":"string","difficulty_level":"Easy|Medium|Hard",'
            '"flowchart_syntax":"string","improvements":[{"title":"string",'
            '"description":"string","impact":"high|medium|low"}],'
            '"complexity_comparison":{"original":{"time":"string","space":"string",'
            '"notes":"string"},"optimized":{"time":"string","space":"string",'
            '"notes":"string"},"verdict":"string"}}'
        )
        user_prompt = f"Optimize this {language} code:\n```{language}\n{code}\n```"
        payload = self._request_json(
            "optimization",
            system_prompt,
            user_prompt,
            max_tokens=1500,
        )
        return build_success_response(
            "openrouter",
            "optimize_code",
            language=language,
            data={
                "optimized_code": payload.get("optimized_code", ""),
                "difficulty_level": payload.get("difficulty_level", "Medium"),
                "flowchart_syntax": payload.get("flowchart_syntax", ""),
                "improvements": payload.get("improvements", []),
                "complexity_comparison": payload.get(
                    "complexity_comparison",
                    {
                        "original": {"time": "", "space": "", "notes": ""},
                        "optimized": {"time": "", "space": "", "notes": ""},
                        "verdict": "",
                    },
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
        system_prompt = (
            STRICT_JSON_PREFIX +
            "You are CodeMentor AI. Respond only with JSON: "
            '{"reply":"string","follow_up_questions":["string"],"resources":["string"]}'
        )
        context = [message.strip()]
        if previous_analysis and previous_analysis.strip():
            context.append(f"Previous analysis:\n{previous_analysis.strip()}")
        if has_code:
            lang = (language or "text").strip()
            context.append(f"Current code ({lang}):\n```{lang}\n{code.strip()}\n```")
        messages = self._format_chat_history(history)
        messages.append({"role": "user", "content": "\n\n".join(context)})
        raw_text = self._chat_completion(
            "mentor_chat",
            system_prompt,
            messages,
            max_tokens=700,
            temperature=0.5,
        )
        payload = parse_json_response(
            raw_text,
            GeminiServiceError,
            service_name="OpenRouter",
            default={
                "reply": "AI response could not be parsed.",
                "follow_up_questions": [],
                "resources": [],
                "success": False,
                "error": "OpenRouter returned invalid JSON.",
            },
        )
        return build_success_response(
            "openrouter",
            "mentor_chat",
            language=(language or "general").strip().lower(),
            data={
                "reply": payload.get("reply", ""),
                "follow_up_questions": payload.get("follow_up_questions", []),
                "resources": payload.get("resources", []),
                "mode": "code_context" if has_code else "general",
            },
        )

    def _request_json(
        self,
        section: str,
        system_prompt: str,
        user_prompt: str,
        *,
        max_tokens: int,
        temperature: float = 0.4,
    ) -> dict[str, Any]:
        raw_text = self._chat_completion(
            section,
            system_prompt,
            [{"role": "user", "content": user_prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        payload = parse_json_response(
            raw_text,
            GeminiServiceError,
            service_name="OpenRouter",
            default=self._default_payload(section),
        )
        if payload.get("success") is False and payload.get("error") == "OpenRouter returned invalid JSON.":
            retry_text = self._chat_completion(
                section,
                system_prompt,
                [{"role": "user", "content": f"{user_prompt}\n\nReturn shorter JSON only."}],
                max_tokens=max(500, min(max_tokens, 900)),
                temperature=0.1,
            )
            payload = parse_json_response(
                retry_text,
                GeminiServiceError,
                service_name="OpenRouter",
                default=self._default_payload(section),
            )
        return payload

    def _chat_completion(
        self,
        section: str,
        system_prompt: str,
        messages: list[dict[str, str]],
        *,
        max_tokens: int,
        temperature: float,
    ) -> str:
        print(f"OpenRouter section: {section}")
        print(f"OpenRouter request reached provider with model: {self._model}")
        response = self._create_completion(
            system_prompt,
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )

        if self._extract_content(response):
            return self._extract_content(response)

        print(f"OpenRouter returned empty response for {section}; retrying once.")
        retry_response = self._create_completion(
            system_prompt,
            self._shorten_messages(messages),
            max_tokens=max(500, min(max_tokens, 800)),
            temperature=0.1,
        )
        content = self._extract_content(retry_response)
        if not content:
            return ""
        return content

    def _create_completion(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
        *,
        max_tokens: int,
        temperature: float,
    ) -> Any:
        try:
            response = self.client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    *messages,
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=max_tokens,
            )
        except RateLimitError as exc:
            raise GeminiServiceError(
                "OpenRouter free model rate limit reached. Please try again shortly.",
                code="rate_limit",
            ) from exc
        except APIConnectionError as exc:
            raise GeminiServiceError(
                "Could not connect to OpenRouter.",
                code="connection_error",
            ) from exc
        except APIStatusError as exc:
            raise self._map_status_error(exc) from exc
        except Exception as exc:
            raise GeminiServiceError(
                "Unexpected error while calling OpenRouter.",
                code="api_error",
                details={"type": type(exc).__name__},
            ) from exc

        return response

    @staticmethod
    def _extract_content(response: Any) -> str:
        if (
            response is None
            or not getattr(response, "choices", None)
            or not response.choices[0].message
            or not response.choices[0].message.content
        ):
            return ""
        return response.choices[0].message.content.strip()

    @staticmethod
    def _shorten_messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
        shortened: list[dict[str, str]] = []
        for message in messages:
            content = message.get("content", "")
            shortened.append({**message, "content": content[:2500]})
        return shortened

    @staticmethod
    def _default_payload(section: str) -> dict[str, Any]:
        if section == "explanation":
            return {
                "summary": "AI response could not be parsed.",
                "how_it_works": "",
                "explanation": [],
                "key_points": [],
                "key_concepts": [],
                "tips": [],
                "success": False,
                "error": "OpenRouter returned invalid JSON.",
            }
        if section == "interview":
            return {
                "questions": [],
                "success": False,
                "error": "No interview questions generated.",
            }
        if section == "optimization":
            return {
                "optimized_code": "",
                "improvements": [],
                "time_complexity": "",
                "space_complexity": "",
                "difficulty_level": "",
                "flowchart_syntax": "",
                "complexity_comparison": {
                    "original": {"time": "", "space": "", "notes": ""},
                    "optimized": {"time": "", "space": "", "notes": ""},
                    "verdict": "",
                },
                "success": False,
                "error": "OpenRouter returned invalid JSON.",
            }
        return {
            "success": False,
            "error": "OpenRouter returned invalid JSON.",
        }

    @staticmethod
    def _map_status_error(exc: APIStatusError) -> GeminiServiceError:
        status_code = exc.status_code
        print("OpenRouter provider error status:", status_code)
        reason = exc.message or str(exc)

        if status_code == 401:
            message = "Invalid or missing OpenRouter API key."
            code = "api_error"
        elif status_code == 402:
            message = (
                "OpenRouter credits required for this model. Use openrouter/free "
                "or another :free model, or add credits for paid models."
            )
            code = "api_error"
        elif status_code == 429:
            message = "OpenRouter free model rate limit reached. Please try again shortly."
            code = "rate_limit"
        elif status_code in (500, 502, 503):
            message = "OpenRouter or the selected provider is temporarily unavailable."
            code = "api_error"
        else:
            message = f"OpenRouter API error: {reason}"
            code = "api_error"

        return GeminiServiceError(
            message,
            code=code,
            details={"status_code": status_code, "reason": reason},
        )

    @staticmethod
    def _format_chat_history(
        history: list[dict[str, str]] | None,
    ) -> list[dict[str, str]]:
        if not history:
            return []
        formatted: list[dict[str, str]] = []
        for index, turn in enumerate(history):
            role = turn.get("role", "").strip().lower()
            content = turn.get("content", "").strip()
            if not content:
                raise GeminiServiceError(
                    f"History entry {index} has empty content.",
                    code="invalid_input",
                )
            if role == "user":
                openai_role = "user"
            elif role in ("assistant", "model"):
                openai_role = "assistant"
            else:
                raise GeminiServiceError(
                    f"History entry {index} has invalid role: {role}",
                    code="invalid_input",
                    details={"valid_roles": ["user", "assistant"]},
                )
            formatted.append({"role": openai_role, "content": content})
        return formatted


@lru_cache
def get_openrouter_service() -> OpenRouterService:
    return OpenRouterService()
