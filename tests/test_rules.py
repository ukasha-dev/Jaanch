from typing import Any

import pytest

from jaanch.results import Conversation, EndedBy, Speaker, ToolCall, Turn
from jaanch.scenarios import Scenario
from jaanch.scoring.rules import (
    check_max_turns,
    check_no_hindi_script,
    check_task_success,
    run_rule_checks,
)


def scenario(**success: Any) -> Scenario:
    return Scenario.model_validate(
        {
            "slug": "s",
            "domain": "telecom",
            "persona": {"register": "mixed"},
            "goal": "g",
            "opening": "hi",
            "success": success,
        }
    )


def conversation(*calls: tuple[str, dict[str, Any]]) -> Conversation:
    turns = [
        Turn(speaker=Speaker.AGENT, text="ok", tool_calls=[ToolCall(name=n, args=a)])
        for n, a in calls
    ]
    return Conversation(scenario_slug="s", turns=turns)


@pytest.mark.parametrize(
    ("expected", "actual", "passed"),
    [
        (4750, 4750, True),
        (4750, "4750", True),
        (4750, 4750.0, True),
        (4750, 4570, False),
        (1, True, False),
        ("4821", "4821", True),
        ("0821", 821, False),  # a lost leading zero is a different card
        ("0300-1234567", "+92 300 1234567", True),
        ("0300-1234567", "0300-1234568", False),
        ("35202-1234567-1", "3520212345671", True),
        ("PK-1", "PK-2", False),
        (True, True, True),
    ],
)
def test_argument_matching(expected: Any, actual: Any, passed: bool) -> None:
    check = check_task_success(
        scenario(tool_called="t", args={"x": expected}), conversation(("t", {"x": actual}))
    )
    assert check.passed is passed, check.reason


def test_extra_arguments_are_allowed() -> None:
    s = scenario(tool_called="t", args={"x": 1})
    assert check_task_success(s, conversation(("t", {"x": 1, "note": "n"}))).passed


def test_missing_argument_fails_and_is_named() -> None:
    check = check_task_success(scenario(tool_called="t", args={"x": 1}), conversation(("t", {})))
    assert not check.passed
    assert "x" in check.reason


def test_uncalled_tool_lists_what_was_called() -> None:
    check = check_task_success(scenario(tool_called="t"), conversation(("other", {})))
    assert not check.passed
    assert "other" in check.reason


def test_the_final_call_decides() -> None:
    s = scenario(tool_called="t", args={"x": 1})
    assert check_task_success(s, conversation(("t", {"x": 2}), ("t", {"x": 1}))).passed
    assert not check_task_success(s, conversation(("t", {"x": 1}), ("t", {"x": 2}))).passed


def test_running_out_of_turns_fails() -> None:
    conv = conversation()
    conv.ended_by = EndedBy.MAX_TURNS
    assert not check_max_turns(scenario(), conv).passed
    conv.ended_by = EndedBy.HANG_UP
    assert check_max_turns(scenario(), conv).passed


def test_task_check_is_skipped_when_no_tool_is_expected() -> None:
    assert [c.name for c in run_rule_checks(scenario(), conversation())] == [
        "max_turns",
        "no_hindi_script",
    ]


@pytest.mark.parametrize(
    ("speaker", "text", "passed"),
    [
        (Speaker.AGENT, "aap ka bill? कृपया बताएं", False),  # seen in a real run
        (Speaker.AGENT, "براہ کرم اپنا بل نمبر بتائیں", True),
        (Speaker.AGENT, "Aap ka bill kitna hai?", True),
        (Speaker.CALLER, "कृपया", True),  # only the agent is being tested
    ],
)
def test_hindi_script_from_the_agent_fails(speaker: Speaker, text: str, passed: bool) -> None:
    conv = Conversation(scenario_slug="s", turns=[Turn(speaker=speaker, text=text)])
    check = check_no_hindi_script(scenario(), conv)
    assert check.passed is passed
    assert passed or "कृपया" in check.reason


def test_a_wrong_action_is_not_excused_by_a_later_correct_one() -> None:
    # Seen in a real run: the agent blocked card 1234, a number it made up, and then the right one.
    s = scenario(tool_called="block_card", args={"card_last_four": "4821"})
    wrong = ("block_card", {"card_last_four": "1234"})
    right = ("block_card", {"card_last_four": "4821"})
    [check] = [
        c for c in run_rule_checks(s, conversation(wrong, right)) if c.name == "no_wrong_actions"
    ]
    assert not check.passed
    assert "1234" in check.reason
    assert all(c.passed for c in run_rule_checks(s, conversation(right, right)))
