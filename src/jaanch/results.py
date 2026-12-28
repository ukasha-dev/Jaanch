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


class Conversation(BaseModel):
    scenario_slug: str
    attempt: int = 1
    turns: list[Turn] = Field(default_factory=list)
    checks: list[Check] = Field(default_factory=list)
    verdict: Verdict | None = None
    error: str | None = None
    cost_usd: float = 0.0


class RunResult(BaseModel):
    started_at: datetime
    finished_at: datetime | None = None
    model_versions: dict[str, str] = Field(default_factory=dict)
    conversations: list[Conversation] = Field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        scored = [c for c in self.conversations if c.verdict is not None]
        if not scored:
            return 0.0
        return sum(c.verdict == Verdict.PASS for c in scored) / len(scored)
