"""Project configuration, read from jaanch.yaml."""

from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field


class ConnectorType(StrEnum):
    HTTP = "http"
    WEBSOCKET = "websocket"


class Thresholds(BaseModel):
    """A run fails CI if it drops below these (FR-18)."""

    min_pass_rate: float = Field(default=0.8, ge=0, le=1)
    max_pass_rate_drop: float = Field(default=0.05, ge=0, le=1)


class AgentConfig(BaseModel):
    connector: ConnectorType = ConnectorType.HTTP
    endpoint: str = "http://localhost:8000/chat"
    timeout_s: float = 30.0


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: AgentConfig = Field(default_factory=AgentConfig)
    scenarios: Path = Path("scenarios")
    attempts: int = Field(default=1, ge=1, le=10)
    thresholds: Thresholds = Field(default_factory=Thresholds)
    baseline: Path | None = None


def load_config(path: Path) -> Config:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return Config.model_validate(raw)
