"""HTTP connector: POST each caller turn as JSON, read the agent's reply.

Expected agent contract (the demo agent implements it):

    POST {endpoint}
    {"conversation_id": "...", "message": "..."}
    -> {"reply": "...", "tool_calls": [{"name": "...", "args": {...}}]}
"""

from types import TracebackType
from typing import Self

import httpx

from jaanch.connectors.base import AgentReply


class HttpConnector:
    def __init__(self, endpoint: str, timeout_s: float = 30.0) -> None:
        self.endpoint = endpoint
        self.timeout_s = timeout_s
        self._client: httpx.AsyncClient | None = None
        self._conversation_id: str | None = None

    async def start(self, conversation_id: str) -> None:
        self._conversation_id = conversation_id
        self._client = httpx.AsyncClient(timeout=self.timeout_s)

    async def send(self, text: str) -> AgentReply:
        # TODO(v0.1, week 2): POST the turn, time it, parse the reply into AgentReply,
        # and raise a clear error on non-2xx responses or invalid JSON.
        raise NotImplementedError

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
