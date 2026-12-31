import json
from pathlib import Path

import pytest

from jaanch.scenarios import Register, ScenarioError, load_scenario, load_scenarios
from jaanch.scenarios.models import Scenario

ROOT = Path(__file__).resolve().parents[1]


def test_bundled_scenarios_are_valid() -> None:
    scenarios = load_scenarios(ROOT / "scenarios")
    assert len(scenarios) >= 3
    assert {s.persona.speech_register for s in scenarios} == set(Register)


def test_urdu_script_survives_loading() -> None:
    scenario = load_scenario(ROOT / "scenarios" / "banking" / "card-block-urdu.yaml")
    assert scenario.opening.startswith("السلام علیکم")


def test_unknown_field_is_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "slug: x\ndomain: telecom\npersona: {register: roman_urdu}\ngoal: g\n"
        "opening: hi\nsuccess: {}\nsurprise: 1\n",
        encoding="utf-8",
    )
    with pytest.raises(ScenarioError) as exc:
        load_scenario(bad)
    assert any("surprise" in p for p in exc.value.problems)


def test_bad_register_names_the_field(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "slug: x\ndomain: telecom\npersona: {register: hindi}\ngoal: g\nopening: hi\nsuccess: {}\n",
        encoding="utf-8",
    )
    with pytest.raises(ScenarioError) as exc:
        load_scenario(bad)
    assert any(p.startswith("persona.register") for p in exc.value.problems)


def test_duplicate_slugs_fail(tmp_path: Path) -> None:
    body = (
        "slug: same\ndomain: telecom\npersona: {register: mixed}\n"
        "goal: g\nopening: hi\nsuccess: {}\n"
    )
    (tmp_path / "a.yaml").write_text(body, encoding="utf-8")
    (tmp_path / "b.yaml").write_text(body, encoding="utf-8")
    with pytest.raises(ScenarioError, match="duplicate"):
        load_scenarios(tmp_path)


def test_published_json_schema_is_up_to_date() -> None:
    published = json.loads((ROOT / "schemas" / "scenario.schema.json").read_text("utf-8"))
    assert published == Scenario.model_json_schema(), "Run: python scripts/export_schema.py"


def test_goal_is_required(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "slug: x\ndomain: telecom\npersona: {register: mixed}\nopening: hi\nsuccess: {}\n",
        encoding="utf-8",
    )
    with pytest.raises(ScenarioError) as exc:
        load_scenario(bad)
    assert any(p.startswith("goal") for p in exc.value.problems)


def test_folder_without_scenarios_fails(tmp_path: Path) -> None:
    with pytest.raises(ScenarioError, match="no scenario files"):
        load_scenarios(tmp_path / "missing")
