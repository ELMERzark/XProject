"""Deterministic verifier: did ``pytest`` come back green?

Wraps :func:`tools.testrun.run_python_tests`. Records:
  - one :class:`VerifyRun` per call (kind=PYTHON_TEST)
  - one :class:`Issue` per failing test (capped) when the run fails

We treat "no tests collected" (pytest exit code 5) as ``ok=True`` per
``run_python_tests`` semantics — supervisors that need to enforce
"there MUST be a test" should check ``passed > 0`` themselves on top.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .. import paths as _paths
from ..memory import IssueSeverity, VerifyKind
from ..tools.testrun import RunResult, run_python_tests, summarize_for_prompt
from .base import VerifyContext, VerifyOutcome, Verifier, trim_errors


# pytest summary lines for FAILED tests look like:
#   FAILED tests/test_foo.py::test_bar - AssertionError: ...
#   ERROR tests/test_baz.py - fixture 'foo' not found
_FAIL_LINE_RE = re.compile(r"^(?:FAILED|ERROR)\s+(?P<id>\S+)(?:\s+-\s+(?P<msg>.+))?$")


@dataclass
class TestVerifier(Verifier):
    """Deterministic Python test verifier.

    ``test_root`` defaults to ``Gem/PythonTests`` (where O3DE conventionally
    keeps editor_test scripts). Phase β supervisors that want to validate
    MAF's own test suite point this at ``maf/code/tests`` instead.
    """

    # pytest's default test collector treats any class whose name starts with
    # "Test" as a test class. We're not — we're a verifier that happens to
    # have "Test" in its name. ``__test__ = False`` opts out of collection.
    __test__ = False

    test_root: Optional[Path] = None
    filter_expr: Optional[str] = None
    timeout_sec: int = 600
    max_issue_count: int = 5

    KIND = VerifyKind.PYTHON_TEST

    def __post_init__(self) -> None:
        super().__init__(store=None)

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        started = time.monotonic()
        log_to = _paths.REPORTS_DIR / "tests"
        test_root = (
            self.test_root
            if self.test_root is not None
            else ctx.project_root / "Gem" / "PythonTests"
        )

        result = run_python_tests(
            python_exe=_paths.PYTHON_EXE,
            test_root=test_root,
            filter_expr=self.filter_expr,
            timeout_sec=self.timeout_sec,
            log_to=log_to,
            task_id=ctx.task_id,
        )

        failed_lines = self._extract_failures(result)
        error_summaries = [self._format_failure(line) for line in failed_lines]
        trimmed = trim_errors(error_summaries, limit=10)
        artifacts_dir = (
            str(result.full_log_path.parent.resolve()) if result.full_log_path else None
        )

        verify_run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=result.ok,
            errors=list(trimmed),
            artifacts_dir=artifacts_dir,
        )

        if not result.ok and ctx.open_issues_on_failure:
            self._open_issues(ctx.task_id, failed_lines)

        return VerifyOutcome(
            ok=result.ok,
            kind=self.KIND,
            verify_run_id=verify_run.id,
            errors=trimmed,
            artifacts_dir=artifacts_dir,
            summary=summarize_for_prompt(result),
            elapsed_sec=time.monotonic() - started,
        )

    def _extract_failures(self, result: RunResult) -> list[tuple[str, str]]:
        """Pull (test_id, message) pairs out of the pytest output tail."""
        out: list[tuple[str, str]] = []
        for line in result.short_summary.splitlines():
            m = _FAIL_LINE_RE.match(line.strip())
            if not m:
                continue
            out.append((m.group("id"), m.group("msg") or ""))
        return out

    def _format_failure(self, pair: tuple[str, str]) -> str:
        test_id, msg = pair
        if msg:
            return f"{test_id} — {msg}"
        return test_id

    def _open_issues(self, task_id: str, failures: list[tuple[str, str]]) -> None:
        """Open one issue per distinct failed test id (up to ``max_issue_count``)."""
        seen: set[str] = set()
        opened = 0
        for test_id, msg in failures:
            if opened >= self.max_issue_count:
                break
            if test_id in seen:
                continue
            seen.add(test_id)
            summary = f"{test_id}: {msg}" if msg else test_id
            self.store.open_issue(
                source="TestVerifier",
                severity=IssueSeverity.ERROR,
                summary=summary,
                task_id=task_id,
            )
            opened += 1
