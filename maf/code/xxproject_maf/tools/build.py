"""C++ build tool for MAF V2.

Wraps ``cmake --build <build_dir> --config <profile> --target <target>`` and
parses MSVC stdout/stderr into structured ``BuildError`` / ``BuildWarning``
records the BuildVerifier agent can reason over.

Build artifacts:
  - Full stdout/stderr is dumped to ``maf/reports/build/<task_id>/<ts>/full.log``
    so post-mortem analysis is possible.
  - The structured ``BuildResult`` summarizes pass/fail + counts + first 30
    errors so it fits in a prompt.

Two import-time concerns kept the implementation simple:
  - We do NOT auto-build on import; the function is the sole side-effect path.
  - The MSVC parser is regex-based, no compiler integration. False negatives
    (missed warning kinds) are acceptable; false positives (claiming an error
    on a clean line) are not.
"""
from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from .files import PathLike, write_file


# MSVC error / warning lines look like:
#   path\to\file.cpp(73,13): error C2039: "Vector3" 不是 "AZ" 的成员
#   path\to\file.cpp(120): warning C4819: ...
#   LINK : fatal error LNK1104: cannot open file 'foo.lib'
#   X.cpp:42:1: error: '...' was not declared    (clang style)
_MSVC_DIAG_RE = re.compile(
    r"""^
    (?P<path>[^()<>|"]*?\.[A-Za-z]+)            # file with extension
    \(
        (?P<line>\d+)                            # line number
        (?:,(?P<col>\d+))?                       # optional column
    \)
    \s*:\s*
    (?P<level>fatal\s+error|error|warning|note)
    \s*
    (?P<code>[A-Z]\d{4,5})?                      # MSVC code (optional)
    \s*:\s*
    (?P<msg>.+?)
    \s*$
    """,
    re.VERBOSE,
)

_LINKER_DIAG_RE = re.compile(
    r"^.*?:\s*(?P<level>fatal\s+error|error|warning)\s+(?P<code>LNK\d+):\s*(?P<msg>.+?)\s*$"
)

# clang-style: "path/to/f.cpp:42:1: error: ..."
_CLANG_DIAG_RE = re.compile(
    r"^(?P<path>[^:]+\.[A-Za-z]+):(?P<line>\d+):(?P<col>\d+):\s*"
    r"(?P<level>fatal error|error|warning|note):\s*(?P<msg>.+?)\s*$"
)


@dataclass(frozen=True)
class BuildDiagnostic:
    """One parsed compiler / linker line."""

    level: str       # "error" / "warning" / "note" / "fatal_error"
    code: Optional[str]
    path: Optional[str]
    line: Optional[int]
    column: Optional[int]
    message: str
    raw: str


@dataclass(frozen=True)
class BuildResult:
    """Outcome of one ``build_project`` invocation."""

    ok: bool
    target: str
    profile: str
    elapsed_sec: float
    exit_code: int
    errors: tuple[BuildDiagnostic, ...]
    warnings: tuple[BuildDiagnostic, ...]
    full_log_path: Optional[Path]   # None when ``log_to`` not provided
    cmd: tuple[str, ...]            # for audit


def _parse_diagnostics(text: str) -> tuple[list[BuildDiagnostic], list[BuildDiagnostic]]:
    """Walk every line of compiler output, classify into errors / warnings.

    A line not matching any regex is skipped (it's progress noise like
    ``"123/456 PlayerControllerComponent.cpp"``).
    """
    errors: list[BuildDiagnostic] = []
    warnings: list[BuildDiagnostic] = []
    for line in text.splitlines():
        diag = _classify_line(line)
        if diag is None:
            continue
        if "error" in diag.level:
            errors.append(diag)
        elif diag.level == "warning":
            warnings.append(diag)
        # Notes are dropped from the structured output (still in full.log).
    return errors, warnings


def _classify_line(line: str) -> Optional[BuildDiagnostic]:
    m = _MSVC_DIAG_RE.match(line)
    if m:
        level = m.group("level").replace(" ", "_")  # "fatal error" -> "fatal_error"
        return BuildDiagnostic(
            level=level,
            code=m.group("code"),
            path=m.group("path").strip() if m.group("path") else None,
            line=int(m.group("line")) if m.group("line") else None,
            column=int(m.group("col")) if m.group("col") else None,
            message=m.group("msg").strip(),
            raw=line,
        )
    m = _CLANG_DIAG_RE.match(line)
    if m:
        level = m.group("level").replace(" ", "_")
        return BuildDiagnostic(
            level=level,
            code=None,
            path=m.group("path").strip(),
            line=int(m.group("line")),
            column=int(m.group("col")),
            message=m.group("msg").strip(),
            raw=line,
        )
    m = _LINKER_DIAG_RE.match(line)
    if m:
        level = m.group("level").replace(" ", "_")
        return BuildDiagnostic(
            level=level,
            code=m.group("code"),
            path=None,
            line=None,
            column=None,
            message=m.group("msg").strip(),
            raw=line,
        )
    return None


def _utc_ts_dir() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build_project(
    *,
    build_dir: PathLike,
    target: str = "Editor",
    profile: str = "profile",
    timeout_sec: int = 1800,
    extra_args: Sequence[str] = (),
    log_to: Optional[PathLike] = None,
    task_id: Optional[str] = None,
    cmake_exe: str = "cmake",
) -> BuildResult:
    """Invoke ``cmake --build`` and return parsed diagnostics.

    ``log_to`` is the directory in which a timestamped ``full.log`` is
    dumped (typically ``maf/reports/build/<task_id>/``). When ``log_to`` is
    None, only the structured ``BuildResult`` is returned and full output is
    discarded — useful for unit tests.

    Timeout: hard upper bound; ``BuildResult.ok=False`` with synthetic
    "build timed out" error if exceeded.

    The cmake command is fixed-shape; ``extra_args`` are passed through verbatim
    after ``--``. We do not let agents inject arbitrary cmake configure args.
    """
    cmd = [
        cmake_exe,
        "--build",
        str(build_dir),
        "--config",
        profile,
        "--target",
        target,
    ]
    if extra_args:
        cmd.append("--")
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
        stderr = (exc.stderr or "") + f"\n[maf] build timed out after {timeout_sec}s"
    except FileNotFoundError as exc:
        # cmake not on PATH — surface clearly rather than crashing the agent.
        exit_code = -2
        stdout = ""
        stderr = f"[maf] cmake executable not found: {exc}"

    elapsed = time.monotonic() - started
    combined = stdout + "\n" + stderr
    errors, warnings = _parse_diagnostics(combined)

    full_log_path: Optional[Path] = None
    if log_to is not None:
        log_dir = Path(log_to) / (task_id or "no_task") / _utc_ts_dir()
        full_log_path = log_dir / "full.log"
        write_file(full_log_path, combined)

    return BuildResult(
        ok=exit_code == 0,
        target=target,
        profile=profile,
        elapsed_sec=elapsed,
        exit_code=exit_code,
        errors=tuple(errors),
        warnings=tuple(warnings),
        full_log_path=full_log_path,
        cmd=tuple(cmd),
    )


def summarize_for_prompt(result: BuildResult, *, max_errors: int = 30) -> str:
    """Compact text summary fit for an LLM prompt.

    First line: pass/fail + counts. Body: up to ``max_errors`` errors with
    file:line:code:message. Warnings get a count line only — supervisors that
    care can iterate on ``result.warnings``.
    """
    lines: list[str] = []
    status = "PASS" if result.ok else f"FAIL (exit {result.exit_code})"
    lines.append(
        f"[build {result.target}/{result.profile}] {status}  "
        f"errors={len(result.errors)}  warnings={len(result.warnings)}  "
        f"elapsed={result.elapsed_sec:.1f}s"
    )
    if result.errors:
        lines.append("--- errors ---")
        for diag in result.errors[:max_errors]:
            loc = f"{diag.path}:{diag.line}" if diag.path else "(no file)"
            code = f" [{diag.code}]" if diag.code else ""
            lines.append(f"  {diag.level}{code} {loc}: {diag.message}")
        if len(result.errors) > max_errors:
            lines.append(f"  ... {len(result.errors) - max_errors} more error(s) elided")
    if result.full_log_path is not None:
        lines.append(f"full log: {result.full_log_path}")
    return "\n".join(lines)
