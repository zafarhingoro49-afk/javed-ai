# Javed AI

Javed AI is a modular, open-source personal assistant starter. It includes a FastAPI REST API with server-sent event streaming, an interactive terminal client (`javed chat`), and a lightweight browser chat interface. It is designed to work with OpenAI-compatible services (including local servers) or Google's Gemini API.

> **اردو:** جاوید اے آئی ایک اوپن سورس ذاتی معاون ہے۔ اس میں ٹرمینل CLI، REST API، ویب چیٹ، انگریزی اور اردو گفتگو، اور اختیاری SQLite میموری شامل ہیں۔

## Features

- Conversation sessions with short-term context; optionally persist conversation history in SQLite.
- Provider layer for OpenAI-compatible endpoints and Gemini, configurable using environment variables.
- English and Urdu system instructions and UTF-8 chat support.
- Extensible tool catalog with safe, read-only starter hooks for web search, files/code, and calendar/tasks. Destructive operations must require explicit confirmation before implementation.
- Request validation and process-local rate limiting in the API.
- Tests, Ruff linting, and GitHub Actions CI.

This is a starter, not a fully autonomous agent: tools are not invoked by the model yet, and placeholder integrations do not access third-party services. Never expose the API publicly without adding authentication and a production-grade rate limiter.

## Requirements

- Python 3.11+
- An API key for a hosted provider, or a local OpenAI-compatible server (such as Ollama)

## Local setup

```bash
git clone https://github.com/zafarhingoro49-afk/javed-ai.git
cd javed-ai
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
cp .env.example .env
```

Edit `.env` and set `JAVED_PROVIDER`, `JAVED_MODEL`, and the relevant key/base URL. Start the API:

```bash
uvicorn javed_ai.api:app --app-dir backend --reload
```

In another terminal, with the virtual environment activated:

```bash
javed chat
```

Open `frontend/index.html` directly in a browser to use the minimal UI. For browser access across origins, configure `JAVED_CORS_ORIGINS` to the exact origin serving the UI, or serve `frontend/` from the API host. The UI defaults to `http://127.0.0.1:8000`.

Run tests and lint:

```bash
pytest
ruff check .
```

## Configuration

All settings are optional environment variables; see [`.env.example`](.env.example). Supported providers:

| Provider | Required settings | Notes |
|---|---|---|
| `openai` | `JAVED_API_KEY`, `JAVED_MODEL` | Uses `JAVED_BASE_URL` when set; this supports OpenAI-compatible cloud APIs and local servers. |
| `gemini` | `JAVED_API_KEY`, `JAVED_MODEL` | Uses Google's `generateContent` and `streamGenerateContent` API. |

Set `JAVED_SQLITE_PATH` to a file path (for example `./data/javed.sqlite3`) to persist conversation context. Leave it empty to keep sessions in memory only. SQLite history is not encrypted; protect the file and do not store sensitive conversations without appropriate controls.

## API

- `GET /health` — health check
- `POST /chat` — JSON request `{ "message": "...", "session_id": "optional-id", "language": "en|ur" }`
- `POST /chat/stream` — same request, streaming `text/event-stream` events (`token`, then `done`)
- `DELETE /sessions/{session_id}` — clear one session's conversation history

The API binds to localhost by default. The in-memory rate limiter is per-process and resets on restart; it is only a development baseline.

## Architecture

```text
backend/javed_ai/
  api.py          FastAPI routes, request validation, streaming, rate limiting
  assistant.py    Prompt construction and conversation orchestration
  cli.py          `javed chat` HTTP client
  config.py       Environment configuration
  memory.py       In-memory and optional SQLite session history
  providers.py    OpenAI-compatible and Gemini adapters
  tools.py        Safe starter tool catalog and confirmation contract
frontend/         Dependency-free browser chat UI
tests/            Focused unit and API tests
docs/             Architecture and contribution notes
.github/workflows/ci.yml
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please open an issue before large changes, add focused tests for behavior changes, and never commit real credentials or personal data. Provider and tool integrations should be isolated behind interfaces and must not execute untrusted code or perform destructive actions without explicit user confirmation.

## GitHub setup and push instructions

The starter project is already in this repository. For a fresh fork or a local copy, update the remote and push:

```bash
git remote set-url origin https://github.com/<YOUR-USERNAME>/javed-ai.git
git add .
git commit -m "Build Javed AI starter"
git push -u origin main
```

## Roadmap ideas

- Add authenticated user accounts and a production rate limiter.
- Add opt-in semantic memory using a vector database, with retention and deletion controls.
- Implement tool invocation behind a strict allowlist, with explicit confirmation for writes/deletes.
- Add provider retries, usage limits, and observability.
- Add UI language switching, localization, and streaming markdown rendering.

## License

MIT. See [LICENSE](LICENSE).
