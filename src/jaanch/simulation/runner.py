"""Run one scenario against one agent and return the scored conversation.

caller.next_turn -> connector.send -> ... (until hang-up or max_turns)
-> rule checks -> LLM judge -> verdict
"""

from jaanch.connectors.base import AgentConnector
from jaanch.results import Conversation
from jaanch.scenarios.models import Scenario
from jaanch.scoring.judge import Judge
from jaanch.simulation.caller import CallerSimulator


async def run_conversation(
    scenario: Scenario,
    connector: AgentConnector,
    caller: CallerSimulator,
    judge: Judge,
    attempt: int = 1,
) -> Conversation:
    # TODO(v0.1, week 2-3):
    # 1. connector.start(), then alternate caller.next_turn / connector.send,
    #    recording Turns, until the caller hangs up or max_turns is reached.
    # 2. Run the rule checks (scoring.rules) first: they are cheap and exact.
    # 3. Run the judge only if the rules pass, then set the verdict.
    # 4. On connector errors, return verdict=ERROR with the message, never raise.
    raise NotImplementedError
