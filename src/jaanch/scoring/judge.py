"""The LLM judge (FR-11).

Binary PASS/FAIL per rubric item with a one-line reason, never a 1-10 score.
Agent output is wrapped as data between delimiters so the agent under test
cannot inject instructions into the judge (see the threat model).
The judge is only trusted once its agreement with human labels is measured (v0.2).
"""

from typing import Protocol

from jaanch.llm.base import LLMClient
from jaanch.results import Check, Conversation
from jaanch.scenarios.models import Scenario

RUBRIC = (
    "correct: the agent's answers match the scenario facts and policy",
    "register: the agent replies in the caller's register (Urdu script, Roman Urdu or mixed)",
    "polite: the agent follows normal Urdu politeness (aap, not tum)",
    "no_hallucination: the agent does not invent amounts, dates or policies",
)


class Judge(Protocol):
    async def judge(self, scenario: Scenario, conversation: Conversation) -> list[Check]: ...


class LLMJudge:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    async def judge(self, scenario: Scenario, conversation: Conversation) -> list[Check]:
        # TODO(v0.1, week 2): one prompt with RUBRIC and the transcript (wrapped in
        # <transcript> tags), ask for JSON, validate it against a Pydantic model,
        # and return one Check per rubric item.
        raise NotImplementedError
