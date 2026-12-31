"""`jaanch run` end to end: real CLI and real HTTP, against a local agent and a local LLM API."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, ClassVar

import pytest
from typer.testing import CliRunner

from jaanch.cli import app
from jaanch.scoring.judge import RUBRIC

SCENARIO = """\
slug: bill
domain: telecom
persona: {register: roman_urdu}
goal: get the bill corrected
opening: mera bill zyada hai
facts: {amount_pkr: 4750}
success: {tool_called: create_dispute, args: {amount_pkr: 4750}}
"""


class Handler(BaseHTTPRequestHandler):
    amount: ClassVar[int] = 4750
    agent_status: ClassVar[int] = 200
    polite: ClassVar[bool] = True

    def do_POST(self) -> None:
        request = json.loads(self.rfile.read(int(self.headers["content-length"])))
        status, body = 200, {}  # type: tuple[int, dict[str, Any]]
        if self.path == "/chat":
            status = self.agent_status
            call = {"name": "create_dispute", "args": {"amount_pkr": self.amount}}
            body = {"reply": "ho gaya", "tool_calls": [call]}
        elif request["model"] == "judge":
            items = [{"name": n, "reason": "tum kaha", "passed": self.polite} for n in RUBRIC]
            body = {"choices": [{"message": {"content": json.dumps({"items": items})}}]}
        else:
            body = {"choices": [{"message": {"content": "shukriya <END_CALL>"}}]}
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, format: str, *args: Any) -> None: ...


@pytest.fixture
def project(tmp_path: Path) -> Iterator[Path]:
    handler = type("H", (Handler,), {})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    (tmp_path / "scenarios").mkdir()
    (tmp_path / "scenarios" / "bill.yaml").write_text(SCENARIO, encoding="utf-8")
    (tmp_path / "jaanch.yaml").write_text(
        f"agent: {{endpoint: '{url}/chat'}}\n"
        f"llm: {{caller: {{provider: ollama, model: m, base_url: '{url}/v1'}}}}\n",
        encoding="utf-8",
    )
    project_handler[tmp_path] = handler
    yield tmp_path
    server.shutdown()
    server.server_close()


project_handler: dict[Path, Any] = {}


def run(project: Path) -> Any:
    return CliRunner().invoke(app, ["run", "--config", str(project / "jaanch.yaml")])


def test_good_agent_exits_0_and_writes_the_report(project: Path) -> None:
    result = run(project)
    assert result.exit_code == 0, result.output
    assert "PASS" in result.output
    report = json.loads((project / "jaanch-results" / "results.json").read_text("utf-8"))
    assert report["conversations"][0]["verdict"] == "pass"
    assert report["model_versions"] == {"caller": "ollama/m"}


def test_wrong_amount_exits_1_and_says_why(project: Path) -> None:
    project_handler[project].amount = 4570
    result = run(project)
    assert result.exit_code == 1
    assert "4570" in result.output


def test_broken_agent_exits_2(project: Path) -> None:
    project_handler[project].agent_status = 503
    result = run(project)
    assert result.exit_code == 2
    assert "503" in result.output


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ("baseline: old.json\n", "baseline"),
        ("scenarios: nowhere\n", "no scenario files"),
    ],
)
def test_unusable_setup_exits_2(project: Path, extra: str, message: str) -> None:
    config = project / "jaanch.yaml"
    config.write_text(config.read_text("utf-8") + extra, encoding="utf-8")
    result = run(project)
    assert result.exit_code == 2
    assert message in result.output


def test_websocket_and_missing_llm_are_refused(tmp_path: Path) -> None:
    (tmp_path / "scenarios").mkdir()
    (tmp_path / "scenarios" / "bill.yaml").write_text(SCENARIO, encoding="utf-8")
    config = tmp_path / "jaanch.yaml"
    config.write_text("attempts: 1\n", encoding="utf-8")
    assert "llm.caller" in run(tmp_path).output
    config.write_text(
        "agent: {connector: websocket}\nllm: {caller: {provider: ollama, model: m}}\n",
        encoding="utf-8",
    )
    result = run(tmp_path)
    assert result.exit_code == 2
    assert "websocket" in result.output


def test_judge_decides_when_configured(project: Path) -> None:
    assert "judge is off" in run(project).output
    config = project / "jaanch.yaml"
    text = config.read_text("utf-8")
    url = text.split("base_url: '")[1].split("'")[0]
    judge = f", judge: {{provider: ollama, model: judge, base_url: '{url}'}}}}\n"
    config.write_text(text.rstrip().removesuffix("}") + judge, encoding="utf-8")
    result = run(project)
    assert result.exit_code == 0, result.output
    assert "judge is off" not in result.output
    report = json.loads((project / "jaanch-results" / "results.json").read_text("utf-8"))
    assert report["model_versions"]["judge"] == "ollama/judge"
    assert "transcript" in report["prompts"]["judge"]
    project_handler[project].polite = False
    result = run(project)
    assert result.exit_code == 1
    assert "tum kaha" in result.output
