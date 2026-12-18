"""Model provider adapters."""

from collections.abc import AsyncIterator
from typing import Any

import httpx


class ProviderError(RuntimeError):
    """Raised when a configured model provider cannot serve a request."""


class LLMProvider:
    async def complete(self, messages: list[dict[str, str]]) -> str:
        raise NotImplementedError

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        raise NotImplementedError


class OpenAICompatibleProvider(LLMProvider):
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str | None = None,
        timeout: float = 60,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _payload(self, messages: list[dict[str, str]], stream: bool = False) -> dict[str, Any]:
        return {"model": self.model, "messages": messages, "stream": stream}

    async def complete(self, messages: list[dict[str, str]]) -> str:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=self._payload(messages),
                )
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"OpenAI-compatible provider request failed: {exc}") from exc

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=self._payload(messages, stream=True),
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = httpx.Response(200, text=data).json()
                            text = chunk["choices"][0]["delta"].get("content")
                            if text:
                                yield text
                        except (ValueError, KeyError, IndexError, TypeError) as exc:
                            raise ProviderError("Invalid streaming response from provider") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"OpenAI-compatible provider stream failed: {exc}") from exc


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model: str, timeout: float = 60) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    def _payload(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        system_parts = [m["content"] for m in messages if m["role"] == "system"]
        contents = [
            {
                "role": "model" if message["role"] == "assistant" else "user",
                "parts": [{"text": message["content"]}],
            }
            for message in messages
            if message["role"] != "system"
        ]
        payload: dict[str, Any] = {"contents": contents}
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n".join(system_parts)}]}
        return payload

    async def complete(self, messages: list[dict[str, str]]) -> str:
        url = f"{self.base_url}/models/{self.model}:generateContent"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    url,
                    headers={"x-goog-api-key": self.api_key},
                    json=self._payload(messages),
                )
                response.raise_for_status()
                return response.json()["candidates"][0]["content"]["parts"][0]["text"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"Gemini request failed: {exc}") from exc

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        url = f"{self.base_url}/models/{self.model}:streamGenerateContent"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    url,
                    params={"alt": "sse"},
                    headers={"x-goog-api-key": self.api_key},
                    json=self._payload(messages),
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        try:
                            data = httpx.Response(200, text=line[5:].strip()).json()
                            text = data["candidates"][0]["content"]["parts"][0].get("text")
                            if text:
                                yield text
                        except (ValueError, KeyError, IndexError, TypeError) as exc:
                            raise ProviderError("Invalid Gemini streaming response") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"Gemini stream failed: {exc}") from exc


def create_provider(provider: str, api_key: str, model: str, base_url: str | None) -> LLMProvider:
    if provider == "gemini":
        if not api_key:
            raise ValueError("JAVED_API_KEY is required for Gemini")
        return GeminiProvider(api_key, model)
    if provider == "openai":
        return OpenAICompatibleProvider(api_key, model, base_url)
    raise ValueError(f"Unsupported provider: {provider}")
