"""A scripted LLM for tests and load tests: no network, no cost, deterministic."""

from collections.abc import Iterable

from jaanch.llm.base import Completion, Message


class FakeLLM:
    model = "fake"
    INPUT_TOKENS = 10
    OUTPUT_TOKENS = 3

    def __init__(self, replies: Iterable[str]) -> None:
        self._replies = list(replies)
        self.calls: list[list[Message]] = []

    async def complete(
        self, messages: list[Message], *, temperature: float = 0.0, seed: int | None = None
    ) -> Completion:
        self.calls.append(messages)
        if not self._replies:
            raise RuntimeError("FakeLLM ran out of scripted replies")
        return Completion(
            text=self._replies.pop(0),
            model=self.model,
            input_tokens=self.INPUT_TOKENS,
            output_tokens=self.OUTPUT_TOKENS,
        )
