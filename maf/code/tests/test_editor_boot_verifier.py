"""Tests for ``EditorBootVerifier`` (deterministic Editor smoke verifier).

We monkeypatch ``run_editor_smoke`` and ``parse_editor_log`` so unit
tests stay fully offline. A real Editor boot integration test lives in
M4 (manual live smoke), not here.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import IssueSeverity, ProjectStateStore, VerifyKind
from xxproject_maf.tools.editor import (
    EditorLogEntry,
    EditorLogReport,
    EditorSmokeResult,
)
from xxproject_maf.verifiers import EditorBootVerifier, VerifyContext


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _seed_task() -> str:
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("F")
    return s.add_task(f.id, title="boot smoke").id


def _fake_smoke(
    *,
    ok: bool = True,
    failure_reason: str | None = None,
    timed_out: bool = False,
    marker: dict | None = None,
    pid: int | None = 1234,
    exit_code: int | None = 0,
    captured_output: str = "",
    log_path: Path | None = None,
) -> EditorSmokeResult:
    if ok and marker is None:
        # Sensible default for the "all good" case.
        marker = {
            "ok": True, "gem_loaded": True, "tool_count": 12, "errors": [],
            "started_at": "2026-05-03T13:00:00.000Z",
            "completed_at": "2026-05-03T13:00:00.500Z",
        }
    return EditorSmokeResult(
        ok=ok,
        timed_out=timed_out,
        marker=marker,
        failure_reason=failure_reason,
        elapsed_sec=2.5,
        log_path=log_path,
        pid=pid,
        cmd=("Editor.exe", "-BatchMode", "--runpython", "smoke.py"),
        captured_output=captured_output,
        log_excerpt="",
        exit_code=exit_code,
    )


def _fake_log(*, errors=(), warnings=(), asserts=(), fatals=()) -> EditorLogReport:
    def mk(level: str, msg: str) -> EditorLogEntry:
        return EditorLogEntry(level=level, raw=f"<00:00:01> [{level}] - {msg}")
    return EditorLogReport(
        errors=tuple(mk("Error", m) for m in errors),
        warnings=tuple(mk("Warning", m) for m in warnings),
        asserts=tuple(mk("Assert", m) for m in asserts),
        fatals=tuple(mk("Fatal", m) for m in fatals),
    )


def _patch(monkeypatch, *, smoke: EditorSmokeResult, log_report: EditorLogReport) -> None:
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.run_editor_smoke",
        lambda **kw: smoke,
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.parse_editor_log",
        lambda *a, **kw: log_report,
    )


# --- happy path ---


def test_happy_path_records_ok_verify_run(monkeypatch):
    task_id = _seed_task()
    _patch(monkeypatch, smoke=_fake_smoke(), log_report=_fake_log())
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert out.kind is VerifyKind.EDITOR_BOOT
    assert out.errors == ()
    assert "STARTED" in out.summary


def test_happy_path_does_not_open_issues(monkeypatch):
    task_id = _seed_task()
    _patch(monkeypatch, smoke=_fake_smoke(), log_report=_fake_log())
    EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    s = ProjectStateStore(_paths.MEMORY_FILE)
    assert len(s.load().issues) == 0


# --- failure reason mapping ---


def test_exe_missing_opens_critical_issue(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="EXE_MISSING", pid=None, marker=None)
    _patch(monkeypatch, smoke=smoke, log_report=_fake_log())
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "EXE_MISSING" in out.summary
    s = ProjectStateStore(_paths.MEMORY_FILE)
    issues = s.load().issues
    assert len(issues) == 1
    assert issues[0].severity is IssueSeverity.CRITICAL
    assert "Editor.exe not found" in issues[0].summary


def test_smoke_missing_opens_critical_issue(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="SMOKE_MISSING", pid=None, marker=None)
    _patch(monkeypatch, smoke=smoke, log_report=_fake_log())
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    s = ProjectStateStore(_paths.MEMORY_FILE)
    issues = s.load().issues
    assert any(i.severity is IssueSeverity.CRITICAL for i in issues)
    assert any("editor_boot_smoke.py" in i.summary for i in issues)


def test_timeout_records_fail_with_timeout_reason(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="TIMEOUT", timed_out=True, marker=None)
    _patch(monkeypatch, smoke=smoke, log_report=_fake_log())
    out = EditorBootVerifier(timeout_sec=120).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "TIMEOUT" in out.summary
    assert any("120s" in e for e in out.errors)


def test_marker_invalid_records_fail(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="MARKER_INVALID", marker=None)
    _patch(monkeypatch, smoke=smoke, log_report=_fake_log())
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "MARKER_INVALID" in out.summary
    assert any("smoke script bug" in e for e in out.errors)


def test_gem_not_loaded_includes_marker_errors_in_outcome(monkeypatch):
    task_id = _seed_task()
    marker = {
        "ok": False, "gem_loaded": False, "tool_count": 0,
        "errors": ["gem probe: ImportError: no module xxproject_mcp.tools.entity"],
        "started_at": "now", "completed_at": "now",
    }
    smoke = _fake_smoke(ok=False, failure_reason="GEM_NOT_LOADED", marker=marker)
    _patch(monkeypatch, smoke=smoke, log_report=_fake_log())
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "GEM_NOT_LOADED" in out.summary
    # Marker errors should be surfaced in errors list.
    assert any("ImportError" in e for e in out.errors)


def test_early_exit_opens_critical_issue(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="EARLY_EXIT", marker=None, exit_code=1)
    _patch(monkeypatch, smoke=smoke, log_report=_fake_log())
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    s = ProjectStateStore(_paths.MEMORY_FILE)
    issues = s.load().issues
    assert any(i.severity is IssueSeverity.CRITICAL for i in issues)
    assert any("crash before project Python init" in i.summary for i in issues)


# --- log report integration ---


def test_log_errors_contribute_to_outcome_errors_on_fail(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="EARLY_EXIT", marker=None)
    _patch(monkeypatch, smoke=smoke,
           log_report=_fake_log(errors=("module reflect failed", "asset not found")))
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    # Both the primary reason AND the log-tail errors should appear.
    joined = "\n".join(out.errors)
    assert "EARLY_EXIT" in joined or "Editor exited" in joined
    assert "module reflect failed" in joined
    assert "asset not found" in joined


def test_log_fatal_promoted_to_critical_issue(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="EARLY_EXIT", marker=None)
    _patch(monkeypatch, smoke=smoke,
           log_report=_fake_log(fatals=("main thread crashed",)))
    EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    s = ProjectStateStore(_paths.MEMORY_FILE)
    issues = s.load().issues
    assert any(
        i.severity is IssueSeverity.CRITICAL and "main thread crashed" in i.summary
        for i in issues
    )


def test_log_errors_dont_count_when_smoke_ok(monkeypatch):
    """If the marker says ok=True, log-level Error lines are noise — they
    do NOT flip the verifier to fail, and we don't open issues for them."""
    task_id = _seed_task()
    _patch(monkeypatch, smoke=_fake_smoke(),
           log_report=_fake_log(errors=("benign warning miscategorized",)))
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    s = ProjectStateStore(_paths.MEMORY_FILE)
    assert len(s.load().issues) == 0


# --- max_issue_count cap ---


def test_max_issue_count_caps_open_issues(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="EARLY_EXIT", marker=None)
    _patch(monkeypatch, smoke=smoke,
           log_report=_fake_log(errors=("e1", "e2", "e3", "e4", "e5", "e6", "e7")))
    EditorBootVerifier(max_issue_count=4).verify(VerifyContext(task_id=task_id))
    s = ProjectStateStore(_paths.MEMORY_FILE)
    # 4 total: 1 primary + 3 log lines
    assert len(s.load().issues) == 4


def test_open_issues_on_failure_false_skips_issue_creation(monkeypatch):
    task_id = _seed_task()
    smoke = _fake_smoke(ok=False, failure_reason="EARLY_EXIT", marker=None)
    _patch(monkeypatch, smoke=smoke,
           log_report=_fake_log(fatals=("main thread crashed",)))
    EditorBootVerifier().verify(
        VerifyContext(task_id=task_id, open_issues_on_failure=False)
    )
    s = ProjectStateStore(_paths.MEMORY_FILE)
    assert len(s.load().issues) == 0


# --- error trimming ---


def test_errors_are_trimmed_to_10_with_more_marker(monkeypatch):
    task_id = _seed_task()
    _patch(monkeypatch, smoke=_fake_smoke(ok=False, failure_reason="EARLY_EXIT", marker=None),
           log_report=_fake_log(errors=tuple(f"e{i}" for i in range(15))))
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert len(out.errors) == 10
    assert "more" in out.errors[-1]


# --- KIND ---


def test_kind_is_editor_boot():
    assert EditorBootVerifier.KIND is VerifyKind.EDITOR_BOOT
    assert EditorBootVerifier().KIND is VerifyKind.EDITOR_BOOT
