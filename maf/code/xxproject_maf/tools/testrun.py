"""Python test runner tool for MAF V2.

Wraps the maf_venv's pytest invocation. Used by TestVerifier to run agents'
emitted Python integration tests under ``Gem/PythonTests/``. The result is
a structured :class:`RunResult` rather than raw stdout so verifier
agents can reason over pass/fail counts directly.

We do not run O3DE's ``editor_test`` driver here — that path lives in
:mod:`tools.editor` (it requires Editor boot and is much slower). This
module is for plain pytest / py.test invocations.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from .files import PathLike, write_file


# Pytest summary line varieties:
#   "============================= 12 passed in 0.34s ============================="
#   "==================== 3 failed, 9 passed in 1.20s ===================="
#   "========================== 0 failed, 1 passed, 2 skipped in 0.05s =========================="
_PYTEST_COUNT_RE = re.compile(
    r"(\d+)\s+(passed|failed|error|errors|skipped|warning|warnings|xfailed|xpassed)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RunResult:
    """Parsed pytest outcome."""

    ok: bool
    exit_code: int
    elapsed_sec: float
    passed: int
    failed: int
    errors: int
    skipped: int
    short_summary: str        # the last 5-15 lines of pytest output (the summary block)
    full_log_path: Optional[Path]
    cmd: tuple[str, ...]


def _parse_counts(text: str) -> tuple[int, int, int, int]:
    """Return (passed, failed, errors, skipped). Tolerant of missing categories."""
    counts = {"passed": 0, "failed": 0, "error": 0, "errors": 0, "skipped": 0}
    for n_str, key in _PYTEST_COUNT_RE.findall(text):
        k = key.lower()
        if k in counts:
            counts[k] = int(n_str)
    errors = counts["errors"] + counts["error"]
    return counts["passed"], counts["failed"], errors, counts["skipped"]


def _short_summary(text: str, *, tail_lines: int = 15) -> str:
    """Last few lines of pytest output, including the summary banner."""
    lines = text.strip().splitlines()
    return "\n".join(lines[-tail_lines:]) if len(lines) > tail_lines else "\n".join(lines)


def _utc_ts_dir() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def run_python_tests(
    *,
    python_exe: PathLike,
    test_root: PathLike,
    filter_expr: Optional[str] = None,
    timeout_sec: int = 600,
    extra_args: Sequence[str] = (),
    log_to: Optional[PathLike] = None,
    task_id: Optional[str] = None,
) -> RunResult:
    """Invoke ``<python_exe> -m pytest <test_root> [-k filter] [extra_args...]``.

    ``filter_expr`` becomes ``-k <expr>``. ``extra_args`` are passed verbatim
    after the standard arguments — useful for ``-x`` (stop on first fail) or
    ``--maxfail=3``.

    On timeout we set ``ok=False`` and append a synthetic note to the log;
    no exception is raised because the verifier agent should be able to
    reason about timeouts the same way it reasons about real failures.
    """
    cmd: list[str] = [str(python_exe), "-m", "pytest", str(test_root)]
    if filter_expr:
        cmd.extend(["-k", filter_expr])
    if extra_args:
        cmd.extend(str(a) for a in extra_args)

    started = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        exit_code = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        exit_code = -1
        stdout = exc.stdout or ""
        stderr = (exc.stderr or "") + f"\n[maf] pytest timed out after {timeout_sec}s"
    except FileNotFoundError:
        exit_code = -2
        stdout = ""
        stderr = f"[maf] python interpreter not found: {python_exe}"

    elapsed = time.monotonic() - started
    combined = stdout + "\n" + stderr
    passed, failed, errors, skipped = _parse_counts(combined)
    summary = _short_summary(combined)

    full_log_path: Optional[Path] = None
    if log_to is not None:
        log_dir = Path(log_to) / (task_id or "no_task") / _utc_ts_dir()
        full_log_path = log_dir / "full.log"
        write_file(full_log_path, combined)

    # pytest exit code semantics: 0 = all passed, 1 = some failed, 2 = collection error,
    # 3 = internal error, 4 = usage error, 5 = no tests collected. We treat exit 0 OR
    # (exit 5 AND no failures) as "ok". Internal/usage errors propagate as not ok.
    ok = exit_code == 0 or (exit_code == 5 and failed == 0 and errors == 0)

    return RunResult(
        ok=ok,
        exit_code=exit_code,
        elapsed_sec=elapsed,
        passed=passed,
        failed=failed,
        errors=errors,
        skipped=skipped,
        short_summary=summary,
        full_log_path=full_log_path,
        cmd=tuple(cmd),
    )


def summarize_for_prompt(result: RunResult) -> str:
    """One-line + tail snapshot for verifier prompts."""
    status = "PASS" if result.ok else f"FAIL (exit {result.exit_code})"
    head = (
        f"[python_test] {status}  "
        f"passed={result.passed} failed={result.failed} "
        f"errors={result.errors} skipped={result.skipped} "
        f"elapsed={result.elapsed_sec:.1f}s"
    )
    if result.short_summary:
        return head + "\n--- last lines ---\n" + result.short_summary
    return head
