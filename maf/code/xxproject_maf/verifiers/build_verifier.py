"""Deterministic verifier: did ``cmake --build`` succeed?

Wraps :func:`tools.build.build_project` and records:
  - one :class:`VerifyRun` per call (kind=BUILD)
  - one :class:`Issue` per parsed compiler error when failing
    (capped via :func:`trim_errors`)

The full compiler output is dumped under
``maf/reports/build/<task_id>/<ts>/full.log`` by ``build_project`` itself;
this verifier only stores summaries in memory so the state file stays small.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from .. import paths as _paths
from ..memory import IssueSeverity, VerifyKind
from ..tools.build import BuildDiagnostic, build_project, summarize_for_prompt
from .base import VerifyContext, VerifyOutcome, Verifier, trim_errors


@dataclass
class BuildVerifier(Verifier):
    """Deterministic build verifier.

    Constructor params double as the cmake invocation knobs so the
    supervisor can keep one verifier per build profile (e.g. profile vs
    release) without juggling state.
    """

    target: str = "Editor"
    profile: str = "profile"
    timeout_sec: int = 1800
    cmake_exe: str = "cmake"
    max_issue_count: int = 5  # max issues opened per failed build (don't drown the issue tracker)

    KIND = VerifyKind.BUILD

    def __post_init__(self) -> None:
        # ``Verifier.__init__`` takes a store; dataclass post-init plays nice with it.
        super().__init__(store=None)

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        started = time.monotonic()
        log_to = _paths.REPORTS_DIR / "build"

        result = build_project(
            build_dir=_paths.BUILD_DIR,
            target=self.target,
            profile=self.profile,
            timeout_sec=self.timeout_sec,
            cmake_exe=self.cmake_exe,
            log_to=log_to,
            task_id=ctx.task_id,
        )

        error_summaries = [self._format_diag(d) for d in result.errors]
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
            self._open_issues(ctx.task_id, result.errors)

        return VerifyOutcome(
            ok=result.ok,
            kind=self.KIND,
            verify_run_id=verify_run.id,
            errors=trimmed,
            artifacts_dir=artifacts_dir,
            summary=summarize_for_prompt(result),
            elapsed_sec=time.monotonic() - started,
        )

    def _open_issues(self, task_id: str, diagnostics: tuple[BuildDiagnostic, ...]) -> None:
        """Open up to ``max_issue_count`` issues, one per distinct error.

        Distinct = (code, file). Identical errors at the same site collapse.
        Severity stays ``ERROR`` regardless of MSVC level, since "fatal" vs
        "error" don't change "build is broken" — the build is broken either way.
        """
        seen: set[tuple[str, str]] = set()
        opened = 0
        for diag in diagnostics:
            if opened >= self.max_issue_count:
                break
            key = (diag.code or "", diag.path or "")
            if key in seen:
                continue
            seen.add(key)
            summary = self._format_diag(diag, prefix=False)
            self.store.open_issue(
                source="BuildVerifier",
                severity=IssueSeverity.ERROR,
                summary=summary,
                task_id=task_id,
            )
            opened += 1

    def _format_diag(self, diag: BuildDiagnostic, *, prefix: bool = True) -> str:
        """Compact one diagnostic into a single-line summary."""
        loc = ""
        if diag.path:
            loc = f"{diag.path}:{diag.line}" if diag.line is not None else diag.path
            loc += " "
        code = f"[{diag.code}] " if diag.code else ""
        if prefix:
            return f"{diag.level} {code}{loc}{diag.message}".strip()
        return f"{code}{loc}{diag.message}".strip()
