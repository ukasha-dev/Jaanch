"""Command-line entry point: `jaanch init`, `jaanch validate`, `jaanch run`."""

from pathlib import Path
from typing import Annotated

import typer

from jaanch import __version__
from jaanch.scenarios import ScenarioError, load_scenarios

app = typer.Typer(
    help="Urdu-first test and CI tool for voice and chat agents.", no_args_is_help=True
)

EXAMPLE_CONFIG = """\
agent:
  connector: http
  endpoint: http://localhost:8000/chat
scenarios: scenarios
attempts: 1
thresholds:
  min_pass_rate: 0.8
  max_pass_rate_drop: 0.05
"""

EXAMPLE_SCENARIO = """\
slug: bill-payment-roman-urdu
domain: telecom
persona:
  register: roman_urdu
  city: Rawalpindi
  patience: low
goal: Get the overcharged bill disputed; the bill shows the amount in the facts
opening: "Assalam o alaikum, mera bill zyada aa gaya hai"
facts:
  amount_pkr: 4750
  phone: "0300-1234567"
success:
  tool_called: create_dispute
  args: {amount_pkr: 4750}
  must_say_in_register: true
max_turns: 12
"""


@app.callback()
def main() -> None:
    """Jaanch (جانچ, "check")."""


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(__version__)


@app.command()
def init(
    directory: Annotated[Path, typer.Argument(help="Where to create the project")] = Path("."),
) -> None:
    """Create jaanch.yaml and one example scenario."""
    config = directory / "jaanch.yaml"
    scenario = directory / "scenarios" / "example.yaml"
    if config.exists():
        typer.echo(f"{config} already exists, leaving it alone.")
        raise typer.Exit(1)
    scenario.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(EXAMPLE_CONFIG, encoding="utf-8")
    if not scenario.exists():
        scenario.write_text(EXAMPLE_SCENARIO, encoding="utf-8")
    typer.echo(f"Created {config} and {scenario}")


@app.command()
def validate(
    path: Annotated[Path, typer.Argument(help="A scenario file or a folder of them")] = Path(
        "scenarios"
    ),
) -> None:
    """Check scenario files against the schema."""
    try:
        scenarios = load_scenarios(path)
    except ScenarioError as exc:
        typer.echo(f"Invalid: {exc.path}", err=True)
        for problem in exc.problems:
            typer.echo(f"  - {problem}", err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"OK: {len(scenarios)} scenario(s) valid")


@app.command()
def run(
    config: Annotated[Path, typer.Option(help="Path to jaanch.yaml")] = Path("jaanch.yaml"),
) -> None:
    """Run the suite against the agent and write reports."""
    # TODO(v0.1, week 3): load config and scenarios, build connector/caller/judge,
    # run conversations concurrently (asyncio.gather with a semaphore), write
    # JSON + JUnit reports, compare with the baseline, exit 1 on regression.
    typer.echo("`jaanch run` is not built yet (v0.1, week 3).", err=True)
    raise typer.Exit(2)
