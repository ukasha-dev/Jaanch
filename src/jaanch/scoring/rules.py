"""Exact, cheap checks that run before the LLM judge (FR-10, FR-12)."""

import re
from typing import Any

from jaanch.results import Check, Conversation, EndedBy
from jaanch.scenarios.models import Scenario
from jaanch.scoring.urdu.pakistani import is_valid_cnic, normalize_pk_phone


def _same_value(expected: Any, actual: Any) -> bool:
    """Compare a tool argument, allowing formatting differences but not different values."""
    if isinstance(expected, bool) or isinstance(actual, bool):
        return expected is actual
    if isinstance(expected, int | float):
        try:
            return float(actual) == expected
        except (TypeError, ValueError):
            return False
    if isinstance(expected, str) and isinstance(actual, str | int):
        want, got = expected.strip(), str(actual).strip()
        phone = normalize_pk_phone(want)
        if phone is not None:
            return normalize_pk_phone(got) == phone
        if is_valid_cnic(want) and is_valid_cnic(got):
            return re.sub(r"\D", "", want) == re.sub(r"\D", "", got)
        return want == got
    return bool(expected == actual)


def check_task_success(scenario: Scenario, conversation: Conversation) -> Check:
    """Did the agent's final call to the expected tool have the expected arguments?"""
    name = "task_success"
    tool = scenario.success.tool_called
    calls = [call for turn in conversation.turns for call in turn.tool_calls]
    matching = [call for call in calls if call.name == tool]
    if not matching:
        called = ", ".join(call.name for call in calls) or "no tools"
        return Check(name=name, passed=False, reason=f"expected {tool}, agent called {called}")
    actual = matching[-1].args
    wrong = [
        f"{key}: expected {value!r}, got {actual[key]!r}"
        if key in actual
        else f"{key}: expected {value!r}, missing"
        for key, value in scenario.success.args.items()
        if key not in actual or not _same_value(value, actual[key])
    ]
    if wrong:
        return Check(name=name, passed=False, reason=f"{tool} called with " + "; ".join(wrong))
    return Check(name=name, passed=True, reason=f"{tool} called correctly")


def check_max_turns(scenario: Scenario, conversation: Conversation) -> Check:
    """Did the caller finish within the turn limit?"""
    passed = conversation.ended_by != EndedBy.MAX_TURNS
    limit = scenario.max_turns
    reason = "" if passed else f"caller was still talking after {limit} turns"
    return Check(name="max_turns", passed=passed, reason=reason)


def run_rule_checks(scenario: Scenario, conversation: Conversation) -> list[Check]:
    checks = [check_max_turns(scenario, conversation)]
    if scenario.success.tool_called is not None:
        checks.append(check_task_success(scenario, conversation))
    return checks
