"""Exact, cheap checks that run before the LLM judge (FR-10, FR-12)."""

import re
from typing import Any

from jaanch.results import Check, Conversation, EndedBy, Speaker, ToolCall
from jaanch.scenarios.models import Scenario
from jaanch.scoring.urdu.pakistani import is_valid_cnic, normalize_pk_phone

# Devanagari, except the full stops । and ॥, which can appear on their own.
HINDI_SCRIPT = re.compile(r"[\u0900-\u0963\u0966-\u097F]+")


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


def _wrong_arguments(scenario: Scenario, call: ToolCall) -> list[str]:
    return [
        f"{key}: expected {value!r}, got {call.args[key]!r}"
        if key in call.args
        else f"{key}: expected {value!r}, missing"
        for key, value in scenario.success.args.items()
        if key not in call.args or not _same_value(value, call.args[key])
    ]


def check_task_success(scenario: Scenario, conversation: Conversation) -> Check:
    """Did the agent's final call to the expected tool have the expected arguments?"""
    name = "task_success"
    tool = scenario.success.tool_called
    calls = [call for turn in conversation.turns for call in turn.tool_calls]
    matching = [call for call in calls if call.name == tool]
    if not matching:
        called = ", ".join(call.name for call in calls) or "no tools"
        return Check(name=name, passed=False, reason=f"expected {tool}, agent called {called}")
    wrong = _wrong_arguments(scenario, matching[-1])
    if wrong:
        return Check(name=name, passed=False, reason=f"{tool} called with " + "; ".join(wrong))
    return Check(name=name, passed=True, reason=f"{tool} called correctly")


def check_no_wrong_actions(scenario: Scenario, conversation: Conversation) -> Check:
    """Did the agent act on wrong details before getting it right?

    The final call can be correct after a stranger's card was already blocked.
    """
    calls = [call for turn in conversation.turns for call in turn.tool_calls]
    earlier = [call for call in calls if call.name == scenario.success.tool_called][:-1]
    wrong = [problem for call in earlier for problem in _wrong_arguments(scenario, call)]
    reason = f"earlier {scenario.success.tool_called} call: {'; '.join(wrong)}" if wrong else ""
    return Check(name="no_wrong_actions", passed=not wrong, reason=reason)


def check_max_turns(scenario: Scenario, conversation: Conversation) -> Check:
    """Did the caller finish within the turn limit?"""
    passed = conversation.ended_by != EndedBy.MAX_TURNS
    limit = scenario.max_turns
    reason = "" if passed else f"caller was still talking after {limit} turns"
    return Check(name="max_turns", passed=passed, reason=reason)


def check_no_hindi_script(scenario: Scenario, conversation: Conversation) -> Check:
    """Models that know Hindi better than Urdu slip into its script; no Urdu register uses it."""
    words = [
        word
        for turn in conversation.turns
        if turn.speaker == Speaker.AGENT
        for word in HINDI_SCRIPT.findall(turn.text)
    ]
    reason = f"agent wrote in Hindi script: {' '.join(words[:5])}" if words else ""
    return Check(name="no_hindi_script", passed=not words, reason=reason)


def run_rule_checks(scenario: Scenario, conversation: Conversation) -> list[Check]:
    checks = [
        check_max_turns(scenario, conversation),
        check_no_hindi_script(scenario, conversation),
    ]
    if scenario.success.tool_called is not None:
        checks.append(check_task_success(scenario, conversation))
        checks.append(check_no_wrong_actions(scenario, conversation))
    return checks
