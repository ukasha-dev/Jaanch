"""Compare a run with a saved baseline and decide whether CI should fail (FR-18)."""

from pydantic import BaseModel

from jaanch.config import Thresholds
from jaanch.results import RunResult


class Comparison(BaseModel):
    pass_rate: float
    baseline_pass_rate: float | None
    regressed_scenarios: list[str]
    failed: bool
    reason: str


def compare(result: RunResult, baseline: RunResult | None, thresholds: Thresholds) -> Comparison:
    # TODO(v0.1, week 3): fail if pass rate < min_pass_rate, or dropped by more than
    # max_pass_rate_drop, and list scenarios that passed in the baseline but fail now.
    raise NotImplementedError
