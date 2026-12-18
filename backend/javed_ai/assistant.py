"""Conversation orchestration."""

from collections.abc import AsyncIterator

from javed_ai.memory import MemoryStore
from javed_ai.providers import LLMProvider

SYSTEM_PROMPTS = {
    "en": "You are Javed AI, a helpful personal assistant. Be clear, safe, and concise.",
    "ur": "آپ جاوید اے آئی ہیں، ایک مددگار ذاتی معاون۔ واضح، محفوظ اور مختصر جواب دیں۔",
}


class Assistant:
    def __init__(self, provider: LLMProvider, memory: MemoryStore) -> None:
        self.provider = provider
        self.memory = memory

    def _messages(self, session_id: str, language: str, message: str) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": SYSTEM_PROMPTS[language]},
            *self.memory.get(session_id),
            {"role": "user", "content": message},
        ]

    async def respond(self, session_id: str, language: str, message: str) -> str:
        reply = await self.provider.complete(self._messages(session_id, language, message))
        self.memory.append(session_id, "user", message)
        self.memory.append(session_id, "assistant", reply)
        return reply

    async def stream(self, session_id: str, language: str, message: str) -> AsyncIterator[str]:
        messages = self._messages(session_id, language, message)
        self.memory.append(session_id, "user", message)
        fragments: list[str] = []
        async for fragment in self.provider.stream(messages):
            fragments.append(fragment)
            yield fragment
        self.memory.append(session_id, "assistant", "".join(fragments))
