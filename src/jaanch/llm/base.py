"""One small interface so the caller and the judge never import a vendor SDK."""

from typing import Literal, Protocol

from pydantic import BaseModel


class LLMError(Exception):
    """The model could not be reached or gave no usable reply."""


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class Completion(BaseModel):
    text: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMClient(Protocol):
    model: str

    async def complete(
        self, messages: list[Message], *, temperature: float = 0.0, seed: int | None = None
    ) -> Completion:
        """Return the model's reply, or raise LLMError."""
        ...
