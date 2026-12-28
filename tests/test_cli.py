from pathlib import Path

from typer.testing import CliRunner

from jaanch.cli import app

runner = CliRunner()
ROOT = Path(__file__).resolve().parents[1]


def test_validate_bundled_scenarios() -> None:
    result = runner.invoke(app, ["validate", str(ROOT / "scenarios")])
    assert result.exit_code == 0, result.output
    assert "valid" in result.output


def test_init_then_validate(tmp_path: Path) -> None:
    assert runner.invoke(app, ["init", str(tmp_path)]).exit_code == 0
    assert (tmp_path / "jaanch.yaml").exists()
    result = runner.invoke(app, ["validate", str(tmp_path / "scenarios")])
    assert result.exit_code == 0, result.output


def test_validate_reports_errors(tmp_path: Path) -> None:
    (tmp_path / "bad.yaml").write_text("slug: Bad Slug\n", encoding="utf-8")
    result = runner.invoke(app, ["validate", str(tmp_path)])
    assert result.exit_code == 1
