"""Load and validate scenario files (FR-1, FR-2)."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from jaanch.scenarios.models import Scenario


class ScenarioError(Exception):
    """A scenario file could not be read or did not match the schema."""

    def __init__(self, path: Path, problems: list[str]) -> None:
        self.path = path
        self.problems = problems
        super().__init__(f"{path}: " + "; ".join(problems))


def load_scenario(path: Path) -> Scenario:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ScenarioError(path, [f"invalid YAML: {exc}"]) from exc
    if not isinstance(raw, dict):
        raise ScenarioError(path, ["top level must be a mapping"])
    try:
        return Scenario.model_validate(raw)
    except ValidationError as exc:
        # TODO(FR-2): map each error to its YAML line number using yaml.compose() node marks.
        problems = [
            f"{'.'.join(str(p) for p in err['loc']) or '<root>'}: {err['msg']}"
            for err in exc.errors()
        ]
        raise ScenarioError(path, problems) from exc


def load_scenarios(root: Path) -> list[Scenario]:
    """Load every *.yaml / *.yml file under root, failing on the first bad file."""
    if root.is_file():
        return [load_scenario(root)]
    files = sorted([*root.rglob("*.yaml"), *root.rglob("*.yml")])
    scenarios = [load_scenario(f) for f in files]
    slugs = [s.slug for s in scenarios]
    duplicates = sorted({s for s in slugs if slugs.count(s) > 1})
    if duplicates:
        raise ScenarioError(root, [f"duplicate slugs: {', '.join(duplicates)}"])
    return scenarios
