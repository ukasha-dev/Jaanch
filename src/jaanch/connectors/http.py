"""HTTP connector: POST each caller turn as JSON, read the agent's reply.

Expected agent contract (the demo agent implements it):

    POST {endpoint}
    {"conversation_id": "...", "message": "..."}
    -> {"reply": "...", "tool_calls": [{"name": "...", "args": {...}, "result": "..."}]}

`result` is optional: what the tool returned, so the judge can tell a real detail
from an invented one.
"""

import time
from types import TracebackType
from typing import Self

import httpx
from pydantic import BaseModel, Field, ValidationError

from jaanch.connectors.base import AgentReply, ConnectorError
from jaanch.results import ToolCall


class _ReplyBody(BaseModel):
    reply: str
    tool_calls: list[ToolCall] = Field(default_factory=list)


class HttpConnector:
    def __init__(
        self,
        endpoint: str,
        timeout_s: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.endpoint = endpoint
        self.timeout_s = timeout_s
        self._transport = transport
        self._client: httpx.AsyncClient | None = None
        self._conversation_id: str | None = None

    async def start(self, conversation_id: str) -> None:
        self._conversation_id = conversation_id
        self._client = httpx.AsyncClient(timeout=self.timeout_s, transport=self._transport)

    async def send(self, text: str) -> AgentReply:
        if self._client is None:
            raise ConnectorError("call start() before send()")
        body = {"conversation_id": self._conversation_id, "message": text}
        started = time.perf_counter()
        try:
            response = await self._client.post(self.endpoint, json=body)
        except (httpx.HTTPError, httpx.InvalidURL) as exc:
            detail = f"{type(exc).__name__} {exc}".strip()
            raise ConnectorError(f"agent at {self.endpoint}: {detail}") from exc
        latency_ms = (time.perf_counter() - started) * 1000
        if not response.is_success:
            detail = f"HTTP {response.status_code} {response.text[:300]}".strip()
            raise ConnectorError(f"agent at {self.endpoint}: {detail}")
        try:
            parsed = _ReplyBody.model_validate_json(response.content)
        except ValidationError as exc:
            raise ConnectorError(
                f'agent at {self.endpoint}: expected JSON like {{"reply": "...", "tool_calls": []}}'
            ) from exc
        return AgentReply(text=parsed.reply, tool_calls=parsed.tool_calls, latency_ms=latency_ms)

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.close()
