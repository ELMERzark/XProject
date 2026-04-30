"""O3DE Editor automation for MAF V2.

ADR-003 mandates headless ``--server`` startup as the default verifier path.
This module wraps:
  - :func:`start_editor`        — launch + wait for "Engine initialized" (or
    timeout / fatal log line), then KILL the process. Always cleans up.
  - :func:`parse_editor_log`    — scan an Editor.log file for ERROR / ASSERT
    / WARNING categories so verifier agents can react to them.

We do NOT keep Editor running for interactive verification in α; that's a
β concern. Boot-and-die is enough to prove the Gem reflects + descriptors
register.

Editor.log location is engine-managed: ``<USERPROFILE>/.o3de/...`` or the
project's ``user/log/Editor.log`` depending on how the engine was built.
:func:`start_editor` lets the caller pass a ``log_path`` override; the
default tries the project-relative path first.
"""
from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from .files import PathLike, write_file


# Editor.log lines look roughly like:
#   <14:23:01> [Error] (FactoryRegistry) - Could not register foo
#   <14:23:01> (Warning) - Some warning
#   <14:23:01> [Assert] - assertion failed at ...
_LOG_LEVEL_RE = re.compile(
    r"\[(?P<level>Error|Warning|Trace|Assert|Critical|Fatal)\]"
    r"|\((?P<level2>Error|Warning|Trace|Assert|Critical|Fatal)\)",
    re.IGNORECASE,
)

# Markers we look for to declare "Editor is up enough to verify" / "Editor fatally died".
_READY_MARKERS = (
    "Engine initialized",
    "Editor is initialized",
    "Component application initialized",
)
_FATAL_MARKERS = (
    "[Fatal]", "(Fatal)",
    "Editor crashed",
    "Encountered an unhandled exception",
)


@dataclass(frozen=True)
class EditorLogEntry:
    """One classified log line."""

    level: str    # "Error" / "Warning" / "Assert" / "Critical" / "Fatal" / "Trace"
    raw: str


@dataclass(frozen=True)
class EditorLogReport:
    """Outcome of :func:`parse_editor_log`."""

    errors: tuple[EditorLogEntry, ...]
    warnings: tuple[EditorLogEntry, ...]
    asserts: tuple[EditorLogEntry, ...]
    fatals: tuple[EditorLogEntry, ...]

    @property
    def has_fatal(self) -> bool:
        return bool(self.fatals)


@dataclass(frozen=True)
class EditorRunResult:
    """Outcome of :func:`start_editor`."""

    started_ok: bool
    timed_out: bool
    fatal_detected: bool
    elapsed_sec: float
    log_path: Optional[Path]
    pid: Optional[int]
    cmd: tuple[str, ...]
    captured_output: str         # combined stdout/stderr from the editor process
    log_excerpt: str = ""        # tail of editor.log if available


def _utc_ts_dir() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def parse_editor_log(
    path: PathLike,
    *,
    since_byte: int = 0,
    encoding: str = "utf-8",
) -> EditorLogReport:
    """Read ``path`` from ``since_byte`` to EOF and bucket lines by severity.

    ``since_byte`` lets callers tail incrementally (track previous EOF, pass
    it next time). When the file is missing we return an all-empty report
    rather than raising — callers decide if absence is a failure.
    """
    p = Path(path)
    if not p.exists():
        return EditorLogReport((), (), (), ())
    try:
        with open(p, "rb") as fh:
            fh.seek(since_byte)
            blob = fh.read()
        text = blob.decode(encoding, errors="replace")
    except OSError:
        return EditorLogReport((), (), (), ())

    errors: list[EditorLogEntry] = []
    warnings: list[EditorLogEntry] = []
    asserts: list[EditorLogEntry] = []
    fatals: list[EditorLogEntry] = []

    for raw_line in text.splitlines():
        # Fatal lines beat everything; check raw markers first.
        if any(m in raw_line for m in _FATAL_MARKERS):
            fatals.append(EditorLogEntry(level="Fatal", raw=raw_line))
            continue
        m = _LOG_LEVEL_RE.search(raw_line)
        if not m:
            continue
        level = (m.group("level") or m.group("level2") or "").capitalize()
        entry = EditorLogEntry(level=level, raw=raw_line)
        if level in ("Error", "Critical"):
            errors.append(entry)
        elif level == "Warning":
            warnings.append(entry)
        elif level in ("Assert",):
            asserts.append(entry)
        elif level == "Fatal":
            fatals.append(entry)
        # Trace-level lines we ignore.

    return EditorLogReport(
        errors=tuple(errors),
        warnings=tuple(warnings),
        asserts=tuple(asserts),
        fatals=tuple(fatals),
    )


def _resolve_editor_exe(build_dir: PathLike, profile: str = "profile") -> Path:
    """Compute the canonical Editor.exe path under a build dir."""
    return Path(build_dir) / "bin" / profile / "Editor.exe"


def start_editor(
    *,
    build_dir: PathLike,
    project_root: PathLike,
    profile: str = "profile",
    headless_server: bool = True,
    timeout_sec: int = 300,
    extra_args: Sequence[str] = (),
    log_to: Optional[PathLike] = None,
    task_id: Optional[str] = None,
    log_path_override: Optional[PathLike] = None,
    editor_exe: Optional[PathLike] = None,
    poll_interval_sec: float = 0.5,
) -> EditorRunResult:
    """Launch Editor headless, wait for ready / timeout, kill, return diagnostics.

    Behavior:
      - If ``editor_exe`` is None, computed as ``<build_dir>/bin/<profile>/Editor.exe``.
      - With ``headless_server=True`` (ADR-003 default), launches with
        ``--server --rhi=null --autoexec_ide=0 --regset=...`` so no GUI is needed.
      - Polls Editor.log every ``poll_interval_sec`` for either:
          * one of ``_READY_MARKERS``  -> declare started_ok=True, kill, return
          * any of ``_FATAL_MARKERS``  -> declare fatal_detected=True, kill, return
          * timeout                    -> declare timed_out=True, kill, return
      - Always sends SIGTERM/Terminate to the process before returning so we
        never leave a zombie Editor running between verifier runs.

    The combined captured stdout/stderr is dumped to
    ``maf/reports/editor_boot/<task_id>/<ts>/full.log`` when ``log_to`` is set,
    plus a 200-line tail of the actual ``Editor.log`` (the engine's log file)
    in ``log_excerpt``.
    """
    exe = Path(editor_exe) if editor_exe else _resolve_editor_exe(build_dir, profile)
    project_root = Path(project_root)

    cmd: list[str] = [str(exe)]
    if headless_server:
        cmd.extend([
            "--server",
            "--rhi=null",
            "--autoexec_ide=0",
            f"--regset=/Amazon/AzCore/Bootstrap/sys_game_folder={project_root.name}",
        ])
    cmd.extend(str(a) for a in extra_args)

    log_path = (
        Path(log_path_override)
        if log_path_override is not None
        else project_root / "user" / "log" / "Editor.log"
    )

    started = time.monotonic()

    if not exe.exists():
        # Surface plainly — verifier should read this and either kick off a
        # build first or give up.
        captured = f"[maf] Editor executable not found: {exe}"
        full_log_path = _maybe_write_full_log(log_to, task_id, captured)
        return EditorRunResult(
            started_ok=False, timed_out=False, fatal_detected=False,
            elapsed_sec=time.monotonic() - started,
            log_path=full_log_path,
            pid=None,
            cmd=tuple(cmd),
            captured_output=captured,
        )

    proc = subprocess.Popen(
        cmd,
        cwd=str(project_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    pid = proc.pid

    captured_lines: list[str] = []
    capture_lock = threading.Lock()

    def _drain_stdout() -> None:
        # Safe to read line-by-line because we asked for line buffering.
        if proc.stdout is None:
            return
        for line in proc.stdout:
            with capture_lock:
                captured_lines.append(line)
            if len(captured_lines) > 5000:
                # Cap to keep memory bounded for long-running boots.
                with capture_lock:
                    del captured_lines[:1000]

    drain_thread = threading.Thread(target=_drain_stdout, daemon=True)
    drain_thread.start()

    # Truncate the log file's pre-existing content so we only scan what THIS
    # boot produces. We do this by recording the byte offset at start.
    log_initial_size = log_path.stat().st_size if log_path.exists() else 0

    started_ok = False
    fatal_detected = False
    timed_out = False
    deadline = time.monotonic() + timeout_sec

    try:
        while True:
            if proc.poll() is not None:
                # Editor exited on its own (could be ready, could be crash).
                # Re-scan log to classify.
                rep = parse_editor_log(log_path, since_byte=log_initial_size)
                fatal_detected = rep.has_fatal
                # We don't claim started_ok unless a ready marker appeared.
                started_ok = _saw_ready_in_capture(captured_lines, capture_lock) or _saw_ready_in_log(log_path, log_initial_size)
                break

            if time.monotonic() >= deadline:
                timed_out = True
                break

            # Check Editor.log first (more reliable than stdout for engine state).
            if log_path.exists():
                rep = parse_editor_log(log_path, since_byte=log_initial_size)
                if rep.has_fatal:
                    fatal_detected = True
                    break
                if _saw_ready_in_log(log_path, log_initial_size):
                    started_ok = True
                    break
            elif _saw_ready_in_capture(captured_lines, capture_lock):
                started_ok = True
                break
            elif _saw_fatal_in_capture(captured_lines, capture_lock):
                fatal_detected = True
                break

            time.sleep(poll_interval_sec)
    finally:
        _terminate_proc(proc)
        drain_thread.join(timeout=2.0)

    elapsed = time.monotonic() - started
    with capture_lock:
        captured_text = "".join(captured_lines)
    log_excerpt = _tail_log(log_path, log_initial_size, max_lines=200)

    full_log_path = _maybe_write_full_log(log_to, task_id, captured_text + "\n--- Editor.log tail ---\n" + log_excerpt)

    return EditorRunResult(
        started_ok=started_ok,
        timed_out=timed_out,
        fatal_detected=fatal_detected,
        elapsed_sec=elapsed,
        log_path=full_log_path,
        pid=pid,
        cmd=tuple(cmd),
        captured_output=captured_text,
        log_excerpt=log_excerpt,
    )


def _saw_ready_in_capture(lines: list[str], lock: threading.Lock) -> bool:
    with lock:
        return any(any(m in line for m in _READY_MARKERS) for line in lines)


def _saw_fatal_in_capture(lines: list[str], lock: threading.Lock) -> bool:
    with lock:
        return any(any(m in line for m in _FATAL_MARKERS) for line in lines)


def _saw_ready_in_log(log_path: Path, since: int) -> bool:
    if not log_path.exists():
        return False
    try:
        with open(log_path, "rb") as fh:
            fh.seek(since)
            blob = fh.read()
        text = blob.decode("utf-8", errors="replace")
    except OSError:
        return False
    return any(m in text for m in _READY_MARKERS)


def _tail_log(log_path: Path, since: int, *, max_lines: int = 200) -> str:
    if not log_path.exists():
        return ""
    try:
        with open(log_path, "rb") as fh:
            fh.seek(since)
            blob = fh.read()
        text = blob.decode("utf-8", errors="replace")
    except OSError:
        return ""
    lines = text.splitlines()
    return "\n".join(lines[-max_lines:])


def _maybe_write_full_log(log_to: Optional[PathLike], task_id: Optional[str], content: str) -> Optional[Path]:
    if log_to is None:
        return None
    log_dir = Path(log_to) / (task_id or "no_task") / _utc_ts_dir()
    full_log_path = log_dir / "full.log"
    # Ensure trailing newline so the file always ends in CRLF on disk and
    # downstream `tail` / log viewers don't fight a missing terminator.
    if not content.endswith("\n"):
        content = content + "\n"
    write_file(full_log_path, content)
    return full_log_path


def _terminate_proc(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        proc.terminate()
        try:
            proc.wait(timeout=5)
            return
        except subprocess.TimeoutExpired:
            pass
        proc.kill()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
    except Exception:
        # Best-effort; if even kill fails, leave it for OS to reap.
        pass


def summarize_for_prompt(result: EditorRunResult) -> str:
    """Compact text summary of an Editor boot run for verifier prompts."""
    if result.started_ok:
        status = "STARTED"
    elif result.fatal_detected:
        status = "FATAL"
    elif result.timed_out:
        status = "TIMEOUT"
    elif result.pid is None:
        status = "EXE_MISSING"
    else:
        status = "FAILED"
    lines = [f"[editor_boot] {status}  elapsed={result.elapsed_sec:.1f}s  pid={result.pid}"]
    if result.log_path:
        lines.append(f"full log: {result.log_path}")
    if result.log_excerpt:
        lines.append("--- Editor.log tail (200 lines) ---")
        lines.append(result.log_excerpt)
    return "\n".join(lines)
