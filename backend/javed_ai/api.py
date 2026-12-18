"""FastAPI application."""

import asyncio
import json
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from javed_ai.assistant import Assistant
from javed_ai.config import Settings
from javed_ai.memory import MemoryStore
from javed_ai.providers import ProviderError, create_provider
from javed_ai.tools import list_tools


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str | None = Field(default=None, min_length=1, max_length=128)
    language: Literal["en", "ur"] = "en"


def create_app(settings: Settings | None = None, assistant: Assistant | None = None) -> FastAPI:
    config = settings or Settings.from_env()
    if assistant is None:
        memory = MemoryStore(config.sqlite_path, config.max_history_messages)
        assistant = Assistant(
            create_provider(config.provider, config.api_key, config.model, config.base_url),
            memory,
        )
    buckets: dict[str, deque[float]] = defaultdict(deque)
    bucket_lock = asyncio.Lock()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield

    app = FastAPI(title="Javed AI", version="0.1.0", lifespan=lifespan)
    app.state.assistant = assistant
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def rate_limit(request: Request, call_next):
        if request.url.path.startswith("/chat"):
            client = request.client.host if request.client else "unknown"
            now = time.monotonic()
            async with bucket_lock:
                bucket = buckets[client]
                while bucket and now - bucket[0] > config.rate_window_seconds:
                    bucket.popleft()
                if len(bucket) >= config.rate_limit:
                    return StreamingResponse(
                        iter([json.dumps({"detail": "Rate limit exceeded"})]),
                        status_code=429,
                        media_type="application/json",
                    )
                bucket.append(now)
        return await call_next(request)

    def validate_message(payload: ChatRequest) -> None:
        if len(payload.message) > config.max_message_chars:
            raise HTTPException(
                status_code=413,
                detail=f"message exceeds {config.max_message_chars} characters",
            )

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/tools")
    async def tools():
        return {"tools": list_tools()}

    @app.post("/chat")
    async def chat(payload: ChatRequest):
        validate_message(payload)
        session_id = payload.session_id or str(uuid.uuid4())
        try:
            reply = await assistant.respond(session_id, payload.language, payload.message)
        except ProviderError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {"session_id": session_id, "reply": reply}

    @app.post("/chat/stream")
    async def chat_stream(payload: ChatRequest):
        validate_message(payload)
        session_id = payload.session_id or str(uuid.uuid4())

        async def events():
            yield f"event: session\ndata: {json.dumps({'session_id': session_id})}\n\n"
            try:
                async for token in assistant.stream(session_id, payload.language, payload.message):
                    payload_json = json.dumps({"text": token}, ensure_ascii=False)
                    yield f"event: token\ndata: {payload_json}\n\n"
                yield "event: done\ndata: {}\n\n"
            except ProviderError as exc:
                yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.delete("/sessions/{session_id}")
    async def delete_session(session_id: str):
        assistant.memory.clear(session_id)
        return {"status": "cleared"}

    return app


app = create_app()
