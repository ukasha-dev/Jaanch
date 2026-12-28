"""Exact, cheap checks that run before the LLM judge (FR-10, FR-12)."""

from jaanch.results import Check, Conversation
from jaanch.scenarios.models import Scenario


def check_task_success(scenario: Scenario, conversation: Conversation) -> Check:
    """Did the agent call the expected tool with the expected arguments?"""
    # TODO(v0.1, week 2): find the agent's tool calls in conversation.turns and
    # compare name and args with scenario.success.tool_called / .args.
    raise NotImplementedError


def check_max_turns(scenario: Scenario, conversation: Conversation) -> Check:
    turns = len(conversation.turns)
    return Check(
        name="max_turns",
        passed=turns <= scenario.max_turns * 2,
        reason=f"{turns} turns (limit {scenario.max_turns} caller turns)",
    )


def run_rule_checks(scenario: Scenario, conversation: Conversation) -> list[Check]:
    return [
        check_max_turns(scenario, conversation),
        check_task_success(scenario, conversation),
    ]
