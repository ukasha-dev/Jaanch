"""A scripted LLM for tests and load tests: no network, no cost, deterministic."""

from collections.abc import Iterable

from jaanch.llm.base import Message


class FakeLLM:
    model = "fake"

    def __init__(self, replies: Iterable[str]) -> None:
        self._replies = list(replies)
        self.calls: list[list[Message]] = []

    async def complete(self, messages: list[Message], *, temperature: float = 0.0) -> str:
        self.calls.append(messages)
        if not self._replies:
            raise RuntimeError("FakeLLM ran out of scripted replies")
        return self._replies.pop(0)
