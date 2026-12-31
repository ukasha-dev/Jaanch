from pathlib import Path

import pytest

from jaanch.config import ConfigError, load_config


def write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "jaanch.yaml"
    path.write_text(body, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ("agent: {endpont: x}", "agent.endpont"),
        ("thresholds: {min_pas_rate: 1}", "thresholds.min_pas_rate"),
        ("llm: {caller: {provider: groq, model: m, sed: 1}}", "llm.caller.sed"),
    ],
)
def test_typos_are_rejected(tmp_path: Path, body: str, field: str) -> None:
    with pytest.raises(ConfigError) as exc:
        load_config(write(tmp_path, body))
    assert any(p.startswith(field) for p in exc.value.problems)


@pytest.mark.parametrize("body", ["a: [", "- just\n- a list"])
def test_malformed_config_is_a_config_error(tmp_path: Path, body: str) -> None:
    with pytest.raises(ConfigError):
        load_config(write(tmp_path, body))


def test_missing_config_is_a_config_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "jaanch.yaml")
