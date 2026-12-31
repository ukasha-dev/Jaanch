"""Pydantic models for scenario YAML files (FR-1).

A scenario describes one simulated caller: who they are, how they speak,
the facts they know, and what the agent must do for the test to pass.
"""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = 1


class Register(StrEnum):
    """How the simulated caller writes or speaks."""

    URDU_SCRIPT = "urdu_script"  # اردو رسم الخط
    ROMAN_URDU = "roman_urdu"  # "mera bill zyada aa gaya hai"
    MIXED = "mixed"  # Urdu-English code-switching


class Patience(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Domain(StrEnum):
    BANKING = "banking"
    TELECOM = "telecom"
    ECOMMERCE = "ecommerce"
    HEALTHCARE = "healthcare"
    AGRICULTURE = "agriculture"
    GOVERNMENT = "government"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)


class Persona(_Strict):
    # Written as `register` in YAML; renamed in Python because BaseModel.register exists.
    speech_register: Register = Field(alias="register")
    city: str | None = None
    age: int | None = Field(default=None, ge=10, le=100)
    patience: Patience = Patience.MEDIUM


class Success(_Strict):
    """What must be true at the end of the conversation."""

    tool_called: str | None = None
    args: dict[str, Any] = Field(default_factory=dict)
    must_say_in_register: bool = True


class Scenario(_Strict):
    schema_version: int = SCHEMA_VERSION
    slug: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    domain: Domain
    persona: Persona
    goal: str = Field(min_length=1, description="What the caller wants, in their own terms")
    opening: str = Field(min_length=1)
    facts: dict[str, str | int | float] = Field(default_factory=dict)
    success: Success
    max_turns: int = Field(default=12, ge=1, le=50)
