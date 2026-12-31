"""The interface every connector implements.

The runner only sees this protocol, so adding Pipecat, LiveKit or Vapi later
means writing one new class, not touching the runner or the scorers.
"""

from types import TracebackType
from typing import Protocol, Self

from pydantic import BaseModel, Field

from jaanch.results import ToolCall


class ConnectorError(Exception):
    """The agent could not be reached or broke the connector's contract."""


class AgentReply(BaseModel):
    text: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    latency_ms: float | None = None


class AgentConnector(Protocol):
    async def start(self, conversation_id: str) -> None:
        """Open a session with the agent (a new chat, socket or call)."""
        ...

    async def send(self, text: str) -> AgentReply:
        """Send one caller turn and wait for the agent's reply."""
        ...

    async def close(self) -> None: ...

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...
