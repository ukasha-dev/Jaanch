"""Run scenarios against an agent and return the scored conversations.

caller.next_turn -> connector.send -> ... (until hang-up or max_turns)
-> rule checks -> LLM judge -> verdict
"""

import asyncio
from collections.abc import Callable
from uuid import uuid4

from jaanch.connectors.base import AgentConnector, ConnectorError
from jaanch.llm.base import LLMError
from jaanch.results import Conversation, EndedBy, Speaker, Turn, Verdict
from jaanch.scenarios.models import Scenario
from jaanch.scoring.judge import Judge
from jaanch.scoring.rules import run_rule_checks
from jaanch.simulation.caller import CallerSimulator


async def run_conversation(
    scenario: Scenario,
    connector: AgentConnector,
    caller: CallerSimulator,
    judge: Judge | None = None,
    attempt: int = 1,
) -> Conversation:
    conversation = Conversation(
        scenario_slug=scenario.slug,
        attempt=attempt,
        seed=caller.seed,
        caller_prompt=caller.system_prompt(),
    )
    try:
        await _talk(scenario, connector, caller, conversation)
        conversation.checks = run_rule_checks(scenario, conversation)
        # The judge costs money, so it only sees conversations the exact rules passed.
        if judge is not None and all(c.passed for c in conversation.checks):
            judgement = await judge.judge(scenario, conversation)
            conversation.checks += judgement.checks
            conversation.judge_input_tokens = judgement.input_tokens
            conversation.judge_output_tokens = judgement.output_tokens
        passed = all(c.passed for c in conversation.checks)
        conversation.verdict = Verdict.PASS if passed else Verdict.FAIL
    except (ConnectorError, LLMError) as exc:
        # The test could not be completed, which says nothing about the agent's quality.
        conversation.verdict = Verdict.ERROR
        conversation.error = str(exc)
    conversation.input_tokens = caller.input_tokens
    conversation.output_tokens = caller.output_tokens
    return conversation


async def _talk(
    scenario: Scenario,
    connector: AgentConnector,
    caller: CallerSimulator,
    conversation: Conversation,
) -> None:
    async with connector:
        await connector.start(f"{scenario.slug}-{uuid4().hex}")
        caller_turns = 0
        while (text := await caller.next_turn(conversation.turns)) is not None:
            if caller_turns == scenario.max_turns:
                conversation.ended_by = EndedBy.MAX_TURNS
                return
            caller_turns += 1
            conversation.turns.append(Turn(speaker=Speaker.CALLER, text=text))
            reply = await connector.send(text)
            conversation.turns.append(
                Turn(
                    speaker=Speaker.AGENT,
                    text=reply.text,
                    tool_calls=reply.tool_calls,
                    latency_ms=reply.latency_ms,
                )
            )
        conversation.ended_by = EndedBy.HANG_UP


async def run_suite(
    scenarios: list[Scenario],
    *,
    make_connector: Callable[[], AgentConnector],
    make_caller: Callable[[Scenario, int], CallerSimulator],
    judge: Judge | None = None,
    attempts: int = 1,
    concurrency: int = 4,
) -> list[Conversation]:
    """Run every scenario `attempts` times, at most `concurrency` at once, in a stable order."""
    slots = asyncio.Semaphore(concurrency)

    async def one(scenario: Scenario, attempt: int) -> Conversation:
        async with slots:
            caller = make_caller(scenario, attempt)
            return await run_conversation(scenario, make_connector(), caller, judge, attempt)

    return await asyncio.gather(
        *(one(s, attempt) for s in scenarios for attempt in range(1, attempts + 1))
    )
