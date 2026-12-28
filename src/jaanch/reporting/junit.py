"""JUnit XML so GitHub Actions and other CI tools show each scenario as a test."""

from pathlib import Path

from jaanch.results import RunResult


def write_junit_report(result: RunResult, path: Path) -> None:
    # TODO(v0.1, week 2): one <testcase> per conversation, <failure> with the failed
    # checks' reasons. Use xml.etree.ElementTree from the standard library.
    raise NotImplementedError
