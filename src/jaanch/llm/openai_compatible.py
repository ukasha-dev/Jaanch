"""One adapter for every provider that speaks the OpenAI chat-completions format.

Groq, Gemini and Ollama all do, so they differ only in address and API key.
"""

import asyncio
import os
import re
import time
from collections.abc import Awaitable, Callable

import httpx
from pydantic import BaseModel, Field, ValidationError

from jaanch.config import LLMConfig, Provider
from jaanch.llm.base import Completion, LLMError, Message

# provider -> (base URL, environment variable holding the key, or None if no key is needed)
PROVIDERS: dict[Provider, tuple[str, str | None]] = {
    Provider.GROQ: ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    Provider.GEMINI: (
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "GEMINI_API_KEY",
    ),
    Provider.OLLAMA: ("http://localhost:11434/v1", None),
}

# Some reasoning models put their thinking in the reply itself.
THINKING = re.compile(r"^\s*<think>.*?</think>", re.DOTALL)

MAX_RETRIES = 5
MAX_WAIT_S = 60.0


class _Message(BaseModel):
    content: str | None = None


class _Choice(BaseModel):
    message: _Message


class _Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0


class _Response(BaseModel):
    model: str | None = None
    choices: list[_Choice] = Field(min_length=1)
    usage: _Usage | None = None


class OpenAICompatibleLLM:
    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str | None = None,
        timeout_s: float = 60.0,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        requests_per_minute: int | None = None,
        max_output_tokens: int | None = None,
    ) -> None:
        self.model = model
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._api_key = api_key
        self._timeout_s = timeout_s
        self._transport = transport
        self._sleep = sleep
        self._interval_s = 60 / requests_per_minute if requests_per_minute else 0.0
        self._next_slot = 0.0
        self._max_output_tokens = max_output_tokens

    async def complete(
        self, messages: list[Message], *, temperature: float = 0.0, seed: int | None = None
    ) -> Completion:
        body: dict[str, object] = {
            "model": self.model,
            "messages": [m.model_dump() for m in messages],
            "temperature": temperature,
        }
        if self._max_output_tokens is not None:
            body["max_tokens"] = self._max_output_tokens
        if seed is not None:
            body["seed"] = seed
        response = await self._post(body)
        try:
            parsed = _Response.model_validate_json(response.content)
        except ValidationError as exc:
            raise LLMError(f"{self.model}: reply is not a chat completion") from exc
        text = THINKING.sub("", parsed.choices[0].message.content or "").strip()
        if not text:
            raise LLMError(f"{self.model}: empty reply")
        usage = parsed.usage or _Usage()
        return Completion(
            text=text,
            model=parsed.model or self.model,
            input_tokens=usage.prompt_tokens,
            output_tokens=usage.completion_tokens,
        )

    async def _wait_for_slot(self) -> None:
        """Space requests out so a run stays under the provider's rate limit (NFR-4)."""
        now = time.monotonic()
        slot = max(now, self._next_slot)
        self._next_slot = slot + self._interval_s
        if slot > now:
            await self._sleep(slot - now)

    async def _post(self, body: dict[str, object]) -> httpx.Response:
        """POST, retrying rate limits, server errors and dropped connections (NFR-4)."""
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        async with httpx.AsyncClient(
            timeout=self._timeout_s, transport=self._transport, headers=headers
        ) as client:
            for retry in range(MAX_RETRIES + 1):
                wait = float(2**retry)
                await self._wait_for_slot()
                try:
                    response = await client.post(self._url, json=body)
                except httpx.TransportError as exc:
                    problem = f"{type(exc).__name__} {exc}".strip()
                else:
                    if response.is_success:
                        return response
                    problem = f"HTTP {response.status_code} {response.text[:300]}".strip()
                    if response.status_code != 429 and response.status_code < 500:
                        break
                    wait = _retry_after(response) or wait
                    if wait > MAX_WAIT_S:  # e.g. a daily quota: waiting it out would hang the run
                        break
                if retry < MAX_RETRIES:
                    await self._sleep(wait)
        if self._api_key:
            problem = problem.replace(self._api_key, "***")
        raise LLMError(f"{self.model}: {problem}")


def _retry_after(response: httpx.Response) -> float | None:
    try:
        return max(0.0, float(response.headers["retry-after"]))
    except (KeyError, ValueError):
        return None


def build_llm(config: LLMConfig) -> OpenAICompatibleLLM:
    default_url, key_variable = PROVIDERS[config.provider]
    api_key = os.environ.get(key_variable) if key_variable else None
    if key_variable and not api_key:
        raise LLMError(f"set the {key_variable} environment variable to use {config.provider}")
    return OpenAICompatibleLLM(
        model=config.model,
        base_url=config.base_url or default_url,
        api_key=api_key,
        timeout_s=config.timeout_s,
        requests_per_minute=config.requests_per_minute,
        max_output_tokens=config.max_output_tokens,
    )
