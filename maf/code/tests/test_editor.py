"""Tests for tools.editor (log parser + start_editor wrapper).

Real Editor boot is integration-class (slow, requires built engine). Those
tests are gated behind the ``integration`` marker (default skip). Unit
tests here cover:
  - parse_editor_log against synthetic Editor.log content
  - start_editor's "executable missing" early-exit path
  - summarize_for_prompt formatting
"""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf.tools.editor import (
    EditorLogReport,
    EditorRunResult,
    parse_editor_log,
    start_editor,
    summarize_for_prompt,
)


# --- parse_editor_log ---


def test_parse_log_buckets_levels(tmp_path: Path):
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


def test_parse_log_detects_fatal_marker_independently(tmp_path: Path):
    log = tmp_path / "Editor.log"
    log.write_text(
        "<00:00:01> normal line\n"
        "<00:00:02> [Fatal] something went horribly wrong\n",
        encoding="utf-8",
    )
    rep = parse_editor_log(log)
    assert rep.has_fatal
    assert len(rep.fatals) == 1


def test_parse_log_handles_paren_style_levels(tmp_path: Path):
    log = tmp_path / "Editor.log"
    log.write_text(
        "<00:00:01> (Error) - oh no\n"
        "<00:00:02> (Warning) - yellow\n",
        encoding="utf-8",
    )
    rep = parse_editor_log(log)
    assert len(rep.errors) == 1
    assert len(rep.warnings) == 1


def test_parse_log_returns_empty_on_missing_file(tmp_path: Path):
    rep = parse_editor_log(tmp_path / "nope.log")
    assert rep == EditorLogReport((), (), (), ())


def test_parse_log_since_byte(tmp_path: Path):
    log = tmp_path / "Editor.log"
    log.write_text(
        "<00:00:01> [Error] old error\n"
        "<00:00:02> [Error] new error\n",
        encoding="utf-8",
    )
    # Skip past the first line.
    first_line_size = len("<00:00:01> [Error] old error\n".encode("utf-8"))
    rep = parse_editor_log(log, since_byte=first_line_size)
    assert len(rep.errors) == 1
    assert "new error" in rep.errors[0].raw


def test_parse_log_handles_chinese(tmp_path: Path):
    log = tmp_path / "Editor.log"
    log.write_text("<00:00:01> [Error] 找不到组件\n", encoding="utf-8")
    rep = parse_editor_log(log)
    assert len(rep.errors) == 1
    assert "找不到组件" in rep.errors[0].raw


# --- start_editor early-exit when exe missing ---


def test_start_editor_missing_executable_returns_clean_failure(tmp_path: Path):
    fake_build = tmp_path / "build_does_not_exist"
    fake_project = tmp_path / "project"
    fake_project.mkdir()
    r = start_editor(
        build_dir=fake_build,
        project_root=fake_project,
        timeout_sec=2,
    )
    assert r.started_ok is False
    assert r.timed_out is False
    assert r.fatal_detected is False
    assert r.pid is None
    assert "Editor executable not found" in r.captured_output


def test_start_editor_writes_full_log_when_log_to(tmp_path: Path):
    fake_build = tmp_path / "build"
    fake_project = tmp_path / "project"
    fake_project.mkdir()
    log_root = tmp_path / "reports" / "editor_boot"
    r = start_editor(
        build_dir=fake_build,
        project_root=fake_project,
        timeout_sec=2,
        log_to=log_root,
        task_id="T_ED",
    )
    assert r.log_path is not None
    assert r.log_path.exists()
    data = r.log_path.read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")


# --- summarize ---


def test_summarize_started_ok():
    r = EditorRunResult(
        started_ok=True, timed_out=False, fatal_detected=False,
        elapsed_sec=12.0, log_path=None, pid=1234,
        cmd=("Editor.exe",), captured_output="", log_excerpt="",
    )
    out = summarize_for_prompt(r)
    assert "STARTED" in out


def test_summarize_fatal():
    r = EditorRunResult(
        started_ok=False, timed_out=False, fatal_detected=True,
        elapsed_sec=3.0, log_path=None, pid=5,
        cmd=(), captured_output="", log_excerpt="boom",
    )
    out = summarize_for_prompt(r)
    assert "FATAL" in out
    assert "boom" in out


def test_summarize_timeout():
    r = EditorRunResult(
        started_ok=False, timed_out=True, fatal_detected=False,
        elapsed_sec=300.0, log_path=None, pid=5,
        cmd=(), captured_output="", log_excerpt="",
    )
    out = summarize_for_prompt(r)
    assert "TIMEOUT" in out


def test_summarize_exe_missing():
    r = EditorRunResult(
        started_ok=False, timed_out=False, fatal_detected=False,
        elapsed_sec=0.0, log_path=None, pid=None,
        cmd=(), captured_output="", log_excerpt="",
    )
    out = summarize_for_prompt(r)
    assert "EXE_MISSING" in out


# --- integration marker (real Editor boot, default-skip) ---


@pytest.mark.integration
def test_real_editor_headless_boot(tmp_path: Path):
    """Slow integration: boot the real Editor headless --server.

    Requires a built XXProject Editor under
    ``g:/AXX/O3DE/Projects/XXProject/build/windows/bin/profile/Editor.exe``.
    Skip the whole thing when that doesn't exist.
    """
    project = Path(r"g:\AXX\O3DE\Projects\XXProject")
    build = project / "build" / "windows"
    exe = build / "bin" / "profile" / "Editor.exe"
    if not exe.exists():
        pytest.skip(f"Editor.exe not built; expected at {exe}")
    r = start_editor(
        build_dir=build,
        project_root=project,
        timeout_sec=180,
        log_to=tmp_path / "reports",
        task_id="integration",
    )
    # We only assert the run produced *some* outcome — boot sometimes fails for
    # reasons unrelated to MAF (e.g. shader cache miss). The shape must be
    # valid regardless.
    assert isinstance(r.elapsed_sec, float)
    assert r.log_path is not None
