# CodeMentor AI

CodeMentor AI is a full-stack AI-powered code analysis tool. Users can paste source code into a web editor, choose a language, and receive structured guidance from a FastAPI backend powered by OpenRouter.

The application helps users generate:

- Code explanations
- Bug, style, and security issue detection
- Code optimization suggestions
- Interview questions based on submitted code
- Complexity analysis
- Flowchart or visual guidance when the AI response includes flowchart syntax

## Features

- Code input editor with language selection
- Analyze button connected to the backend
- AI explanation generation
- Bug, style, and security issue detection
- Code optimization suggestions
- Interview question generation based on submitted code
- Sidebar and panel-based result sections
- Expandable / selectable result sections
- Normal text rendering for explanations, findings, recommendations, and interview answers
- Code blocks only for actual source code or optimized code
- OpenRouter-powered AI backend using the OpenAI-compatible SDK
- Section-level error handling so one failed AI section does not crash the whole analysis
- Mentor chat interface with local chat history
- CORS configured for local Vite development

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 19, TypeScript, Vite |
| Styling | Tailwind CSS, custom CSS |
| UI/Animation | Framer Motion, React Icons, react-intersection-observer |
| Editor | Monaco Editor via `@monaco-editor/react` |
| HTTP Client | Axios |
| Backend | Python, FastAPI, Uvicorn |
| Validation/Settings | Pydantic, pydantic-settings, python-dotenv |
| AI SDK | OpenAI Python SDK with OpenRouter-compatible API |
| Static Analysis | pylint, flake8, bandit |

## AI Provider

CodeMentor AI uses OpenRouter only.

Default free model:

```env
OPENROUTER_MODEL=openrouter/free
```

Optional paid model for better JSON reliability and code reasoning:

```env
OPENROUTER_MODEL=openai/gpt-4.1-mini
```

Free OpenRouter models are useful for testing, but they may return weaker, incomplete, empty, or invalid JSON responses. Paid models are generally more stable for structured code analysis.

## Folder Structure

Actual project structure:

```text
code mentor/
├── backend/
│   ├── config/
│   │   ├── exceptions.py
│   │   └── settings.py
│   ├── middleware/
│   ├── models/
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── analyze.py
│   │   ├── bugs.py
│   │   ├── chatbot.py
│   │   ├── common.py
│   │   ├── explain.py
│   │   ├── health.py
│   │   ├── history.py
│   │   ├── interview.py
│   │   └── optimize.py
│   ├── utils/
│   │   ├── ai_helpers.py
│   │   ├── analyzer.py
│   │   ├── exceptions.py
│   │   ├── gemini_service.py
│   │   └── openrouter_service.py
│   ├── .env.example
│   ├── main.py
│   └── requirements.txt
├── docs/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── animations/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── styles/
│   │   ├── types/
│   │   └── utils/
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── vite.config.ts
├── .gitignore
├── README.md
└── render.yaml
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- npm
- OpenRouter API key

## Environment Variables

Create a backend environment file by copying:

```powershell
cd backend
copy .env.example .env
```

Required backend `.env` values:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=openrouter/free
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
```

Optional:

```env
MONGODB_URI=
```

Notes:

- Do not commit `.env`.
- Commit `.env.example` so other developers know which variables are required.
- ChatGPT Plus is separate from API credits. A ChatGPT Plus subscription does not provide OpenRouter API credits.
- OpenRouter paid models require credits or a valid paid configuration.
- The backend validates `OPENROUTER_API_KEY` at startup.

Frontend environment:

```env
VITE_API_URL=http://127.0.0.1:8000
```

## Backend Setup

From the root `code mentor` folder:

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend\.env` and set your OpenRouter key.

Run the backend:

```powershell
uvicorn main:app --reload
```

The backend should start at:

```text
http://127.0.0.1:8000
```

This project currently uses `backend/main.py`. If you try:

```powershell
uvicorn app.main:app --reload
```

and receive `ModuleNotFoundError: No module named app`, verify whether your project actually has:

- `backend/app/main.py`
- `backend/app/__init__.py`

For this repository, run the command from the `backend` folder and use:

```powershell
uvicorn main:app --reload
```

## Frontend Setup

From the root `code mentor` folder:

```powershell
cd frontend
npm install
npm run dev
```

The Vite frontend runs at:

```text
http://localhost:5173
```

or:

```text
http://127.0.0.1:5173
```

## Running the Full Project

1. Start the backend first.
2. Start the frontend second.
3. Open the Vite frontend URL in your browser.
4. Paste code into the editor.
5. Choose the language.
6. Click **Analyze**.
7. Read the explanation on the homepage.
8. Open the result sections for bugs, optimization, complexity, flowchart syntax, and interview questions.

## API Endpoints

Routes are registered in `backend/routes/__init__.py`. The API prefix is `/api`.

| Method | Endpoint | Status | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | Working | Health check |
| POST | `/api/analyze` | Working | Full analysis pipeline |
| POST | `/api/explain` | Working | AI code explanation |
| POST | `/api/bugs` | Working | Static bug/style/security analysis |
| POST | `/api/optimize` | Working | AI optimization and complexity comparison |
| POST | `/api/chat` | Working | AI mentor chat |
| `/api/interview` | Partial | Router exists, no active endpoint currently |
| `/api/history` | Partial | Router exists, no active endpoint currently |

### GET `/health`

Example response:

```json
{
  "status": "healthy",
  "app": "CodeMentor AI"
}
```

### POST `/api/analyze`

Example request:

```json
{
  "code": "print('Hello World')",
  "language": "python"
}
```

The request body is validated by Pydantic:

- `code`: required string, 1 to 50,000 characters
- `language`: required string, 1 to 50 characters

Example response shape:

```json
{
  "success": true,
  "partial": false,
  "data": {
    "analysis": {
      "bugs": [],
      "security": [],
      "style": []
    },
    "explanation": {
      "summary": "...",
      "how_it_works": "...",
      "key_concepts": [],
      "tips": []
    },
    "interview": {
      "success": true,
      "count": 5,
      "questions": [
        {
          "question": "...",
          "answer": "...",
          "difficulty": "easy"
        }
      ]
    },
    "optimization": {
      "optimized_code": "...",
      "difficulty_level": "Medium",
      "flowchart_syntax": "...",
      "improvements": [],
      "complexity_comparison": {
        "original": {
          "time": "",
          "space": "",
          "notes": ""
        },
        "optimized": {
          "time": "",
          "space": "",
          "notes": ""
        },
        "verdict": ""
      }
    }
  },
  "errors": {},
  "providers": {
    "openrouter": "success",
    "analyzer": "success"
  },
  "explanation": {},
  "bugs": {},
  "optimization": {},
  "interview_questions": {}
}
```

The top-level `explanation`, `bugs`, `optimization`, and `interview_questions` fields are kept for frontend compatibility.

### POST `/api/chat`

Example request:

```json
{
  "message": "Explain this code",
  "currentCode": "print('Hello World')",
  "language": "python",
  "previousAnalysis": "Optional previous analysis summary"
}
```

Example response shape:

```json
{
  "success": true,
  "service": "openrouter",
  "action": "mentor_chat",
  "language": "python",
  "data": {
    "reply": "...",
    "follow_up_questions": [],
    "resources": [],
    "mode": "code_context"
  }
}
```

## AI Working Flow

1. User submits code from the frontend.
2. Frontend sends `code` and `language` to the FastAPI backend.
3. Backend validates the request with Pydantic.
4. Static analyzer checks Python code with pylint, flake8, and bandit.
5. Backend sends task-specific prompts to OpenRouter for explanation, interview questions, and optimization.
6. OpenRouter returns AI output.
7. Backend parses and repairs JSON where possible.
8. Backend returns a structured response with section-level success or error data.
9. Frontend displays each section in the appropriate panel.

## Error Handling

Common errors and fixes:

| Error | Meaning | Fix |
| --- | --- | --- |
| Missing `OPENROUTER_API_KEY` | Backend cannot authenticate with OpenRouter | Add a valid key to `backend/.env` |
| `401` invalid API key | OpenRouter rejected the key | Check the key and environment loading |
| `402` credits required | Paid model or provider requires credits | Use `openrouter/free` or add OpenRouter credits |
| `429` rate limit | Free model/provider is rate limited | Wait and retry later |
| Invalid JSON from free models | Free model returned malformed structured output | Backend attempts JSON repair and section fallback |
| Empty AI response | Model returned no content | Backend retries once with a shorter prompt |
| `ModuleNotFoundError: No module named app` | Wrong Uvicorn module path | Use `uvicorn main:app --reload` from `backend` |
| CORS error from Vite | Frontend origin not allowed | Use `http://localhost:5173` or `http://127.0.0.1:5173` |

Section-level error handling means `/api/analyze` can still return useful results when one AI section fails.

## Model Configuration

For free testing:

```env
OPENROUTER_MODEL=openrouter/free
```

For better paid quality:

```env
OPENROUTER_MODEL=openai/gpt-4.1-mini
```

Free models may produce weaker or incomplete output and are more likely to return invalid JSON. Paid models are recommended for stable JSON responses, code explanation, optimization, bug reasoning, and interview-question generation.

## Development Notes

- Groq has been removed.
- The backend uses OpenRouter only.
- `backend/utils/gemini_service.py` is a compatibility wrapper around `OpenRouterService` so older imports continue to work.
- Keep backend response schemas consistent with `frontend/src/types/api.ts`.
- Do not log API keys.
- Do not hardcode secrets.
- Do not commit `.env`.
- Keep route behavior stable when changing service internals.

## Future Improvements

- Authentication
- Persistent history saving
- Database integration
- User accounts
- Better editor workflows
- Streaming AI responses
- Caching repeated analysis
- Lazy loading expensive result sections
- Export analysis report as PDF
- Dedicated interview endpoint implementation
- Production deployment documentation

## License

MIT License

Add your license text here.
