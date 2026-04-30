"""Deterministic verifier: does Editor headless --server start cleanly?

Wraps :func:`tools.editor.start_editor` and combines two distinct V2 verify
items into one report:
  - V-5 "Editor headless starts without crash"      -> ``started_ok``
  - V-6 "Startup log has no ERROR / ASSERT lines"   -> log_report.errors

Both feed the same ``VerifyOutcome``. We treat them with different severities:
  - ``ok = started_ok AND NOT fatal_detected AND NOT timed_out``
  - Pure log errors / asserts (boot succeeded but log noisy) leave ``ok=True``
    but show up in ``outcome.errors`` so a supervisor can decide whether the
    noise is gating. ADR-003 frames Editor boot as a "minimum reflection
    smoke" check; deeper log policy is a γ concern.

Editor exe missing is its own outcome: ``ok=False`` with a single error
hint pointing at the BuildVerifier as the prerequisite.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .. import paths as _paths
from ..memory import IssueSeverity, VerifyKind
from ..tools.editor import (
    EditorLogEntry,
    EditorLogReport,
    EditorRunResult,
    parse_editor_log,
    start_editor,
    summarize_for_prompt,
)
from .base import VerifyContext, VerifyOutcome, Verifier, trim_errors


@dataclass
class EditorBootVerifier(Verifier):
    """Run Editor headless --server, wait for ready / fatal / timeout, report.

    Boot config knobs all live on the verifier instance so a supervisor can
    keep one verifier per profile (e.g. profile / release) without rewiring.
    """

    profile: str = "profile"
    timeout_sec: int = 300
    log_path_override: Optional[Path] = None
    max_issue_count: int = 5
    # Whether to treat post-boot log errors / asserts as failure (False = log them
    # but keep ok=True; True = downgrade to ok=False even if started). Default
    # follows ADR-003: boot smoke is the floor, deeper log enforcement is γ.
    fail_on_log_errors: bool = False

    KIND = VerifyKind.EDITOR_BOOT

    def __post_init__(self) -> None:
        super().__init__(store=None)

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        started = time.monotonic()
        log_to = _paths.REPORTS_DIR / "editor_boot"

        run = start_editor(
            build_dir=_paths.BUILD_DIR,
            project_root=ctx.project_root,
            profile=self.profile,
            headless_server=True,
            timeout_sec=self.timeout_sec,
            log_to=log_to,
            task_id=ctx.task_id,
            log_path_override=self.log_path_override,
        )

        # Re-scan the engine's Editor.log if available so we get the ERROR /
        # ASSERT / FATAL bucketing the start_editor wrapper doesn't expose
        # in EditorRunResult directly.
        log_report = self._scan_editor_log(ctx.project_root)

        ok, ok_reason = self._compute_ok(run, log_report)
        error_lines = self._collect_error_lines(run, log_report)
        trimmed = trim_errors(error_lines, limit=10)
        artifacts_dir = (
            str(run.log_path.parent.resolve()) if run.log_path is not None else None
        )

        verify_run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=ok,
            errors=list(trimmed),
            artifacts_dir=artifacts_dir,
        )

        if not ok and ctx.open_issues_on_failure:
            self._open_issues(ctx.task_id, run, log_report)

        summary = self._format_summary(run, log_report, ok=ok, ok_reason=ok_reason)

        return VerifyOutcome(
            ok=ok,
            kind=self.KIND,
            verify_run_id=verify_run.id,
            errors=trimmed,
            artifacts_dir=artifacts_dir,
            summary=summary,
            elapsed_sec=time.monotonic() - started,
        )

    # --- helpers ---

    def _scan_editor_log(self, project_root: Path) -> EditorLogReport:
        """Read the engine's Editor.log (or an override) into a structured report."""
        log_path = self.log_path_override or (project_root / "user" / "log" / "Editor.log")
        return parse_editor_log(log_path)

    def _compute_ok(self, run: EditorRunResult, log_report: EditorLogReport) -> tuple[bool, str]:
        """Return ``(ok, reason)`` where reason is a short status tag.

        Reasons (used in summary line):
          - ``"STARTED"``      Editor reached a ready marker
          - ``"FATAL"``        explicit fatal log line OR fatal_detected
          - ``"TIMEOUT"``      no ready / no fatal within timeout_sec
          - ``"EXE_MISSING"``  the executable wasn't found (build first)
          - ``"FAILED"``       editor exited / crashed without a ready marker
          - ``"LOG_ERRORS"``   started_ok=True but log had errors and
                               ``fail_on_log_errors=True``
        """
        if run.pid is None and "Editor executable not found" in run.captured_output:
            return False, "EXE_MISSING"
        if run.fatal_detected or log_report.has_fatal:
            return False, "FATAL"
        if run.timed_out:
            return False, "TIMEOUT"
        if not run.started_ok:
            return False, "FAILED"
        if self.fail_on_log_errors and (log_report.errors or log_report.asserts):
            return False, "LOG_ERRORS"
        return True, "STARTED"

    def _collect_error_lines(
        self,
        run: EditorRunResult,
        log_report: EditorLogReport,
    ) -> list[str]:
        """Build a flat list of error / assert / fatal lines for the verify_run record."""
        lines: list[str] = []
        if run.pid is None and "Editor executable not found" in run.captured_output:
            lines.append(
                "Editor.exe not found at the expected path; run BuildVerifier first "
                "(or `maf tool build --target Editor`)."
            )
        for entry in log_report.fatals:
            lines.append(self._fmt(entry, fallback="Fatal"))
        for entry in log_report.asserts:
            lines.append(self._fmt(entry, fallback="Assert"))
        for entry in log_report.errors:
            lines.append(self._fmt(entry, fallback="Error"))
        if run.timed_out and not lines:
            lines.append(f"Editor failed to reach a ready marker within {self.timeout_sec}s")
        return lines

    def _fmt(self, entry: EditorLogEntry, *, fallback: str) -> str:
        text = entry.raw.strip() if entry.raw else fallback
        # Editor.log lines are usually one-liners but cap defensively.
        return text[:300] + ("..." if len(text) > 300 else "")

    def _open_issues(
        self,
        task_id: str,
        run: EditorRunResult,
        log_report: EditorLogReport,
    ) -> None:
        """Open up to ``max_issue_count`` issues, prioritising fatal > assert > error."""
        opened = 0

        if run.pid is None and "Editor executable not found" in run.captured_output:
            self.store.open_issue(
                source="EditorBootVerifier",
                severity=IssueSeverity.CRITICAL,
                summary="Editor.exe not found — run a build before re-trying boot verification.",
                task_id=task_id,
            )
            return  # if exe missing, no point reading the log

        seen: set[str] = set()
        # Order: fatals first, asserts, errors. Stop when we hit max_issue_count.
        for severity, entries in (
            (IssueSeverity.CRITICAL, log_report.fatals),
            (IssueSeverity.ERROR, log_report.asserts),
            (IssueSeverity.ERROR, log_report.errors),
        ):
            for entry in entries:
                if opened >= self.max_issue_count:
                    return
                key = entry.raw.strip()
                if key in seen:
                    continue
                seen.add(key)
                self.store.open_issue(
                    source="EditorBootVerifier",
                    severity=severity,
                    summary=self._fmt(entry, fallback=severity.value),
                    task_id=task_id,
                )
                opened += 1

        if run.timed_out and opened < self.max_issue_count:
            self.store.open_issue(
                source="EditorBootVerifier",
                severity=IssueSeverity.ERROR,
                summary=f"Editor headless did not reach a ready marker within {self.timeout_sec}s",
                task_id=task_id,
            )

    def _format_summary(
        self,
        run: EditorRunResult,
        log_report: EditorLogReport,
        *,
        ok: bool,
        ok_reason: str,
    ) -> str:
        """Top-line status + log-bucket counts + tool-level summary tail."""
        head = (
            f"[editor_boot] {ok_reason}  "
            f"started_ok={run.started_ok}  fatal={run.fatal_detected}  "
            f"timeout={run.timed_out}  log_errors={len(log_report.errors)}  "
            f"asserts={len(log_report.asserts)}  fatals={len(log_report.fatals)}  "
            f"elapsed={run.elapsed_sec:.1f}s"
        )
        details = summarize_for_prompt(run)
        return head + "\n" + details
