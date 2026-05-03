"""Editor.exe automation — launch Editor with the project's boot smoke
script, poll for the JSON marker file the script writes, classify result.

History: V2 ADR-003 originally specified a ``--server`` headless mode +
Editor.log marker-string polling. That design used CLI flags that
don't exist in the current Editor build (verified against
``Code/Editor/CryEdit.cpp:420-455`` — only ``BatchMode`` /
``NullRenderer`` / ``runpython`` / ``runpythontest`` / ``autotest_mode``
are real). The current implementation replaces that with:

  - ``--runpython <smoke_script>`` (a real, parser-recognized flag) that
    invokes the project's ``editor_boot_smoke.py`` (see
    ``Editor/Scripts/xxproject_mcp/editor_boot_smoke.py``)
  - The smoke script writes a JSON marker file with structured
    ``ok`` / ``gem_loaded`` / ``tool_count`` / ``errors`` and then
    ``os._exit(0)``
  - We delete any pre-existing marker before launch, then poll the
    expected path with a fresh-vs-stale guard on ``started_at``

Why a marker file (not stdout / log polling): Editor stdout interleaves
with engine logging and is subject to line buffering; log marker text
drifts between O3DE versions; Editor's clean-shutdown event chain can
deadlock. A separate file on disk is the only signal robust against all
three. Same pattern as V8-hybrid mcp_queue.

We retain :func:`parse_editor_log` / :class:`EditorLogReport` from the
prior design — they're still useful for collecting the engine's
own ``user/log/Editor.log`` tail as a failure artifact, even though we
don't use them as the success signal anymore.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from .files import PathLike, write_file


# Sync invariants — these MUST match the Editor-side smoke script. Cross-
# process import isn't possible (Editor's embedded Python and MAF's venv
# are separate interpreters), so we hardcode and enforce match via
# ``tests/test_editor.py::test_marker_relative_path_matches_smoke_script``.
MARKER_RELATIVE_PATH: tuple[str, ...] = (
    "user", "log", "xxproject_editor_boot_smoke.marker.json"
)
SMOKE_SCRIPT_RELATIVE_PATH: tuple[str, ...] = (
    "Editor", "Scripts", "xxproject_mcp", "editor_boot_smoke.py"
)


# Editor.log lines look roughly like:
#   <14:23:01> [Error] (FactoryRegistry) - Could not register foo
#   <14:23:01> [Assert] - assertion failed at ...
_LOG_LEVEL_RE = re.compile(
    r"\[(?P<level>Error|Warning|Trace|Assert|Critical|Fatal)\]"
    r"|\((?P<level2>Error|Warning|Trace|Assert|Critical|Fatal)\)",
    re.IGNORECASE,
)
_FATAL_LINE_MARKERS = (
    "[Fatal]", "(Fatal)",
    "Editor crashed",
    "Encountered an unhandled exception",
)


@dataclass(frozen=True)
class EditorLogEntry:
    """One classified log line (kept for artifact collection)."""

    level: str
    raw: str


@dataclass(frozen=True)
class EditorLogReport:
    """Outcome of :func:`parse_editor_log` — buckets of severity."""

    errors: tuple[EditorLogEntry, ...]
    warnings: tuple[EditorLogEntry, ...]
    asserts: tuple[EditorLogEntry, ...]
    fatals: tuple[EditorLogEntry, ...]

    @property
    def has_fatal(self) -> bool:
        return bool(self.fatals)


@dataclass(frozen=True)
class EditorSmokeResult:
    """Outcome of :func:`run_editor_smoke`."""

    ok: bool
    timed_out: bool
    marker: Optional[dict]            # parsed marker JSON, or None
    failure_reason: Optional[str]     # one of FAILURE_REASON_*; None on success
    elapsed_sec: float
    log_path: Optional[Path]          # MAF-side captured log path
    pid: Optional[int]
    cmd: tuple[str, ...]
    captured_output: str              # stdout/stderr from the editor process
    log_excerpt: str = ""             # tail of engine's Editor.log
    exit_code: Optional[int] = None


# Failure reason tags — verifier maps these to user-visible summaries / issues.
FAILURE_REASON_EXE_MISSING = "EXE_MISSING"
FAILURE_REASON_SMOKE_MISSING = "SMOKE_MISSING"
FAILURE_REASON_TIMEOUT = "TIMEOUT"
FAILURE_REASON_MARKER_INVALID = "MARKER_INVALID"
FAILURE_REASON_GEM_NOT_LOADED = "GEM_NOT_LOADED"
FAILURE_REASON_EARLY_EXIT = "EARLY_EXIT"


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _utc_ts_dir() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _resolve_editor_exe(build_dir: PathLike, profile: str = "profile") -> Path:
    """Canonical Editor.exe path: ``<build_dir>/bin/<profile>/Editor.exe``."""
    return Path(build_dir) / "bin" / profile / "Editor.exe"


def parse_editor_log(
    path: PathLike,
    *,
    since_byte: int = 0,
    encoding: str = "utf-8",
) -> EditorLogReport:
    """Read ``path`` from ``since_byte`` to EOF and bucket lines by severity."""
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
        if any(m in raw_line for m in _FATAL_LINE_MARKERS):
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
        elif level == "Assert":
            asserts.append(entry)
        elif level == "Fatal":
            fatals.append(entry)

    return EditorLogReport(
        errors=tuple(errors),
        warnings=tuple(warnings),
        asserts=tuple(asserts),
        fatals=tuple(fatals),
    )


def _tail_log(log_path: Path, since: int = 0, *, max_lines: int = 200) -> str:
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


def _maybe_write_full_log(
    log_to: Optional[PathLike],
    task_id: Optional[str],
    content: str,
) -> Optional[Path]:
    if log_to is None:
        return None
    log_dir = Path(log_to) / (task_id or "no_task") / _utc_ts_dir()
    full_log_path = log_dir / "full.log"
    if not content.endswith("\n"):
        content = content + "\n"
    write_file(full_log_path, content)
    return full_log_path


def _terminate_proc(proc: subprocess.Popen) -> None:
    """Best-effort SIGTERM → wait → SIGKILL → wait. Never raises."""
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
    except Exception:    # noqa: BLE001
        pass


def _read_marker(marker_path: Path) -> tuple[Optional[dict], Optional[str]]:
    """Read + parse marker JSON. Returns ``(parsed, error)``: exactly one
    is non-None. Missing file → ``(None, None)`` so the poller knows to
    keep waiting."""
    if not marker_path.exists():
        return (None, None)
    try:
        text = marker_path.read_text(encoding="utf-8")
    except OSError as exc:
        return (None, f"marker read failed: {exc}")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return (None, f"marker JSON invalid: {exc}")
    if not isinstance(data, dict):
        return (None, f"marker root is not an object: got {type(data).__name__}")
    return (data, None)


def _is_fresh_marker(data: dict, pre_run_ts: str) -> bool:
    """Treat marker as belonging to this run iff ``started_at`` is strictly
    later than the timestamp we recorded immediately before launching.
    Defends against a stale marker left by a prior run that we forgot to
    delete (extra safety; we do delete pre-launch)."""
    started_at = data.get("started_at")
    if not isinstance(started_at, str):
        return False
    return started_at > pre_run_ts


def run_editor_smoke(
    *,
    build_dir: PathLike,
    project_root: PathLike,
    profile: str = "profile",
    timeout_sec: int = 120,
    log_to: Optional[PathLike] = None,
    task_id: Optional[str] = None,
    extra_args: Sequence[str] = (),
    smoke_script_override: Optional[PathLike] = None,
    marker_path_override: Optional[PathLike] = None,
    editor_exe: Optional[PathLike] = None,
    poll_interval_sec: float = 0.5,
) -> EditorSmokeResult:
    """Launch Editor with the boot smoke script, poll for its marker, classify.

    Pipeline:
      1. Resolve Editor.exe + smoke script + marker path
      2. Delete any pre-existing marker; record pre-run timestamp
      3. ``Popen`` Editor with ``-BatchMode -NullRenderer -autotest_mode
         -skipWelcomeScreenDialog -rhi=null --runpython <smoke>
         --project-path <project>``; capture stdout
      4. Poll marker every ``poll_interval_sec`` until appears (and is
         fresh) OR timeout OR Editor exits without a marker
      5. Classify: success / TIMEOUT / EARLY_EXIT / MARKER_INVALID /
         GEM_NOT_LOADED. Always tail the engine's Editor.log + write
         captured output to ``log_to`` for failure post-mortem.
      6. Always send terminate() so we never leave a zombie Editor.

    The smoke script is responsible for ``os._exit(0)``; we don't rely
    on Editor's clean shutdown chain.
    """
    project_root = Path(project_root)
    exe = Path(editor_exe) if editor_exe else _resolve_editor_exe(build_dir, profile)
    smoke = (
        Path(smoke_script_override)
        if smoke_script_override is not None
        else project_root.joinpath(*SMOKE_SCRIPT_RELATIVE_PATH)
    )
    marker_path = (
        Path(marker_path_override)
        if marker_path_override is not None
        else project_root.joinpath(*MARKER_RELATIVE_PATH)
    )
    engine_log_path = project_root / "user" / "log" / "Editor.log"

    started = time.monotonic()

    # Pre-flight: missing artifacts get clear, early returns.
    if not exe.exists():
        captured = f"[maf] Editor executable not found: {exe}"
        full_log_path = _maybe_write_full_log(log_to, task_id, captured)
        return EditorSmokeResult(
            ok=False, timed_out=False, marker=None,
            failure_reason=FAILURE_REASON_EXE_MISSING,
            elapsed_sec=time.monotonic() - started,
            log_path=full_log_path, pid=None,
            cmd=(str(exe),), captured_output=captured,
            exit_code=None,
        )
    if not smoke.exists():
        captured = f"[maf] Smoke script not found: {smoke}"
        full_log_path = _maybe_write_full_log(log_to, task_id, captured)
        return EditorSmokeResult(
            ok=False, timed_out=False, marker=None,
            failure_reason=FAILURE_REASON_SMOKE_MISSING,
            elapsed_sec=time.monotonic() - started,
            log_path=full_log_path, pid=None,
            cmd=(str(exe),), captured_output=captured,
            exit_code=None,
        )

    # Wipe any stale marker so we know any new one came from this run.
    try:
        marker_path.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        # Disk weirdness — proceed anyway; the started_at fresh-check is
        # the second line of defense.
        pass

    pre_run_ts = _utcnow_iso()
    engine_log_initial_size = (
        engine_log_path.stat().st_size if engine_log_path.exists() else 0
    )

    cmd: list[str] = [
        str(exe),
        "-BatchMode",
        "-NullRenderer",
        "-autotest_mode",
        "-skipWelcomeScreenDialog",
        "-rhi=null",
        "--runpython", str(smoke),
        "--project-path", str(project_root),
    ]
    cmd.extend(str(a) for a in extra_args)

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

    # Drain stdout in a thread so the OS pipe buffer never fills (which
    # would block Editor on write — symptom looks like a hang).
    captured_lines: list[str] = []
    capture_lock = threading.Lock()

    def _drain_stdout() -> None:
        if proc.stdout is None:
            return
        for line in proc.stdout:
            with capture_lock:
                captured_lines.append(line)
            if len(captured_lines) > 5000:
                with capture_lock:
                    del captured_lines[:1000]

    drain_thread = threading.Thread(target=_drain_stdout, daemon=True)
    drain_thread.start()

    marker_data: Optional[dict] = None
    marker_error: Optional[str] = None
    timed_out = False
    early_exit = False
    deadline = time.monotonic() + timeout_sec

    try:
        while True:
            data, err = _read_marker(marker_path)
            if data is not None and _is_fresh_marker(data, pre_run_ts):
                marker_data = data
                break
            if err is not None:
                marker_error = err
                # Stop polling — it's not parsing JSON; another wait won't
                # help. Verifier classifies as MARKER_INVALID.
                break

            if proc.poll() is not None:
                # Process exited. Last chance: marker may have appeared
                # right before exit and we missed it on this poll cycle.
                data, err = _read_marker(marker_path)
                if data is not None and _is_fresh_marker(data, pre_run_ts):
                    marker_data = data
                else:
                    early_exit = True
                break

            if time.monotonic() >= deadline:
                timed_out = True
                break

            time.sleep(poll_interval_sec)
    finally:
        _terminate_proc(proc)
        drain_thread.join(timeout=2.0)

    elapsed = time.monotonic() - started
    exit_code = proc.poll()
    with capture_lock:
        captured_text = "".join(captured_lines)
    log_excerpt = _tail_log(engine_log_path, engine_log_initial_size, max_lines=200)

    # Classify
    failure_reason: Optional[str] = None
    if marker_error is not None:
        failure_reason = FAILURE_REASON_MARKER_INVALID
    elif marker_data is not None:
        if not marker_data.get("ok", False):
            failure_reason = FAILURE_REASON_GEM_NOT_LOADED
    elif timed_out:
        failure_reason = FAILURE_REASON_TIMEOUT
    elif early_exit:
        failure_reason = FAILURE_REASON_EARLY_EXIT
    else:
        # Should be impossible (loop only exits on one of the above) but
        # guard so `ok=True` is never accidental.
        failure_reason = FAILURE_REASON_EARLY_EXIT

    ok = failure_reason is None

    full_log_content = captured_text + "\n--- Editor.log tail ---\n" + log_excerpt
    if marker_error is not None:
        full_log_content += f"\n--- marker parse error ---\n{marker_error}\n"
    if marker_data is not None:
        full_log_content += "\n--- marker ---\n" + json.dumps(marker_data, indent=2, ensure_ascii=False) + "\n"
    full_log_path = _maybe_write_full_log(log_to, task_id, full_log_content)

    return EditorSmokeResult(
        ok=ok,
        timed_out=timed_out,
        marker=marker_data,
        failure_reason=failure_reason,
        elapsed_sec=elapsed,
        log_path=full_log_path,
        pid=pid,
        cmd=tuple(cmd),
        captured_output=captured_text,
        log_excerpt=log_excerpt,
        exit_code=exit_code,
    )


def summarize_for_prompt(result: EditorSmokeResult) -> str:
    """Compact text summary of an EditorSmokeResult for verifier prompts."""
    if result.ok:
        status = "STARTED"
    else:
        status = result.failure_reason or "FAILED"
    head = (
        f"[editor_boot] {status}  elapsed={result.elapsed_sec:.1f}s  "
        f"pid={result.pid}  exit={result.exit_code}"
    )
    lines: list[str] = [head]
    if result.marker is not None:
        m = result.marker
        lines.append(
            f"  marker: ok={m.get('ok')} gem_loaded={m.get('gem_loaded')} "
            f"tool_count={m.get('tool_count')} errors={m.get('errors')}"
        )
    if result.log_path:
        lines.append(f"full log: {result.log_path}")
    if result.log_excerpt:
        lines.append("--- Editor.log tail ---")
        # Cap log excerpt for prompt usage — the full version is in log_path.
        excerpt_lines = result.log_excerpt.splitlines()
        lines.append("\n".join(excerpt_lines[-40:]))
    return "\n".join(lines)
