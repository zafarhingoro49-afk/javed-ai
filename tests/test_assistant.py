import pytest
from javed_ai.assistant import Assistant
from javed_ai.memory import MemoryStore


class CapturingProvider:
    def __init__(self):
        self.messages = []

    async def complete(self, messages):
        return "reply"

    async def stream(self, messages):
        self.messages = messages
        yield "reply"


@pytest.mark.asyncio
async def test_stream_sends_new_user_message_once_and_saves_reply():
    provider = CapturingProvider()
    memory = MemoryStore()
    assistant = Assistant(provider, memory)

    assert [part async for part in assistant.stream("s1", "en", "hello")] == ["reply"]
    assert [item["content"] for item in provider.messages if item["role"] == "user"] == ["hello"]
    assert memory.get("s1")[-1] == {"role": "assistant", "content": "reply"}
