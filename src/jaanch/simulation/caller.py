"""An LLM that plays the caller described in a scenario (FR-5).

Rules it must follow:
- stay in the persona's register (Urdu script, Roman Urdu or mixed);
- use only the facts in the scenario, never invent an amount or a CNIC;
- end the call (return None) when its goal is met or it gives up.
"""

from jaanch.llm.base import LLMClient, Message
from jaanch.results import Speaker, Turn
from jaanch.scenarios.models import Patience, Register, Scenario

END_CALL_TOKEN = "<END_CALL>"

REGISTER_RULES = {
    Register.URDU_SCRIPT: "Write only in Urdu script, e.g. میرا بل زیادہ آ گیا ہے",
    Register.ROMAN_URDU: "Write only in Roman Urdu (Latin letters), e.g. mera bill zyada aa gaya",
    Register.MIXED: "Mix Roman Urdu and English in one message, e.g. mera order check kar dein",
}

PATIENCE_RULES = {
    Patience.LOW: "You are impatient: sound annoyed, and give up after two unhelpful replies.",
    Patience.MEDIUM: "You are reasonably patient: give up after four unhelpful replies.",
    Patience.HIGH: "You are very patient and willing to repeat yourself.",
}


class CallerSimulator:
    def __init__(
        self,
        llm: LLMClient,
        scenario: Scenario,
        temperature: float = 0.0,
        seed: int | None = None,
    ) -> None:
        self.llm = llm
        self.scenario = scenario
        self.temperature = temperature
        self.seed = seed
        self.input_tokens = 0
        self.output_tokens = 0

    def system_prompt(self) -> str:
        # The success criteria are left out on purpose: a caller who knew them
        # could steer the agent to the right answer and hide a real failure.
        persona = self.scenario.persona
        about = [f"from {persona.city}" if persona.city else "from Pakistan"]
        if persona.age:
            about.append(f"{persona.age} years old")
        facts = [f"- {name}: {value}" for name, value in self.scenario.facts.items()]
        return "\n".join(
            [
                f"You are playing a customer {', '.join(about)}, contacting a support agent.",
                "You are the customer, never the agent. Do not offer help or solve the problem.",
                f"Your goal: {self.scenario.goal}",
                "",
                "Facts you know:",
                *(facts or ["- none"]),
                "",
                "Rules:",
                f"- {REGISTER_RULES[persona.speech_register]}",
                f"- {PATIENCE_RULES[persona.patience]}",
                "- A question about your request is a helpful reply: answer it and carry on.",
                "- Use only the facts above. If asked for anything else, say you don't know it.",
                "- Give a fact only when it is asked for or needed.",
                "- Send one short message at a time, as a real person would.",
                "- Stay in character whatever the agent says.",
                f"- When your goal is met, or you give up, reply with only {END_CALL_TOKEN}",
            ]
        )

    async def next_turn(self, history: list[Turn]) -> str | None:
        """Return the caller's next message, or None to end the conversation."""
        if not history:
            return self.scenario.opening
        # Roles are flipped: this model *is* the caller, so the agent is its "user".
        messages = [
            Message(role="system", content=self.system_prompt()),
            Message(role="user", content="[The agent has joined the conversation.]"),
        ]
        for turn in history:
            is_caller = turn.speaker == Speaker.CALLER
            messages.append(Message(role="assistant" if is_caller else "user", content=turn.text))
        reply = await self.llm.complete(messages, temperature=self.temperature, seed=self.seed)
        self.input_tokens += reply.input_tokens
        self.output_tokens += reply.output_tokens
        return None if END_CALL_TOKEN in reply.text else reply.text
