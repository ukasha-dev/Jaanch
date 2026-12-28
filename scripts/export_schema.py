"""Write schemas/scenario.schema.json from the Pydantic model (editors use it for autocomplete)."""

import json
from pathlib import Path

from jaanch.scenarios.models import Scenario

out = Path(__file__).resolve().parents[1] / "schemas" / "scenario.schema.json"
out.write_text(
    json.dumps(Scenario.model_json_schema(), indent=2, ensure_ascii=False) + "\n", "utf-8"
)
print(f"wrote {out}")
