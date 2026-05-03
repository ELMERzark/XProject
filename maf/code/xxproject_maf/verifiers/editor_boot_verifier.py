"""Deterministic verifier: does Editor boot far enough that our project's
Python init runs and our tool registry populates?

Wraps :func:`tools.editor.run_editor_smoke`. The mechanism is documented
there; in short, we launch Editor with ``--runpython editor_boot_smoke.py``
and poll for the JSON marker the smoke script writes. The marker's
``ok``/``gem_loaded``/``tool_count`` is the source of truth.

What "ok" means here: the smoke probe reached far enough to populate
``xxproject_mcp.registry`` (i.e., bootstrap.py ran and tool modules
imported clean). This is a proxy for "Editor activate path didn't
crash before reaching the project's Python init". A stronger probe
(SerializeContext lookup of one of our reflected C++ classes) would be
ideal but is its own rabbit hole; tracked in V9 candidates.

Failure classification (mapped from
``EditorSmokeResult.failure_reason``):

  - ``EXE_MISSING``      — run a build first (BuildVerifier prerequisite)
  - ``SMOKE_MISSING``    — Editor/Scripts/xxproject_mcp/editor_boot_smoke.py
                            missing (developer mistake)
  - ``TIMEOUT``          — Editor never wrote the marker within
                            ``timeout_sec`` (probable hang during init)
  - ``MARKER_INVALID``   — marker file appeared but JSON didn't parse
                            (smoke script bug)
  - ``GEM_NOT_LOADED``   — marker says ``ok=False`` (registry empty;
                            tool module imports failed inside Editor)
  - ``EARLY_EXIT``       — Editor process exited without writing a
                            marker (probable crash before reaching
                            python_init)

We also tail the engine's ``user/log/Editor.log`` for context and
classify any ``[Fatal]`` / ``[Assert]`` / ``[Error]`` lines into
issues, but those are now diagnostic context — the primary signal is
the marker.
"""
from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .. import paths as _paths
from ..memory import IssueSeverity, VerifyKind
from ..tools.editor import (
    EditorLogEntry,
    EditorLogReport,
    EditorSmokeResult,
    parse_editor_log,
    run_editor_smoke,
    summarize_for_prompt,
)
from .base import VerifyContext, VerifyOutcome, Verifier, trim_errors


# Files whose changes can plausibly affect Editor boot. .cpp/.h/.hpp/.inl
# are the obvious cases. CMakeLists.txt and *.cmake also count because
# build-system changes can subtly break gem activate (e.g. dropped
# AZ_DECLARE_MODULE_CLASS). Asset / level / prefab changes can't break
# boot — we explicitly exclude them.
_BOOT_AFFECTING_SUFFIXES = (".cpp", ".h", ".hpp", ".inl", ".cmake")
_BOOT_AFFECTING_FILENAMES = ("CMakeLists.txt",)


def _path_can_affect_boot(path_str: str) -> bool:
    """True if a changed file at ``path_str`` could plausibly affect Editor
    boot. Conservative — false positives waste a smoke run, false
    negatives hide a regression."""
    p = path_str.lower()
    if p.endswith(_BOOT_AFFECTING_SUFFIXES):
        return True
    name = path_str.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    return name in _BOOT_AFFECTING_FILENAMES


@dataclass
class EditorBootVerifier(Verifier):
    """Run Editor with the boot smoke script, parse the marker, report.

    All boot config knobs live on the verifier instance so a supervisor
    can keep one verifier per profile (e.g. profile / release) without
    rewiring.
    """

    profile: str = "profile"
    timeout_sec: int = 120
    log_path_override: Optional[Path] = None
    max_issue_count: int = 5

    KIND = VerifyKind.EDITOR_BOOT

    def __post_init__(self) -> None:
        super().__init__(store=None)

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        started = time.monotonic()
        log_to = _paths.REPORTS_DIR / "editor_boot"

        # Feature-end cpp gate: when MainLoop hands us a baseline ref, query
        # git for files changed since it. Skip the (slow) Editor boot if no
        # plausibly-boot-affecting file changed — saves ~30-60s per feature
        # of pure level/doc/script_writer work.
        if ctx.feature_baseline_ref:
            should_run, gate_summary = self._cpp_gate(
                project_root=ctx.project_root,
                baseline_ref=ctx.feature_baseline_ref,
            )
            if not should_run:
                return self._record_skipped(ctx, gate_summary, started)

        run = run_editor_smoke(
            build_dir=_paths.BUILD_DIR,
            project_root=ctx.project_root,
            profile=self.profile,
            timeout_sec=self.timeout_sec,
            log_to=log_to,
            task_id=ctx.task_id,
        )

        # Tail the engine's Editor.log into a structured report — used
        # purely for issue-creation and prompt context now (NOT as the
        # success signal; the marker file is authoritative).
        log_report = self._scan_editor_log(ctx.project_root)

        ok = run.ok
        ok_reason = run.failure_reason if run.failure_reason else "STARTED"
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

    def _collect_error_lines(
        self,
        run: EditorSmokeResult,
        log_report: EditorLogReport,
    ) -> list[str]:
        """Build a flat list of error lines for the verify_run record. Includes
        the smoke probe's own errors (gem-load failures) + any Fatal/Assert/
        Error lines tail-scanned from Editor.log."""
        lines: list[str] = []

        # Smoke-side errors first — these are the most actionable.
        if run.failure_reason is not None:
            lines.append(self._reason_to_line(run))

        if run.marker is not None:
            for err in run.marker.get("errors", []) or []:
                lines.append(f"smoke: {err}")

        # Engine log errors as additional context (don't promote them to
        # the failure signal — the marker did that already).
        for entry in log_report.fatals:
            lines.append(self._fmt(entry, fallback="Fatal"))
        for entry in log_report.asserts:
            lines.append(self._fmt(entry, fallback="Assert"))
        for entry in log_report.errors:
            lines.append(self._fmt(entry, fallback="Error"))

        return lines

    def _reason_to_line(self, run: EditorSmokeResult) -> str:
        """Render the failure_reason as a one-line summary the supervisor
        can act on. Each reason has a specific actionable hint."""
        reason = run.failure_reason
        if reason == "EXE_MISSING":
            return (
                "Editor.exe not found at the expected path; run BuildVerifier "
                "first (or `maf tool build --target Editor`)."
            )
        if reason == "SMOKE_MISSING":
            return (
                "Editor/Scripts/xxproject_mcp/editor_boot_smoke.py is missing — "
                "this is a project setup error, not an Editor bug."
            )
        if reason == "TIMEOUT":
            return (
                f"Editor failed to write boot marker within {self.timeout_sec}s "
                "(probable init hang). Inspect Editor.log tail for the last activity."
            )
        if reason == "MARKER_INVALID":
            return "Editor wrote boot marker but JSON did not parse — smoke script bug."
        if reason == "GEM_NOT_LOADED":
            errs = []
            if run.marker is not None:
                errs = run.marker.get("errors", []) or []
            tail = f" reasons: {errs}" if errs else ""
            return (
                "Editor reached project Python init but registry stayed empty "
                f"(tool module import failed).{tail}"
            )
        if reason == "EARLY_EXIT":
            return (
                f"Editor exited (code={run.exit_code}) before writing the boot marker — "
                "probable crash before project Python init."
            )
        return f"editor boot failed: {reason}"

    def _fmt(self, entry: EditorLogEntry, *, fallback: str) -> str:
        text = entry.raw.strip() if entry.raw else fallback
        return text[:300] + ("..." if len(text) > 300 else "")

    def _open_issues(
        self,
        task_id: str,
        run: EditorSmokeResult,
        log_report: EditorLogReport,
    ) -> None:
        """Open up to ``max_issue_count`` issues. Always open one for the
        primary failure reason (CRITICAL/ERROR depending on kind), then
        any Fatal/Assert/Error log lines as additional context."""
        opened = 0

        # Reason-driven primary issue.
        primary_severity = (
            IssueSeverity.CRITICAL
            if run.failure_reason in ("EXE_MISSING", "SMOKE_MISSING", "EARLY_EXIT")
            else IssueSeverity.ERROR
        )
        self.store.open_issue(
            source="EditorBootVerifier",
            severity=primary_severity,
            summary=self._reason_to_line(run),
            task_id=task_id,
        )
        opened += 1

        # Stop early for setup-bug kinds — the log report won't be illuminating.
        if run.failure_reason in ("EXE_MISSING", "SMOKE_MISSING"):
            return

        seen: set[str] = set()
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

    # --- cpp-gate ---

    def _cpp_gate(
        self,
        *,
        project_root: Path,
        baseline_ref: str,
    ) -> tuple[bool, str]:
        """Returns ``(should_run, summary)``. ``should_run`` is True when at
        least one boot-affecting file changed since ``baseline_ref``, False
        when nothing did (or when git itself errored — fail open: better
        to run a wasted smoke than to silently skip a real regression)."""
        try:
            proc = subprocess.run(
                ["git", "diff", "--name-only", f"{baseline_ref}..HEAD"],
                cwd=str(project_root),
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (FileNotFoundError, subprocess.SubprocessError) as exc:
            # git absent / hung — fail open.
            return True, f"cpp-gate failed open ({type(exc).__name__}: {exc}); running smoke"
        if proc.returncode != 0:
            stderr = (proc.stderr or "").strip()
            return True, f"cpp-gate git diff returned {proc.returncode}: {stderr[:200]}; running smoke"

        changed = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        affecting = [p for p in changed if _path_can_affect_boot(p)]
        if affecting:
            return True, (
                f"cpp-gate: {len(affecting)} boot-affecting file(s) changed since "
                f"{baseline_ref[:8]} → running smoke"
            )
        return False, (
            f"cpp-gate: 0 of {len(changed)} changed file(s) can affect boot since "
            f"{baseline_ref[:8]} → skipping smoke (treated as pass)"
        )

    def _record_skipped(
        self,
        ctx: VerifyContext,
        gate_summary: str,
        started: float,
    ) -> VerifyOutcome:
        """Persist a verify_run with ok=True so the audit trail shows the
        smoke was considered + skipped (not silently absent)."""
        verify_run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=True,
            errors=[],
            artifacts_dir=None,
        )
        summary = f"[editor_boot] SKIPPED  {gate_summary}"
        return VerifyOutcome(
            ok=True,
            kind=self.KIND,
            verify_run_id=verify_run.id,
            errors=(),
            artifacts_dir=None,
            summary=summary,
            elapsed_sec=time.monotonic() - started,
        )

    def _format_summary(
        self,
        run: EditorSmokeResult,
        log_report: EditorLogReport,
        *,
        ok: bool,
        ok_reason: str,
    ) -> str:
        """Top-line status + log-bucket counts + tool-level summary tail."""
        marker = run.marker or {}
        head = (
            f"[editor_boot] {ok_reason}  "
            f"ok={run.ok}  reason={run.failure_reason or '-'}  "
            f"timeout={run.timed_out}  log_errors={len(log_report.errors)}  "
            f"asserts={len(log_report.asserts)}  fatals={len(log_report.fatals)}  "
            f"tool_count={marker.get('tool_count', '-')}  elapsed={run.elapsed_sec:.1f}s"
        )
        details = summarize_for_prompt(run)
        return head + "\n" + details
