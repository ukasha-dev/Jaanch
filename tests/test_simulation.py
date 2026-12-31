import asyncio
from typing import Any

import pytest

from jaanch.connectors import AgentReply, ConnectorError
from jaanch.llm import FakeLLM
from jaanch.results import (
    Check,
    Conversation,
    EndedBy,
    RunResult,
    Speaker,
    ToolCall,
    Turn,
    Verdict,
)
from jaanch.scenarios import Scenario
from jaanch.scoring.judge import Judgement
from jaanch.simulation.caller import END_CALL_TOKEN, CallerSimulator
from jaanch.simulation.runner import run_conversation, run_suite


def scenario(**changes: Any) -> Scenario:
    base: dict[str, Any] = {
        "slug": "s",
        "domain": "telecom",
        "persona": {"register": "roman_urdu", "city": "Lahore", "patience": "low"},
        "goal": "get the bill corrected",
        "opening": "mera bill zyada hai",
        "facts": {"amount_pkr": 4750},
        "success": {"tool_called": "create_dispute", "args": {"amount_pkr": 4750}},
        "max_turns": 3,
    }
    return Scenario.model_validate(base | changes)


class Agent:
    """An in-memory agent that replies from a list, then repeats the last reply."""

    def __init__(self, *replies: AgentReply | Exception) -> None:
        self.replies = list(replies)
        self.heard: list[str] = []
        self.closed = False

    async def start(self, conversation_id: str) -> None: ...

    async def send(self, text: str) -> AgentReply:
        self.heard.append(text)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        return reply

    async def close(self) -> None:
        self.closed = True

    async def __aenter__(self) -> "Agent":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()


def dispute(amount: int) -> AgentReply:
    call = ToolCall(name="create_dispute", args={"amount_pkr": amount})
    return AgentReply(text="ho gaya", tool_calls=[call], latency_ms=5)


class RecordingJudge:
    def __init__(self, passed: bool) -> None:
        self.passed = passed
        self.calls = 0

    async def judge(self, scenario: Scenario, conversation: Conversation) -> Judgement:
        self.calls += 1
        return Judgement(
            checks=[Check(name="polite", passed=self.passed)], input_tokens=7, output_tokens=2
        )


def test_prompt_carries_everything_the_caller_may_know() -> None:
    prompt = CallerSimulator(FakeLLM([]), scenario()).system_prompt()
    for part in ("get the bill corrected", "4750", "Lahore", "Roman Urdu", END_CALL_TOKEN):
        assert part in prompt


def test_prompt_does_not_leak_the_success_criteria() -> None:
    assert "create_dispute" not in CallerSimulator(FakeLLM([]), scenario()).system_prompt()


async def test_caller_sees_agent_as_user_and_itself_as_assistant() -> None:
    llm = FakeLLM(["4750 rupay"])
    history = [
        Turn(speaker=Speaker.CALLER, text="mera bill"),
        Turn(speaker=Speaker.AGENT, text="kitna?"),
    ]
    assert await CallerSimulator(llm, scenario()).next_turn(history) == "4750 rupay"
    sent = [(m.role, m.content) for m in llm.calls[0]]
    assert [r for r, _ in sent] == ["system", "user", "assistant", "user"]
    assert sent[2:] == [("assistant", "mera bill"), ("user", "kitna?")]


async def test_correct_tool_call_passes() -> None:
    agent = Agent(AgentReply(text="kitna?"), dispute(4750))
    caller = CallerSimulator(FakeLLM(["4750", f"shukriya {END_CALL_TOKEN}"]), scenario())
    conv = await run_conversation(scenario(), agent, caller)
    assert conv.verdict == Verdict.PASS, conv.checks
    assert conv.ended_by == EndedBy.HANG_UP
    assert agent.heard == ["mera bill zyada hai", "4750"]
    assert [t.speaker for t in conv.turns] == [Speaker.CALLER, Speaker.AGENT] * 2
    assert conv.turns[-1].latency_ms == 5
    assert agent.closed


async def test_wrong_amount_fails_without_paying_for_the_judge() -> None:
    judge = RecordingJudge(passed=True)
    caller = CallerSimulator(FakeLLM([END_CALL_TOKEN]), scenario())
    conv = await run_conversation(scenario(), Agent(dispute(4570)), caller, judge)
    assert conv.verdict == Verdict.FAIL
    assert judge.calls == 0


async def test_judge_can_fail_a_conversation_the_rules_passed() -> None:
    judge = RecordingJudge(passed=False)
    caller = CallerSimulator(FakeLLM([END_CALL_TOKEN]), scenario())
    conv = await run_conversation(scenario(), Agent(dispute(4750)), caller, judge)
    assert conv.verdict == Verdict.FAIL
    assert judge.calls == 1
    assert (conv.judge_input_tokens, conv.judge_output_tokens) == (7, 2)


async def test_solving_it_on_the_last_allowed_turn_still_passes() -> None:
    caller = CallerSimulator(FakeLLM([END_CALL_TOKEN]), scenario(max_turns=1))
    conv = await run_conversation(scenario(max_turns=1), Agent(dispute(4750)), caller)
    assert conv.verdict == Verdict.PASS


async def test_endless_conversation_stops_at_max_turns() -> None:
    agent = Agent(AgentReply(text="hold karein"))
    caller = CallerSimulator(FakeLLM(["hello?"] * 10), scenario())
    conv = await run_conversation(scenario(), agent, caller)
    assert len(agent.heard) == 3
    assert conv.ended_by == EndedBy.MAX_TURNS
    assert conv.verdict == Verdict.FAIL


async def test_agent_outage_is_an_error_not_a_failure() -> None:
    caller = CallerSimulator(FakeLLM([]), scenario())
    conv = await run_conversation(scenario(), Agent(ConnectorError("agent down")), caller)
    assert conv.verdict == Verdict.ERROR
    assert conv.error == "agent down"
    assert len(conv.turns) == 1


async def test_token_usage_and_prompt_are_recorded() -> None:
    caller = CallerSimulator(FakeLLM(["a", END_CALL_TOKEN]), scenario())
    conv = await run_conversation(scenario(), Agent(dispute(4750)), caller)
    assert conv.input_tokens == 2 * FakeLLM.INPUT_TOKENS
    assert conv.output_tokens == 2 * FakeLLM.OUTPUT_TOKENS
    assert conv.caller_prompt == caller.system_prompt()


async def test_suite_keeps_order_and_respects_the_concurrency_limit() -> None:
    running = peak = 0

    class Slow(Agent):
        async def send(self, text: str) -> AgentReply:
            nonlocal running, peak
            running += 1
            peak = max(peak, running)
            await asyncio.sleep(0.01)
            running -= 1
            return await super().send(text)

    scenarios = [scenario(slug="a"), scenario(slug="b")]
    seeds: list[int | None] = []

    def make_caller(s: Scenario, attempt: int) -> CallerSimulator:
        caller = CallerSimulator(FakeLLM([END_CALL_TOKEN]), s, seed=10 + attempt)
        seeds.append(caller.seed)
        return caller

    result = await run_suite(
        scenarios,
        make_connector=lambda: Slow(dispute(4750)),
        make_caller=make_caller,
        attempts=3,
        concurrency=2,
    )
    assert [(c.scenario_slug, c.attempt) for c in result] == [
        (s, n) for s in ("a", "b") for n in (1, 2, 3)
    ]
    assert peak == 2
    assert sorted(set(seeds)) == [11, 12, 13]


@pytest.mark.parametrize(
    ("verdicts", "rate"),
    [
        ([Verdict.PASS, Verdict.FAIL], 0.5),
        ([Verdict.PASS, Verdict.ERROR], 1.0),  # an outage is not a quality regression
        ([Verdict.ERROR], 0.0),
    ],
)
def test_pass_rate_ignores_errors(verdicts: list[Verdict], rate: float) -> None:
    from datetime import UTC, datetime

    result = RunResult(
        started_at=datetime.now(UTC),
        conversations=[Conversation(scenario_slug="s", verdict=v) for v in verdicts],
    )
    assert result.pass_rate == rate
