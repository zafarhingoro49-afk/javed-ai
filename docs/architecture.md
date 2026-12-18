# Architecture notes

The FastAPI layer validates requests and delegates chat operations to `Assistant`. The assistant prepends an English or Urdu system prompt, reads a bounded session history from `MemoryStore`, and calls the configured provider. Memory is process-local by default; setting `JAVED_SQLITE_PATH` stores the most recent session messages in SQLite.

`LLMProvider` defines complete and streaming operations. `OpenAICompatibleProvider` supports hosted-compatible endpoints and local endpoints by configuring `JAVED_BASE_URL`; `GeminiProvider` adapts Google's content API. Keep provider-specific payload handling in these adapters.

`tools.py` declares the initial integrations but does not invoke them. That is deliberate: before enabling tool calls, add argument schemas, authorization, auditing, and explicit confirmation for writes/deletes. The file/code helper must not execute untrusted code.

The `/chat/stream` endpoint emits server-sent events: `session`, zero or more `token`, then `done` (or `error`). The web UI consumes this endpoint directly.
