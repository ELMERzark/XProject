"""Tests for ``tools.editor`` — log parser + boot smoke wrapper.

Real Editor boot is integration-class (slow, requires built engine).
Unit tests here cover:
  - ``parse_editor_log`` against synthetic Editor.log content
  - ``run_editor_smoke``'s pre-flight branches (missing exe / smoke script)
  - Marker freshness gate, marker classification (ok / GEM_NOT_LOADED /
    MARKER_INVALID), TIMEOUT, EARLY_EXIT — all driven by a fake "Editor"
    process implemented as a small Python script we Popen.
  - Sync invariants: marker / smoke-script relative paths must match the
    Editor-side ``editor_boot_smoke.py``.
  - ``summarize_for_prompt`` formatting
"""
from __future__ import annotations

import json
import sys
import textwrap
import time
from pathlib import Path
from typing import Optional

import pytest

from xxproject_maf.tools.editor import (
    EditorSmokeResult,
    FAILURE_REASON_EARLY_EXIT,
    FAILURE_REASON_EXE_MISSING,
    FAILURE_REASON_GEM_NOT_LOADED,
    FAILURE_REASON_MARKER_INVALID,
    FAILURE_REASON_SMOKE_MISSING,
    FAILURE_REASON_TIMEOUT,
    MARKER_RELATIVE_PATH,
    SMOKE_SCRIPT_RELATIVE_PATH,
    parse_editor_log,
    run_editor_smoke,
    summarize_for_prompt,
)


# --- parse_editor_log ---


def test_parse_log_buckets_levels(tmp_path: Path) -> None:
    log = tmp_path / "Editor.log"
    log.write_text(
        "<14:23:01> [Error] (X) - failed to load\n"
        "<14:23:02> [Warning] (Y) - kinda fishy\n"
        "<14:23:03> [Assert] - assertion failed at foo.cpp:10\n"
        "<14:23:04> [Critical] - crit\n"
        "<14:23:05> [Trace] - chatty\n",
        encoding="utf-8",
    )
    rep = parse_editor_log(log)
    assert len(rep.errors) == 2          # Error + Critical
    assert len(rep.warnings) == 1
    assert len(rep.asserts) == 1
    assert len(rep.fatals) == 0
    assert not rep.has_fatal


def test_parse_log_picks_up_fatal_markers(tmp_path: Path) -> None:
    log = tmp_path / "Editor.log"
    log.write_text(
        "<14:00:01> normal line\n"
        "<14:00:02> [Fatal] crash at startup\n"
        "<14:00:03> Editor crashed: stack overflow\n"
        "<14:00:04> Encountered an unhandled exception\n",
        encoding="utf-8",
    )
    rep = parse_editor_log(log)
    assert len(rep.fatals) == 3
    assert rep.has_fatal


def test_parse_log_returns_empty_for_missing_file(tmp_path: Path) -> None:
    rep = parse_editor_log(tmp_path / "absent.log")
    assert rep.errors == ()
    assert rep.warnings == ()
    assert rep.asserts == ()
    assert rep.fatals == ()


def test_parse_log_since_byte_skips_old_content(tmp_path: Path) -> None:
    log = tmp_path / "Editor.log"
    initial = "<14:00:00> [Error] old error\n"
    log.write_text(initial, encoding="utf-8")
    offset = len(initial.encode("utf-8"))
    with open(log, "a", encoding="utf-8") as fh:
        fh.write("<14:01:00> [Error] new error\n")
    rep = parse_editor_log(log, since_byte=offset)
    assert len(rep.errors) == 1
    assert "new error" in rep.errors[0].raw


# --- sync invariants ---


def test_marker_relative_path_matches_smoke_script() -> None:
    """The MAF-side constant MUST match what the Editor-side smoke script
    writes. Cross-process import isn't possible, so we read the smoke
    script source and look for the literal default path tuple."""
    smoke = Path(__file__).resolve().parents[3].joinpath(*SMOKE_SCRIPT_RELATIVE_PATH)
    assert smoke.is_file(), f"smoke script not found at {smoke}"
    src = smoke.read_text(encoding="utf-8")
    expected_filename = MARKER_RELATIVE_PATH[-1]
    assert expected_filename in src, (
        f"marker filename {expected_filename!r} not found in smoke script — "
        "MAF/Editor sides diverged"
    )


def test_smoke_script_exists_at_documented_path() -> None:
    smoke = Path(__file__).resolve().parents[3].joinpath(*SMOKE_SCRIPT_RELATIVE_PATH)
    assert smoke.is_file()


# --- run_editor_smoke pre-flight branches ---


def test_run_returns_exe_missing_when_no_editor(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder\n", encoding="utf-8"
    )
    r = run_editor_smoke(
        build_dir=tmp_path / "absent_build",
        project_root=project,
        timeout_sec=5,
    )
    assert r.ok is False
    assert r.failure_reason == FAILURE_REASON_EXE_MISSING
    assert r.pid is None
    assert r.marker is None


def test_run_returns_smoke_missing_when_no_script(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    fake_build = tmp_path / "build"
    (fake_build / "bin" / "profile").mkdir(parents=True)
    (fake_build / "bin" / "profile" / "Editor.exe").write_text("not a real exe", encoding="utf-8")
    r = run_editor_smoke(
        build_dir=fake_build,
        project_root=project,
        timeout_sec=5,
    )
    assert r.ok is False
    assert r.failure_reason == FAILURE_REASON_SMOKE_MISSING


# --- end-to-end with a fake Editor (a Python script we Popen) ---


def _write_fake_editor(path: Path, body: str) -> None:
    """Create a small Python script we'll Popen as if it were Editor.exe.
    The body has access to ``sys`` / ``os`` / ``json`` / ``time`` and is
    expected to write the marker file (or not) per the test's intent."""
    full = textwrap.dedent("""
        import json
        import os
        import sys
        import time
    """) + textwrap.dedent(body)
    path.write_text(full, encoding="utf-8")


def _setup_project(tmp_path: Path, editor_body: str) -> tuple[Path, Path, Path]:
    """Build a fake-project tree:
        proj/
          Editor/Scripts/xxproject_mcp/editor_boot_smoke.py    (existence-only)
          build/bin/profile/Editor.exe                          (the fake)
        Returns (project, build_dir, marker_path)
    """
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder for sync-test\n# default_marker_path xxproject_editor_boot_smoke.marker.json\n",
        encoding="utf-8",
    )
    build_dir = project / "build"
    bin_dir = build_dir / "bin" / "profile"
    bin_dir.mkdir(parents=True)
    fake_editor = bin_dir / "Editor.exe"
    _write_fake_editor(fake_editor, editor_body)

    # On Windows we Popen the .exe; substitute python interpreter via a
    # batch-style approach: we use editor_exe= override pointing at sys.executable
    # and pass the fake script via extra_args. Rebuild: we need the verifier
    # to actually run the fake. Approach below: ignore "Editor.exe" stub and
    # instead make editor_exe = python interpreter in the test caller.
    marker_path = project.joinpath(*MARKER_RELATIVE_PATH)
    return project, build_dir, marker_path


def _run_with_fake_python_editor(
    *,
    project: Path,
    body: str,
    timeout_sec: int = 10,
) -> EditorSmokeResult:
    """Run with sys.executable as the "editor" and a temp script as its arg.

    We can't actually invoke the placeholder Editor.exe (it's not a real
    binary), so we override editor_exe to sys.executable and append the
    fake script as an extra_arg. Everything after positional args lands
    in sys.argv inside the fake; it can read its own sys.argv[1] to get
    the marker path or whatever the test needs.
    """
    fake_script = project / "fake_editor_body.py"
    full = textwrap.dedent("""
        import json
        import os
        import sys
        import time
    """) + textwrap.dedent(body)
    fake_script.write_text(full, encoding="utf-8")

    # Use python as the "editor" — the real run_editor_smoke command-line
    # flags will end up as sys.argv to python; harmless. Append our script
    # path; python will execute it. (Python ignores unknown -X-style args
    # only after argparse... actually python DOES error on unknown flags
    # like -BatchMode. So we use python -c to inline a wrapper that ignores
    # the flags.)
    wrapper = project / "fake_editor_wrapper.py"
    wrapper.write_text(
        "import sys, runpy\n"
        # Find the script name in sys.argv (it's our extra_arg, last entry)
        f"runpy.run_path(r'{fake_script}', run_name='__main__')\n",
        encoding="utf-8",
    )

    # We override editor_exe with sys.executable and pass --our-script via
    # extra_args. But the cmd line built by run_editor_smoke front-loads
    # -BatchMode etc. before our extra_args. Python will reject -BatchMode.
    # Workaround: write a python -c launcher? Simpler: override editor_exe
    # with a small batch file that ignores all args and runs our script.
    if sys.platform == "win32":
        launcher = project / "launcher.bat"
        launcher.write_text(
            f'@echo off\r\n"{sys.executable}" "{fake_script}"\r\n',
            encoding="ascii",
        )
        editor_exe = launcher
    else:
        launcher = project / "launcher.sh"
        launcher.write_text(
            f'#!/bin/sh\n"{sys.executable}" "{fake_script}"\n',
            encoding="ascii",
        )
        launcher.chmod(0o755)
        editor_exe = launcher

    return run_editor_smoke(
        build_dir=project / "build",    # unused since we override editor_exe
        project_root=project,
        timeout_sec=timeout_sec,
        editor_exe=editor_exe,
        poll_interval_sec=0.05,
    )


def test_run_returns_ok_when_marker_says_ok(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder\n# xxproject_editor_boot_smoke.marker.json\n",
        encoding="utf-8",
    )
    marker = project.joinpath(*MARKER_RELATIVE_PATH)
    body = f"""
        marker_path = r{str(marker)!r}
        os.makedirs(os.path.dirname(marker_path), exist_ok=True)
        from datetime import datetime, timezone
        ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        # Sleep briefly so started_at is strictly after pre_run_ts.
        time.sleep(0.02)
        ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        data = dict(
            version=1, marker_format='editor_boot_smoke/v1',
            started_at=ts, completed_at=ts,
            ok=True, gem_loaded=True, tool_count=12, errors=[],
            editor_pid=os.getpid(), python_executable=sys.executable,
        )
        with open(marker_path, 'w', encoding='utf-8') as fh:
            json.dump(data, fh)
        os._exit(0)
    """
    r = _run_with_fake_python_editor(project=project, body=body, timeout_sec=10)
    assert r.ok is True, f"failure_reason={r.failure_reason} captured={r.captured_output[:300]}"
    assert r.failure_reason is None
    assert r.marker is not None
    assert r.marker["tool_count"] == 12
    assert r.timed_out is False


def test_run_returns_gem_not_loaded_when_marker_ok_false(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder\n# xxproject_editor_boot_smoke.marker.json\n", encoding="utf-8")
    marker = project.joinpath(*MARKER_RELATIVE_PATH)
    body = f"""
        marker_path = r{str(marker)!r}
        os.makedirs(os.path.dirname(marker_path), exist_ok=True)
        from datetime import datetime, timezone
        time.sleep(0.02)
        ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        data = dict(
            version=1, marker_format='editor_boot_smoke/v1',
            started_at=ts, completed_at=ts,
            ok=False, gem_loaded=False, tool_count=0,
            errors=['gem probe: ImportError: no module xxproject_mcp.tools.entity'],
            editor_pid=os.getpid(), python_executable=sys.executable,
        )
        with open(marker_path, 'w', encoding='utf-8') as fh:
            json.dump(data, fh)
        os._exit(0)
    """
    r = _run_with_fake_python_editor(project=project, body=body, timeout_sec=10)
    assert r.ok is False
    assert r.failure_reason == FAILURE_REASON_GEM_NOT_LOADED
    assert r.marker is not None
    assert r.marker["ok"] is False


def test_run_returns_marker_invalid_when_json_corrupt(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder\n# xxproject_editor_boot_smoke.marker.json\n", encoding="utf-8")
    marker = project.joinpath(*MARKER_RELATIVE_PATH)
    body = f"""
        marker_path = r{str(marker)!r}
        os.makedirs(os.path.dirname(marker_path), exist_ok=True)
        with open(marker_path, 'w', encoding='utf-8') as fh:
            fh.write('this is not json {{')
        os._exit(0)
    """
    r = _run_with_fake_python_editor(project=project, body=body, timeout_sec=10)
    assert r.ok is False
    assert r.failure_reason == FAILURE_REASON_MARKER_INVALID
    assert r.marker is None


def test_run_returns_early_exit_when_no_marker_written(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder\n# xxproject_editor_boot_smoke.marker.json\n", encoding="utf-8")
    body = """
        # Just exit without writing a marker — simulates Editor crash before
        # reaching the project's Python init.
        os._exit(1)
    """
    r = _run_with_fake_python_editor(project=project, body=body, timeout_sec=10)
    assert r.ok is False
    assert r.failure_reason == FAILURE_REASON_EARLY_EXIT
    assert r.marker is None
    # Exit code may be 1 or None depending on timing; just don't assert.


def test_run_returns_timeout_when_marker_never_written(tmp_path: Path) -> None:
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder\n# xxproject_editor_boot_smoke.marker.json\n", encoding="utf-8")
    body = """
        # Hang forever — verifier should hit timeout and kill us.
        time.sleep(60)
    """
    r = _run_with_fake_python_editor(project=project, body=body, timeout_sec=2)
    assert r.ok is False
    assert r.failure_reason == FAILURE_REASON_TIMEOUT
    assert r.timed_out is True
    assert r.marker is None


def test_run_skips_stale_marker_from_previous_run(tmp_path: Path) -> None:
    """A pre-existing marker with a started_at BEFORE this run's pre_run_ts
    must NOT be classified as success — it's leftover from a prior run.

    We pre-create a stale marker, then run a fake editor that hangs (so
    only the stale marker is on disk). Verifier should TIMEOUT, not OK."""
    project = tmp_path / "proj"
    (project / "Editor" / "Scripts" / "xxproject_mcp").mkdir(parents=True)
    (project / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").write_text(
        "# placeholder\n# xxproject_editor_boot_smoke.marker.json\n", encoding="utf-8")
    marker = project.joinpath(*MARKER_RELATIVE_PATH)
    marker.parent.mkdir(parents=True, exist_ok=True)

    # Note: the verifier deletes the marker pre-launch, so we can't actually
    # leave one in place — the delete pre-launch is its own line of defense.
    # This test instead verifies the started_at gate by writing a NEW marker
    # but with a started_at way in the past.
    body = f"""
        marker_path = r{str(marker)!r}
        os.makedirs(os.path.dirname(marker_path), exist_ok=True)
        with open(marker_path, 'w', encoding='utf-8') as fh:
            json.dump(dict(
                version=1, marker_format='editor_boot_smoke/v1',
                started_at='2000-01-01T00:00:00.000Z',
                completed_at='2000-01-01T00:00:00.000Z',
                ok=True, gem_loaded=True, tool_count=99,
                errors=[], editor_pid=os.getpid(),
                python_executable=sys.executable,
            ), fh)
        # Now hang so the only marker visible is the past-dated one.
        time.sleep(60)
    """
    r = _run_with_fake_python_editor(project=project, body=body, timeout_sec=2)
    # Past-dated marker must not satisfy the freshness gate → TIMEOUT.
    assert r.ok is False
    assert r.failure_reason == FAILURE_REASON_TIMEOUT


# --- summarize_for_prompt ---


def test_summarize_includes_status_and_marker(tmp_path: Path) -> None:
    r = EditorSmokeResult(
        ok=True, timed_out=False,
        marker={"ok": True, "gem_loaded": True, "tool_count": 7, "errors": []},
        failure_reason=None,
        elapsed_sec=12.3,
        log_path=Path("nope"), pid=4242, cmd=("Editor.exe", "-foo"),
        captured_output="", log_excerpt="some log line",
        exit_code=0,
    )
    out = summarize_for_prompt(r)
    assert "STARTED" in out
    assert "tool_count=7" in out
    assert "elapsed=12.3s" in out


def test_summarize_includes_failure_reason_on_fail() -> None:
    r = EditorSmokeResult(
        ok=False, timed_out=True,
        marker=None, failure_reason="TIMEOUT",
        elapsed_sec=120.5,
        log_path=None, pid=4242, cmd=("Editor.exe",),
        captured_output="", log_excerpt="",
        exit_code=None,
    )
    out = summarize_for_prompt(r)
    assert "TIMEOUT" in out
    assert "elapsed=120.5s" in out
