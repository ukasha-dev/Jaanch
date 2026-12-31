"""Project configuration, read from jaanch.yaml."""

from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from jaanch.validation import describe


class ConfigError(Exception):
    """jaanch.yaml could not be read or has invalid settings."""

    def __init__(self, path: Path, problems: list[str]) -> None:
        self.path = path
        self.problems = problems
        super().__init__(f"{path}: " + "; ".join(problems))


class _Strict(BaseModel):
    # A misspelt setting must fail loudly: ignoring it would quietly loosen the CI gate.
    model_config = ConfigDict(extra="forbid")


class ConnectorType(StrEnum):
    HTTP = "http"
    WEBSOCKET = "websocket"


class Provider(StrEnum):
    GROQ = "groq"
    GEMINI = "gemini"
    OLLAMA = "ollama"


class Thresholds(_Strict):
    """A run fails CI if it drops below these (FR-18)."""

    min_pass_rate: float = Field(default=0.8, ge=0, le=1)
    max_pass_rate_drop: float = Field(default=0.05, ge=0, le=1)


class AgentConfig(_Strict):
    connector: ConnectorType = ConnectorType.HTTP
    endpoint: str = "http://localhost:8000/chat"
    timeout_s: float = Field(default=30.0, gt=0)


class LLMConfig(_Strict):
    """One model. API keys come from environment variables, never from this file."""

    provider: Provider
    model: str = Field(min_length=1)
    base_url: str | None = None  # overrides the provider's default address
    temperature: float = Field(default=0.0, ge=0, le=2)
    seed: int | None = None  # sent only when set: not every provider accepts it
    timeout_s: float = Field(default=60.0, gt=0)
    # Some providers reserve this much of your per-minute quota for every request.
    max_output_tokens: int | None = Field(default=None, ge=1)
    requests_per_minute: int | None = Field(default=None, ge=1)  # set to your plan's limit


class LLMRoles(_Strict):
    caller: LLMConfig
    judge: LLMConfig | None = None  # without one, only the rule checks run


class Config(_Strict):
    agent: AgentConfig = Field(default_factory=AgentConfig)
    llm: LLMRoles | None = None
    scenarios: Path = Path("scenarios")
    attempts: int = Field(default=1, ge=1, le=10)
    concurrency: int = Field(default=4, ge=1, le=100)
    thresholds: Thresholds = Field(default_factory=Thresholds)
    baseline: Path | None = None


def load_config(path: Path) -> Config:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(path, ["file not found (create one with `jaanch init`)"]) from exc
    except yaml.YAMLError as exc:
        raise ConfigError(path, [f"invalid YAML: {exc}"]) from exc
    try:
        return Config.model_validate({} if raw is None else raw)
    except ValidationError as exc:
        raise ConfigError(path, describe(exc)) from exc
