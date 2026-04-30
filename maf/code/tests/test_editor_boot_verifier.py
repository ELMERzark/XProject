"""Tests for EditorBootVerifier (deterministic Editor headless boot verifier).

We monkeypatch ``start_editor`` and ``parse_editor_log`` so unit tests stay
fully offline. A real Editor boot integration test lives in test_editor.py
under the ``integration`` mark.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import IssueSeverity, ProjectStateStore, VerifyKind
from xxproject_maf.tools.editor import EditorLogEntry, EditorLogReport, EditorRunResult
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


def _fake_run(
    *,
    started_ok: bool = True,
    timed_out: bool = False,
    fatal_detected: bool = False,
    pid: int | None = 1234,
    captured_output: str = "",
    log_path: Path | None = None,
) -> EditorRunResult:
    return EditorRunResult(
        started_ok=started_ok,
        timed_out=timed_out,
        fatal_detected=fatal_detected,
        elapsed_sec=2.5,
        log_path=log_path,
        pid=pid,
        cmd=("Editor.exe", "--server"),
        captured_output=captured_output,
        log_excerpt="",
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


def _patch(monkeypatch: pytest.MonkeyPatch, *, run_result: EditorRunResult, log_report: EditorLogReport) -> None:
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.start_editor",
        lambda **kw: run_result,
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.parse_editor_log",
        lambda *a, **kw: log_report,
    )


# --- happy path ---


def test_boot_started_clean_log(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(monkeypatch, run_result=_fake_run(), log_report=_fake_log())
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert out.kind is VerifyKind.EDITOR_BOOT
    assert out.errors == ()
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert any(r.id == out.verify_run_id and r.ok for r in state.verify_runs)
    assert [i for i in state.issues if i.open] == []


# --- log-only noise (default permissive) ---


def test_started_ok_with_log_errors_default_passes(monkeypatch: pytest.MonkeyPatch):
    """Default ``fail_on_log_errors=False`` keeps ok=True even with log errors."""
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(),
        log_report=_fake_log(errors=("e1", "e2"), asserts=("a1",)),
    )
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    # Errors still surface in the outcome so a supervisor can see them.
    assert any("e1" in e or "Error" in e for e in out.errors)
    # No issues opened on a "passing" run.
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert [i for i in state.issues if i.open] == []


def test_started_ok_with_log_errors_strict_fails(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(),
        log_report=_fake_log(errors=("e1",), asserts=("a1",)),
    )
    out = EditorBootVerifier(fail_on_log_errors=True).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "LOG_ERRORS" in out.summary
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    # 1 error + 1 assert -> 2 issues
    assert len(issues) == 2


# --- fatal path ---


def test_fatal_marker_in_run_result_fails(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(started_ok=False, fatal_detected=True),
        log_report=_fake_log(),
    )
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "FATAL" in out.summary


def test_fatal_in_log_fails_even_when_run_says_ok(monkeypatch: pytest.MonkeyPatch):
    """A fatal log line beats started_ok=True (the engine printed a fatal late)."""
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(started_ok=True),
        log_report=_fake_log(fatals=("crash in module Foo",)),
    )
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "FATAL" in out.summary
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    crit = [i for i in state.issues if i.open and i.severity is IssueSeverity.CRITICAL]
    assert len(crit) == 1
    assert "crash in module Foo" in crit[0].summary


# --- timeout path ---


def test_timeout_fails_and_opens_issue(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(started_ok=False, timed_out=True),
        log_report=_fake_log(),
    )
    out = EditorBootVerifier(timeout_sec=120).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "TIMEOUT" in out.summary
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    assert len(issues) == 1
    assert "120s" in issues[0].summary


# --- exe missing path ---


def test_exe_missing_returns_clean_failure(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(
            started_ok=False,
            pid=None,
            captured_output="[maf] Editor executable not found: G:/build/bin/profile/Editor.exe",
        ),
        log_report=_fake_log(),
    )
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "EXE_MISSING" in out.summary
    assert any("not found" in e.lower() for e in out.errors)
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    # Exe-missing always opens exactly ONE critical issue (pointer to BuildVerifier),
    # and no log-derived issues even if log report had stuff.
    assert len(issues) == 1
    assert issues[0].severity is IssueSeverity.CRITICAL


def test_exe_missing_skips_log_issues(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(
            started_ok=False,
            pid=None,
            captured_output="[maf] Editor executable not found: ...",
        ),
        log_report=_fake_log(errors=("e1",), fatals=("f1",)),
    )
    EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    # Exactly the EXE_MISSING issue, none of the log-derived ones.
    assert len([i for i in state.issues if i.open]) == 1


# --- max_issue_count ---


def test_max_issue_count_caps(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(started_ok=False, fatal_detected=True),
        log_report=_fake_log(
            errors=tuple(f"e{i}" for i in range(8)),
            asserts=tuple(f"a{i}" for i in range(4)),
            fatals=tuple(f"f{i}" for i in range(3)),
        ),
    )
    EditorBootVerifier(max_issue_count=4).verify(VerifyContext(task_id=task_id))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    assert len(issues) == 4
    # Fatals come first; check at least the first issue is critical.
    assert issues[0].severity is IssueSeverity.CRITICAL


def test_open_issues_disabled_by_ctx(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(started_ok=False, fatal_detected=True),
        log_report=_fake_log(fatals=("f1",), errors=("e1",)),
    )
    EditorBootVerifier().verify(
        VerifyContext(task_id=task_id, open_issues_on_failure=False)
    )
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert [i for i in state.issues if i.open] == []


# --- trim ---


def test_errors_trimmed_above_10(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(),
        log_report=_fake_log(errors=tuple(f"err{i}" for i in range(20))),
    )
    out = EditorBootVerifier(fail_on_log_errors=False).verify(VerifyContext(task_id=task_id))
    assert len(out.errors) == 10
    assert "more" in out.errors[-1]


# --- artifacts_dir ---


def test_artifacts_dir_recorded(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    task_id = _seed_task()
    log_dir = tmp_path / "reports" / "editor_boot" / task_id / "20260430T140000Z"
    log_dir.mkdir(parents=True)
    log_path = log_dir / "full.log"
    log_path.write_text("(log)\n", encoding="utf-8")
    _patch(
        monkeypatch,
        run_result=_fake_run(log_path=log_path),
        log_report=_fake_log(),
    )
    out = EditorBootVerifier().verify(VerifyContext(task_id=task_id))
    assert out.artifacts_dir is not None
    assert Path(out.artifacts_dir).resolve() == log_dir.resolve()


# --- KIND consistency ---


def test_editor_boot_verifier_kind_attribute_consistent():
    assert EditorBootVerifier.KIND is VerifyKind.EDITOR_BOOT
    assert EditorBootVerifier().KIND is VerifyKind.EDITOR_BOOT


# --- compute_ok unit (table-style) ---


@pytest.mark.parametrize(
    "started_ok,timed_out,fatal,pid,captured,log_fatals,strict_log,expected_ok,expected_reason",
    [
        # Happy
        (True,  False, False, 123, "", 0, False, True,  "STARTED"),
        # Fatal in run
        (False, False, True,  123, "", 0, False, False, "FATAL"),
        # Fatal in log (engine printed fatal late even though started_ok=True)
        (True,  False, False, 123, "", 1, False, False, "FATAL"),
        # Timeout (no fatal, no ready)
        (False, True,  False, 123, "", 0, False, False, "TIMEOUT"),
        # Exe missing
        (False, False, False, None, "Editor executable not found: ...", 0, False, False, "EXE_MISSING"),
        # Generic failure
        (False, False, False, 123, "", 0, False, False, "FAILED"),
        # Strict log mode
        (True,  False, False, 123, "", 0, True,  True,  "STARTED"),    # no log errors
    ],
)
def test_compute_ok_table(
    monkeypatch: pytest.MonkeyPatch,
    started_ok, timed_out, fatal, pid, captured, log_fatals, strict_log,
    expected_ok, expected_reason,
):
    task_id = _seed_task()
    _patch(
        monkeypatch,
        run_result=_fake_run(
            started_ok=started_ok, timed_out=timed_out, fatal_detected=fatal,
            pid=pid, captured_output=captured,
        ),
        log_report=_fake_log(fatals=tuple(f"f{i}" for i in range(log_fatals))),
    )
    out = EditorBootVerifier(fail_on_log_errors=strict_log).verify(VerifyContext(task_id=task_id))
    assert out.ok is expected_ok
    assert expected_reason in out.summary
