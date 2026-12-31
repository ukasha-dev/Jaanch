"""Data passed between the runner, the scorers and the reports."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class Speaker(StrEnum):
    CALLER = "caller"
    AGENT = "agent"


class ToolCall(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)
    result: str | None = None  # what the tool returned, if the agent reports it


class Turn(BaseModel):
    speaker: Speaker
    text: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    latency_ms: float | None = None


class Check(BaseModel):
    """One scoring result: a rule check or one rubric item from the judge."""

    name: str
    passed: bool
    reason: str = ""


class Verdict(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    ERROR = "error"  # the run itself broke (agent down, timeout)


class EndedBy(StrEnum):
    HANG_UP = "hang_up"
    MAX_TURNS = "max_turns"


class Conversation(BaseModel):
    scenario_slug: str
    attempt: int = 1
    turns: list[Turn] = Field(default_factory=list)
    checks: list[Check] = Field(default_factory=list)
    verdict: Verdict | None = None
    error: str | None = None
    ended_by: EndedBy | None = None
    # Recorded so a run can be explained and repeated (NFR-1).
    seed: int | None = None
    caller_prompt: str | None = None
    # Simulated caller; the agent under test does not report its own usage.
    input_tokens: int = 0
    output_tokens: int = 0
    judge_input_tokens: int = 0
    judge_output_tokens: int = 0
    cost_usd: float | None = None  # None means not measured, which is not the same as free


class RunResult(BaseModel):
    started_at: datetime
    finished_at: datetime | None = None
    model_versions: dict[str, str] = Field(default_factory=dict)
    prompts: dict[str, str] = Field(default_factory=dict)  # caller prompts are per conversation
    conversations: list[Conversation] = Field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        """Share of completed conversations that passed. Errors are not the agent's quality."""
        scored = [c for c in self.conversations if c.verdict in (Verdict.PASS, Verdict.FAIL)]
        if not scored:
            return 0.0
        return sum(c.verdict == Verdict.PASS for c in scored) / len(scored)
