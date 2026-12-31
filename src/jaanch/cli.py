"""Command-line entry point: `jaanch init`, `jaanch validate`, `jaanch run`."""

import asyncio
import io
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer

from jaanch import __version__
from jaanch.config import Config, ConfigError, ConnectorType, load_config
from jaanch.connectors.http import HttpConnector
from jaanch.llm import LLMError
from jaanch.llm.openai_compatible import build_llm
from jaanch.reporting.json_report import write_json_report
from jaanch.results import RunResult, Verdict
from jaanch.scenarios import Scenario, ScenarioError, load_scenarios
from jaanch.scoring.judge import SYSTEM_PROMPT, LLMJudge
from jaanch.simulation.caller import CallerSimulator
from jaanch.simulation.runner import run_suite

app = typer.Typer(
    help="Urdu-first test and CI tool for voice and chat agents.", no_args_is_help=True
)

EXAMPLE_CONFIG = """\
agent:
  connector: http
  endpoint: http://localhost:8000/chat
llm:
  caller:                 # the model that plays the customer
    provider: groq        # groq | gemini | ollama
    model: CHANGE_ME      # a model name from your provider's model list
  judge:                  # optional: grades register, politeness and made-up facts
    provider: groq        # best a different model from the one your agent uses
    model: CHANGE_ME
    # Put the key in GROQ_API_KEY or GEMINI_API_KEY, never in this file.
scenarios: scenarios
attempts: 1
concurrency: 4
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
    # Windows consoles and pipes may not support Urdu: print "?" rather than crash.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="replace")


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
    """Run the suite against the agent and write a report.

    Exits 0 if the pass rate is high enough, 1 if it is too low, and 2 if any
    conversation could not be completed or the setup is wrong.
    """
    try:
        settings = load_config(config)
        root = config.parent  # paths in jaanch.yaml are relative to the file itself
        scenarios = load_scenarios(root / settings.scenarios)
        result = asyncio.run(_run(settings, scenarios))
    except (ConfigError, ScenarioError, LLMError, _SetupError) as exc:
        typer.echo(f"Cannot run: {exc}", err=True)
        raise typer.Exit(2) from exc

    report = root / "jaanch-results" / "results.json"
    write_json_report(result, report)
    _print_summary(result, settings.thresholds.min_pass_rate)
    typer.echo(f"Report: {report}")
    if any(c.verdict == Verdict.ERROR for c in result.conversations):
        raise typer.Exit(2)
    if result.pass_rate < settings.thresholds.min_pass_rate:
        raise typer.Exit(1)


class _SetupError(Exception):
    """jaanch.yaml asks for something this version can't do."""


async def _run(settings: Config, scenarios: list[Scenario]) -> RunResult:
    if settings.llm is None:
        raise _SetupError("jaanch.yaml needs an llm.caller section (provider and model)")
    if settings.agent.connector != ConnectorType.HTTP:
        raise _SetupError("the websocket connector is not built yet, use http")
    if settings.baseline is not None:
        raise _SetupError("baseline comparison is not built yet, remove the baseline setting")
    model = settings.llm.caller
    llm = build_llm(model)
    versions = {"caller": f"{model.provider}/{model.model}"}
    prompts = {}
    judge = None
    if (grader := settings.llm.judge) is not None:
        judge = LLMJudge(build_llm(grader), temperature=grader.temperature, seed=grader.seed)
        versions["judge"] = f"{grader.provider}/{grader.model}"
        prompts["judge"] = SYSTEM_PROMPT

    def make_caller(scenario: Scenario, attempt: int) -> CallerSimulator:
        # Each attempt gets its own seed, so repeats are varied but still repeatable.
        seed = None if model.seed is None else model.seed + attempt - 1
        return CallerSimulator(llm, scenario, temperature=model.temperature, seed=seed)

    started_at = datetime.now(UTC)
    conversations = await run_suite(
        scenarios,
        make_connector=lambda: HttpConnector(settings.agent.endpoint, settings.agent.timeout_s),
        make_caller=make_caller,
        judge=judge,
        attempts=settings.attempts,
        concurrency=settings.concurrency,
    )
    return RunResult(
        started_at=started_at,
        finished_at=datetime.now(UTC),
        model_versions=versions,
        prompts=prompts,
        conversations=conversations,
    )


def _print_summary(result: RunResult, min_pass_rate: float) -> None:
    counts = Counter(c.verdict for c in result.conversations)
    for c in result.conversations:
        problems = [f"{k.name}: {k.reason}" for k in c.checks if not k.passed]
        detail = c.error or "; ".join(problems)
        label = c.verdict.upper() if c.verdict else "?"
        line = f"{label:5} {c.scenario_slug} #{c.attempt}"
        typer.echo(f"{line}  {detail}" if detail else line)
    completed = counts[Verdict.PASS] + counts[Verdict.FAIL]
    typer.echo(
        f"\n{counts[Verdict.PASS]}/{completed} passed ({result.pass_rate:.0%}, "
        f"needs {min_pass_rate:.0%}), {counts[Verdict.ERROR]} error(s)"
    )
    if "judge" not in result.model_versions:
        typer.echo("Rule checks only: the judge is off (add llm.judge to jaanch.yaml).")
