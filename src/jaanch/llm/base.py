"""One small interface so the caller and the judge never import a vendor SDK."""

from typing import Literal, Protocol

from pydantic import BaseModel


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMClient(Protocol):
    model: str

    async def complete(self, messages: list[Message], *, temperature: float = 0.0) -> str:
        """Return the model's text reply."""
        ...
