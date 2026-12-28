"""An LLM that plays the caller described in a scenario.

Rules it must follow (and that tests should check):
- stay in the persona's register (Urdu script, Roman Urdu or mixed);
- use only the facts in the scenario, never invent an amount or a CNIC;
- end the call (return None) when its goal is met or it gives up.
"""

from jaanch.llm.base import LLMClient
from jaanch.results import Turn
from jaanch.scenarios.models import Scenario

END_CALL_TOKEN = "<END_CALL>"


class CallerSimulator:
    def __init__(self, llm: LLMClient, scenario: Scenario) -> None:
        self.llm = llm
        self.scenario = scenario

    def system_prompt(self) -> str:
        # TODO(v0.1, week 2): build the persona prompt from scenario.persona and
        # scenario.facts. Tell the model to reply with END_CALL_TOKEN to hang up.
        raise NotImplementedError

    async def next_turn(self, history: list[Turn]) -> str | None:
        """Return the caller's next message, or None to end the conversation."""
        if not history:
            return self.scenario.opening
        # TODO(v0.1, week 2): turn history into Messages, call self.llm.complete,
        # return None if the reply contains END_CALL_TOKEN.
        raise NotImplementedError
