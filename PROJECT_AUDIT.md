# CodeMentor AI — Project Audit & AI Provider Troubleshooting Report

Date: 2026-12-24

## 1. Existing Project Architecture

- **Frontend:** React 19 + TypeScript + Vite (`frontend/`), Tailwind CSS, Framer Motion, Monaco Editor (`@monaco-editor/react`), Axios (`frontend/src/services/api.ts`). Runs on `http://127.0.0.1:5173`.
  - Active entry chain: `frontend/index.html` → `src/main.jsx` → `src/main.tsx` → `src/App.tsx`.
  - Active pages: `HomePage.tsx` (hero, code editor, `/api/analyze` flow, `ResultsPanel.tsx`) and `ChatPage.tsx` (session-only mentor chat via `/api/chat`).
- **Backend:** Python 3.14 + FastAPI + Uvicorn (`backend/`), Pydantic / `pydantic-settings`, `python-dotenv`, OpenAI Python SDK (`openai 3.74.1` using `httpx2`). Runs on `http://127.0.0.1:8000`.
  - Configuration: `backend/config/settings.py` loading `backend/.env`.
  - AI Abstraction: `backend/utils/ai_service.py` (`AIService`) with compatibility wrapper `backend/utils/gemini_service.py`.
  - Shared Helpers & Exceptions: `backend/utils/ai_helpers.py`, `backend/utils/exceptions.py`.
  - Static Analysis: `backend/utils/analyzer.py` (pylint, flake8, bandit — Python only).
  - Routes (under `/api`, except `/health`):
    - `GET /health`
    - `POST /api/analyze` (static analysis + explanation + interview questions + optimization)
    - `POST /api/explain`
    - `POST /api/bugs`
    - `POST /api/optimize`
    - `POST /api/interview` (previously an empty stub router; now active)
    - `POST /api/chat`
- **AI Provider Routing:** Primary provider configured by `PRIMARY_AI_PROVIDER` (`gemini`) with automatic fallback to `nvidia` when `ENABLE_AI_FALLBACK=true`. Both use OpenAI-compatible HTTP endpoints.

## 2. Completed Functionality (Pre-existing)

- Code editor with language selection (`python`, `javascript`, `typescript`, `java`, `cpp`, `go`, `rust`).
- Full analysis UI (`ResultsPanel.tsx`) displaying Explanation, Bug Detection (bugs/security/style), Optimization, Complexity Analysis, Flowchart syntax, and Interview Questions.
- Session-only AI Mentor chat (`ChatPage.tsx` + `useChat.ts`, no database/MongoDB dependency).
- Static Python analysis via pylint, flake8, and bandit.
- CORS configuration allowing `http://localhost:5173`, `http://127.0.0.1:5173`, and `http://localhost:3000`.
- OpenRouter/Groq migration to Gemini primary + NVIDIA Nemotron fallback already started in working tree.

## 3. Actual Problems Discovered & Root Causes

### API Credential Diagnosis (No Keys Exposed)
- **`GEMINI_API_KEY`:** Valid and correctly loaded from `backend/.env` (`len=53`, `AQ.` prefix, no whitespace/quotes/non-ASCII). `GET https://generativelanguage.googleapis.com/v1beta/openai/models` returned **HTTP 200** (75 models) and native `GET /v1beta/models` returned **HTTP 200**.
- **`NVIDIA_API_KEY`:** Valid and correctly loaded from `backend/.env` (`len=70`, `nvapi-` prefix, no whitespace/quotes/non-ASCII). `GET https://integrate.api.nvidia.com/v1/models` returned **HTTP 200** (33 models).

### Root Causes of Provider Failures

1. **Gemini model overload / deprecation (`gemini-flash-latest` & `gemini-2.5-flash`):**
   - `gemini-flash-latest` (configured in `backend/.env` and `settings.py`) returned **HTTP 503 UNAVAILABLE** (`"This model is currently experiencing high demand"`) on 3 of 4 live `AIService` calls and **HTTP 429** on the 4th, causing requests to fail over to NVIDIA.
   - `gemini-2.5-flash` and `gemini-2.5-flash-lite` returned **HTTP 404** (`"no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite"`).
   - `gemini-3.5-flash` was slow (17.11s), `gemini-3.6-flash` returned invalid JSON without JSON mode, `gemini-3.7-flash` timed out (>20s), and `gemini-3.8-flash` returned HTTP 503.
   - `gemini-3.5-flash-lite` responded consistently in 1.6s–5.8s with valid JSON.

2. **NVIDIA Nemotron reasoning token exhaustion (verified):**
   - `nvidia/nemotron-3.5-lightning-30b-a3b` without `extra_body={"chat_template_kwargs": {"enable_thinking": False}}` consumed all 300 `max_tokens` inside `reasoning_content` and returned `content=None` (`finish_reason=length`).
   - With `enable_thinking=False` enabled, NVIDIA returned clean JSON content with `reasoning_tokens=0`.

3. **NVIDIA occasional malformed JSON without `response_format`:**
   - During live fallback testing without JSON mode, NVIDIA returned malformed JSON on an `interview` request.
   - Probing confirmed `nvidia/nemotron-3.5-lightning-30b-a3b` supports `response_format={"type": "json_object"}` (HTTP 200, valid JSON).

4. **Interview invalid JSON did NOT trigger fallback (Bug in `ai_service.py`):**
   - `_request_json()` checked `"invalid JSON" in str(payload.get("error", ""))`, but `_default_payload("interview")` returned `"error": "No interview questions generated."`. Malformed JSON on interview requests silently skipped fallback and returned empty questions with outer `success: True`.

5. **Empty / schema-mismatched JSON did NOT trigger fallback (Bug in `ai_service.py`):**
   - Responses like `{"questions": []}`, `{}`, or empty `summary`/`reply`/`optimized_code` were accepted instead of falling back to the next provider.

6. **Per-request client creation & implicit SDK retries caused slow fallback (Bug in `ai_service.py`):**
   - A new `OpenAI(...)` client was instantiated on every call with `timeout=45.0` and default `max_retries=2`. Combined with the outer 2-attempt loop, a failing provider could retry up to 6 times before falling back.

7. **`APITimeoutError` masked as `APIConnectionError` & missing HTTP status mappings:**
   - `APITimeoutError` subclasses `APIConnectionError`, so timeouts were reported as generic connection errors.
   - `routes/common.py` lacked status mappings for `"timeout"` (504) and `"provider_unavailable"` (503).
   - `utils/exceptions.py` hardcoded `"service": "gemini"` even for NVIDIA or multi-provider failures.

8. **`parse_json_response()` corrupted embedded markdown code fences:**
   - `cleaned.replace("```json", "").replace("```", "")` ran before `json.loads()`, stripping triple backticks inside valid JSON string values (such as code examples in `reply`, `how_it_works`, or `optimized_code`).

9. **`/api/analyze` executed sequentially instead of in parallel:**
   - Although documented as parallel, `routes/analyze.py` awaited static analysis, explanation, interview, and optimization one after another.

10. **Frontend error unwrapping bug (`frontend/src/services/api.ts`):**
    - FastAPI `HTTPException(detail=error.to_dict())` wraps error objects under `response.data.detail.error.message`. `getBackendMessage()` only checked `response.data.error.message` and string `response.data.detail`, so real backend provider errors collapsed to generic Axios status messages.

11. **Stale/incomplete files:**
    - `backend/routes/interview.py` was an empty router with no `POST` handler.
    - `setup.ps1` still checked for `OPENROUTER_API_KEY`.
    - `README.md` still recommended `gemini-2.5-flash` (now HTTP 404) and listed `/api/interview` as inactive.
    - `backend/main.py` did not initialize root logging, hiding `logger.info` / `logger.warning` provider fallback diagnostics.

## 4. Files Modified

- `backend/.env` — updated `GEMINI_MODEL` from `gemini-flash-latest` to `gemini-3.5-flash-lite` (no API keys modified or exposed).
- `backend/.env.example` — updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite`.
- `backend/config/settings.py` — updated default `gemini_model` to `gemini-3.5-flash-lite`; added configurable `ai_request_timeout` (default `35.0s`, range `5.0–120.0`).
- `backend/utils/exceptions.py` — added configurable `service` field (default `"ai"`) to `GeminiServiceError` while keeping the class name backward-compatible.
- `backend/utils/ai_helpers.py` — added `extract_json_object()` parsing directly before stripping `<think>...</think>` blocks, outer code fences, surrounding prose, or trailing commas; preserved `parse_json_response()` compatibility.
- `backend/utils/ai_service.py` — cached one `OpenAI` client per provider with `max_retries=0` and configurable timeout; distinguished `APITimeoutError` from `APIConnectionError`; enabled `response_format={"type": "json_object"}` for both Gemini and NVIDIA with automatic single retry without `response_format` on HTTP 400 rejection; retained `chat_template_kwargs.enable_thinking=False` for NVIDIA; increased `max_tokens` (`interview`: 1600, `optimization`: 2000, `mentor_chat`: 1000); added strict payload validation (`_validate_payload`) and reliable parse-failure fallback across all sections; improved structured logging and multi-provider error aggregation; added HTTP 403/404 status messages.
- `backend/routes/common.py` — added `"timeout": 504` and `"provider_unavailable": 503` to `BASE_STATUS_BY_CODE`.
- `backend/routes/analyze.py` — switched pipeline to true concurrent execution with `asyncio.gather(..., return_exceptions=True)`; added backward-compatible `providers.ai_sections` map showing which provider served each section; cleaned up redundant status overwrite and full-payload interview logging.
- `backend/routes/interview.py` — implemented `POST /api/interview` calling `generate_interview_questions()`.
- `backend/main.py` — configured standard `INFO` logging format when no root handler exists; added NVIDIA model display at startup.
- `frontend/src/services/api.ts` — fixed `getBackendMessage()` to unwrap FastAPI's `detail.error.message` envelope.
- `setup.ps1` — replaced legacy `OPENROUTER_API_KEY` warning check with `GEMINI_API_KEY` / `NVIDIA_API_KEY`.
- `README.md` — updated model examples and `/api/interview` endpoint status.

## 5. Fixes Implemented (Summary)

- Switched Gemini default model from overloaded `gemini-flash-latest` to verified `gemini-3.5-flash-lite`.
- Kept NVIDIA `nemotron-3.5-lightning-30b-a3b` fallback with `enable_thinking=False` and guarded `response_format={"type": "json_object"}`.
- Guaranteed fast, deterministic fallback across all failure modes (timeout, connection error, 404/429/503, empty response, invalid/truncated JSON, empty schema payload).
- Parallelized `/api/analyze` so all 4 tasks run concurrently.
- Exposed active `POST /api/interview` endpoint.
- Preserved full frontend UI/UX, animations, layout, and existing response contracts while fixing backend error message display.

## 6. Tests Performed & Results

| Test | Command / Method | Result |
| --- | --- | --- |
| Credential & `/models` check | `probe_providers.py` | **PASS** — Gemini OpenAI `/models` 200 (75 models), native `/v1beta/models` 200, NVIDIA `/models` 200 (33 models) |
| Gemini model comparison | `probe_models.py` | `gemini-flash-latest`: 503/429; `gemini-2.5-flash`: 404; `gemini-3.5-flash-lite`: 1.96s valid JSON |
| NVIDIA thinking toggle check | `probe_providers.py` | With `enable_thinking=False`: 200 valid JSON (`reasoning_tokens=0`). Without: `content=None`, `finish_reason=length` |
| Backend syntax compilation | `python -m compileall -q backend/...` | **PASS** |
| Unit tests (JSON repair, interview fallback, empty schema fallback, timeout/503/504 mapping, `response_format` 400 retry, empty retry) | `test_unit_ai_service.py` | **PASS** (7/7) |
| Gemini-only live suite (no fallback) | `test_live_e2e.py` | **PASS** — `explain_code` 2.35s, `interview` 2.90s (5 Qs), `optimize_code` 1.67s, `mentor_chat` 5.81s |
| NVIDIA-only live suite (no fallback) | `test_live_e2e.py` | **PASS** — `explain_code` 5.24s, `interview` 8.32s (5 Qs), `optimize_code` 3.40s, `mentor_chat` 1.40s |
| Live automatic fallback (Gemini 404 → NVIDIA with guarded JSON mode) | `test_verify_fix.py` | **PASS** — `explain_code` 8.19s, `interview_1` 5.94s, `interview_2` 11.65s, `optimize_code` 7.41s, `mentor_chat` 7.15s (all `service=nvidia`) |
| Live FastAPI server routes | `test_live_e2e.py` & `test_verify_fix.py` | **PASS** — `/health` 200, CORS `OPTIONS` 200 (`127.0.0.1:5173` & `localhost:5173`), `/api/bugs` 200 (7.40s), `/api/explain` 200 (2.13s), `/api/interview` 200 (1.65s), `/api/optimize` 200 (2.46s), `/api/chat` 200 (1.93s), `/api/analyze` parallel 200 (7.98s, `partial=False`, all 3 AI sections served by `gemini`), empty code 422 |
| Frontend production build | `npm --prefix frontend run build` (`tsc -b && vite build`) | **PASS** — `dist/assets/index-Pr8pVLJL.js` (424.94 kB, gzip 137.03 kB) |

Note on initial test run: the first run of `test_live_e2e.py` hit two issues that were immediately resolved/explained:
1. One NVIDIA `interview` fallback call returned malformed JSON prior to enabling guarded `response_format={"type": "json_object"}` for NVIDIA; after enabling it, all 5 fallback calls including two `interview` calls passed.
2. The first `/api/analyze` HTTP request timed out only because the test harness attached `stdout=subprocess.PIPE` to Uvicorn without draining it; switching the test harness to a log file completed `POST /api/analyze` in 7.98s with HTTP 200.

## 7. Remaining Limitations

- **Gemini temporary 503 spikes under concurrent burst:** Even on `gemini-3.5-flash-lite`, firing 3 simultaneous requests can occasionally encounter transient HTTP 503 spikes during high demand; automatic fallback to NVIDIA absorbs these cleanly.
- **Unused legacy env vars in `backend/.env`:** Unused `OPENROUTER_*` entries remain in `backend/.env` (safely ignored by Pydantic `extra="ignore"`). You may remove them manually when convenient.
- **Chat context wiring (frontend):** `HomePage.tsx` computes `previousAnalysis` locally, while `ChatPage.tsx` currently sends chat messages without forwarding `currentCode`, `language`, or `previousAnalysis`. Left unchanged to avoid unrelated UI refactoring.
- **Static analysis scope:** `CodeAnalyzer` supports Python only (pylint, flake8, bandit); other languages return empty static analysis lists.
- **Live browser console check:** Full automated browser DOM/console click-through was not executed in this terminal environment; backend HTTP endpoints, CORS preflight, error payload structure, and TypeScript production build were all verified directly.
- **Browserslist warning:** Vite reports `caniuse-lite` is 7 months old (non-blocking warning).
- **Empty placeholder files:** `backend/utils/parser.py`, `backend/utils/complexity.py`, and `render.yaml` are empty pre-existing files; left untouched.
