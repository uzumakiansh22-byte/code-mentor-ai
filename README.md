# CodeMentor AI

CodeMentor AI is a full-stack code learning assistant. Users can analyze source code, ask follow-up questions, review saved analyses, and manage persistent mentor conversations when signed in.

The latest local project is the source of truth for this repository. The URLs below are verified local development URLs, not deployment claims:

- Frontend: `http://127.0.0.1:5173`
- Backend: `http://127.0.0.1:8000`
- Backend health: `http://127.0.0.1:8000/health`
- Supabase health: `http://127.0.0.1:8000/health/db`

## Features

- Code explanation, bug/security/style analysis, optimization, complexity comparison, flowchart syntax, and interview questions.
- AI mentor chat with optional code and previous-analysis context.
- Gemini as the primary AI provider with NVIDIA Nemotron fallback.
- Supabase Auth sign-up, sign-in, session persistence, and sign-out.
- Persistent conversations and chat messages for authenticated users.
- Inline conversation renaming with validation and Supabase persistence.
- New Chat reset that clears active chat, editor, analysis, search, errors, and temporary UI state without deleting saved history.
- Saved code-analysis history for authenticated users.
- Python static analysis through pylint, flake8, and bandit; other languages use the AI analysis path.
- Responsive glassmorphism UI built with React, Tailwind CSS, Framer Motion, and Monaco Editor.

## Architecture

```text
React + Vite frontend
        |
        | Axios API calls + Supabase Auth session JWT
        v
FastAPI backend
  |             \
  |              \ OpenAI-compatible AI providers
  |                Gemini primary -> NVIDIA fallback
  v
Supabase Auth + PostgREST
        |
        v
PostgreSQL tables protected by RLS
profiles, conversations, chat_messages,
code_analysis, search_history
```

The frontend uses the Supabase Publishable key through the existing variable name `VITE_SUPABASE_ANON_KEY`. The backend uses the Publishable key through `SUPABASE_ANON_KEY`, validates incoming Supabase Bearer tokens, and creates user-scoped PostgREST clients carrying the verified caller JWT. The backend does not trust a frontend-supplied `user_id`.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, Framer Motion, Monaco Editor, Axios |
| Backend | Python, FastAPI, Uvicorn, Pydantic Settings |
| Authentication/database | Supabase Auth, Supabase Python SDK, PostgreSQL, PostgREST, Row Level Security |
| AI | OpenAI-compatible Python client, Gemini, NVIDIA Nemotron |
| Static analysis | pylint, flake8, bandit |

## Project structure

```text
code mentor/
├── backend/
│   ├── config/                 Settings and configuration errors
│   ├── database/               Supabase client, auth, repository, migration
│   │   └── migrations/
│   ├── models/                 Legacy/shared model definitions
│   ├── routes/                 FastAPI health, AI, chat, conversation, history routes
│   ├── utils/                  AI service, parsing, static analysis, exceptions
│   ├── .env.example
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/         Auth, chat, editor, layout, results, shared UI
│   │   ├── hooks/              Auth, analysis, chat state
│   │   ├── layouts/            Navigation
│   │   ├── lib/                Supabase browser client
│   │   ├── pages/              Home and mentor chat pages
│   │   ├── services/           Backend API client
│   │   ├── types/              TypeScript API contracts
│   │   └── utils/              UI events and helpers
│   ├── .env.example
│   ├── package.json
│   └── vite.config.ts
├── DATABASE_SETUP.md
├── PROJECT_AUDIT.md
├── PROJECT_WORK_LOG.txt
├── run.ps1
├── setup.ps1
└── README.md
```

## Local installation

Prerequisites: Python 3.10+, Node.js 18+, npm, a Gemini API key and/or NVIDIA API key, and a Supabase project for authentication and persistence.

On Windows:

```powershell
.\setup.ps1
.\run.ps1
```

Or install manually:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

cd ..\frontend
npm install
```

Start the services in separate terminals:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm run dev -- --host 127.0.0.1
```

## Environment configuration

Copy the examples and fill them locally. Never commit `.env` files.

Backend `.env`:

```env
PRIMARY_AI_PROVIDER=gemini
ENABLE_AI_FALLBACK=true
AI_REQUEST_TIMEOUT=35
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
NVIDIA_API_KEY=your_nvidia_api_key_here
NVIDIA_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your_supabase_publishable_key_here
```

Frontend `.env`:

```env
VITE_API_URL=http://127.0.0.1:8000
VITE_SUPABASE_URL=https://your-project-ref.supabase.co
VITE_SUPABASE_ANON_KEY=your_supabase_publishable_key_here
```

`VITE_SUPABASE_ANON_KEY` and `SUPABASE_ANON_KEY` use the Supabase Publishable key despite the legacy variable name. Never place a Supabase Secret key, service-role key, database password, Gemini key, or NVIDIA key in frontend variables.

## Supabase setup

1. Create or select a Supabase project.
2. Put the project URL and Publishable key in the local environment files above.
3. Run `backend/database/migrations/001_initial_schema.sql` in the Supabase SQL Editor.
4. Confirm the five tables exist: `profiles`, `conversations`, `chat_messages`, `code_analysis`, and `search_history`.
5. Confirm RLS remains enabled and the authenticated own-row policies are present.
6. Start the backend and verify `/health/db`.

The migration creates user ownership constraints, timestamps, indexes, profile signup trigger behavior, and authenticated-only RLS policies. Chat messages use a composite conversation/user foreign key to prevent cross-user message injection.

## Authentication and persistence

The browser client persists the Supabase Auth session and attaches its current access token to backend API requests. Protected backend routes validate the token through Supabase Auth and derive the user identity from the verified token.

Authenticated users can:

- create, list, load, rename, and delete conversations;
- save and retrieve user-owned chat messages;
- save, list, load, and delete code-analysis history;
- view activity history.

Guests can use the AI analysis and mentor chat features, but their chat is session-only and is not written to Supabase.

## API endpoints

Health:

- `GET /health`
- `GET /health/db`

AI:

- `POST /api/analyze`
- `POST /api/explain`
- `POST /api/bugs`
- `POST /api/optimize`
- `POST /api/interview`
- `POST /api/chat`

Authenticated conversations:

- `GET|POST /api/conversations`
- `GET|PATCH|DELETE /api/conversations/{conversation_id}`
- `GET|POST /api/conversations/{conversation_id}/messages`

Authenticated history:

- `GET|PATCH /api/history/profile`
- `GET|POST /api/history/analyses`
- `GET|DELETE /api/history/analyses/{analysis_id}`
- `GET /api/history/activity`

## AI provider routing

`backend/utils/ai_service.py` owns provider selection. Gemini is tried first when `PRIMARY_AI_PROVIDER=gemini`. When fallback is enabled, NVIDIA Nemotron is tried after provider connection failures, timeouts, rate limits, unavailable models, empty responses, invalid JSON, or schema-invalid responses. NVIDIA requests disable thinking mode where required for structured responses. Route modules keep the provider-neutral response contract.

## Testing

Frontend production build:

```powershell
npm --prefix frontend run build
```

Backend syntax check:

```powershell
.\backend\.venv\Scripts\python.exe -m compileall -q backend
```

Smoke checks:

```powershell
Invoke-WebRequest http://127.0.0.1:8000/health
Invoke-WebRequest http://127.0.0.1:8000/health/db
```

Do not create real test accounts or run destructive persistence tests against real user data without a dedicated test account and explicit authorization.

## Security practices

- `.env` files, virtual environments, `node_modules`, build output, logs, caches, and local database files are ignored.
- Only Publishable Supabase keys may appear in browser configuration.
- Supabase Secret/service-role keys remain backend-only and are not required by the normal application path.
- Backend identity comes from the verified JWT, not a client-provided user ID.
- Database access is scoped through the caller JWT so PostgreSQL RLS evaluates `auth.uid()`.
- No credentials are stored in this README or the example files.

## Future improvements

These are not implemented in the current project and are intentionally left as future work:

- shared AI response caching;
- expanded static analysis for non-Python languages;
- automated browser regression coverage against a reachable staging URL;
- production deployment configuration and observability;
- pagination and virtualized rendering for very large histories.
