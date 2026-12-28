"""LLM access for the simulated caller and the judge (NFR-10: provider-agnostic)."""

from jaanch.llm.base import LLMClient, Message
from jaanch.llm.fake import FakeLLM

__all__ = ["FakeLLM", "LLMClient", "Message"]
