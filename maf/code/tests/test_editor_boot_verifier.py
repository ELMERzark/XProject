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


# --- cpp-gate (M3) ---


def _git_init_with_commit(tmp_path: Path):
    """Tiny helper: initialize a git repo at tmp_path with an initial
    commit so we can test diff-against-HEAD logic."""
    import subprocess
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=tmp_path, check=True)
    (tmp_path / "README").write_text("initial\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=tmp_path, check=True)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path,
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return head


def _git_commit_files(tmp_path: Path, *files_with_content) -> None:
    import subprocess
    for path, content in files_with_content:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "task commit"], cwd=tmp_path, check=True)


def test_cpp_gate_skips_when_no_boot_affecting_change(monkeypatch, tmp_path):
    task_id = _seed_task()
    baseline = _git_init_with_commit(tmp_path)
    # Add a level + a doc — neither affects boot.
    _git_commit_files(
        tmp_path,
        ("Levels/First/foo.prefab", "{}\n"),
        ("docs/notes.md", "stuff\n"),
    )
    # Verifier should short-circuit; we monkeypatch run_editor_smoke to
    # raise so any accidental call is loud.
    def _explode(**_):
        raise AssertionError("run_editor_smoke must NOT be invoked when cpp-gate skips")
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.run_editor_smoke", _explode
    )
    out = EditorBootVerifier().verify(VerifyContext(
        task_id=task_id, project_root=tmp_path, feature_baseline_ref=baseline,
    ))
    assert out.ok is True
    assert "SKIPPED" in out.summary
    assert "0 of 2" in out.summary


def test_cpp_gate_runs_when_cpp_changed(monkeypatch, tmp_path):
    task_id = _seed_task()
    baseline = _git_init_with_commit(tmp_path)
    _git_commit_files(
        tmp_path,
        ("Gem/Source/Foo.cpp", "// new code\n"),
    )
    smoke_called: list[bool] = []
    def _spy(**_):
        smoke_called.append(True)
        return _fake_smoke()
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.run_editor_smoke", _spy
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.parse_editor_log",
        lambda *a, **kw: _fake_log(),
    )
    out = EditorBootVerifier().verify(VerifyContext(
        task_id=task_id, project_root=tmp_path, feature_baseline_ref=baseline,
    ))
    assert smoke_called == [True]
    assert out.ok is True


def test_cpp_gate_runs_when_cmakelists_changed(monkeypatch, tmp_path):
    """CMakeLists.txt changes are treated as boot-affecting (broken
    AZ_DECLARE_MODULE_CLASS / dropped Activate hook in build files can
    silently break gem activation)."""
    task_id = _seed_task()
    baseline = _git_init_with_commit(tmp_path)
    _git_commit_files(
        tmp_path,
        ("Gem/CMakeLists.txt", "# updated\n"),
    )
    smoke_called: list[bool] = []
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.run_editor_smoke",
        lambda **_: (smoke_called.append(True), _fake_smoke())[1],
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.parse_editor_log",
        lambda *a, **kw: _fake_log(),
    )
    EditorBootVerifier().verify(VerifyContext(
        task_id=task_id, project_root=tmp_path, feature_baseline_ref=baseline,
    ))
    assert smoke_called == [True]


def test_cpp_gate_fails_open_when_baseline_is_unknown_ref(monkeypatch, tmp_path):
    """git diff against an unknown ref returns non-zero — verifier must
    fail open (run smoke) rather than silently skip a real regression."""
    task_id = _seed_task()
    _git_init_with_commit(tmp_path)
    smoke_called: list[bool] = []
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.run_editor_smoke",
        lambda **_: (smoke_called.append(True), _fake_smoke())[1],
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.parse_editor_log",
        lambda *a, **kw: _fake_log(),
    )
    EditorBootVerifier().verify(VerifyContext(
        task_id=task_id,
        project_root=tmp_path,
        feature_baseline_ref="0000000000000000000000000000000000000000",
    ))
    assert smoke_called == [True]


def test_cpp_gate_disabled_when_no_baseline_ref(monkeypatch, tmp_path):
    """When ``feature_baseline_ref`` is None (per-task callers, or non-git
    project_root), the gate is silent — verifier always runs smoke. Old
    per-task callers must keep working unchanged."""
    task_id = _seed_task()
    smoke_called: list[bool] = []
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.run_editor_smoke",
        lambda **_: (smoke_called.append(True), _fake_smoke())[1],
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.parse_editor_log",
        lambda *a, **kw: _fake_log(),
    )
    EditorBootVerifier().verify(VerifyContext(
        task_id=task_id, project_root=tmp_path, feature_baseline_ref=None,
    ))
    assert smoke_called == [True]


def test_cpp_gate_skip_records_verify_run(monkeypatch, tmp_path):
    """A skip must still create a verify_run record so the audit trail
    shows the smoke was considered."""
    task_id = _seed_task()
    baseline = _git_init_with_commit(tmp_path)
    _git_commit_files(tmp_path, ("Levels/foo.prefab", "{}\n"))
    monkeypatch.setattr(
        "xxproject_maf.verifiers.editor_boot_verifier.run_editor_smoke",
        lambda **_: (_ for _ in ()).throw(AssertionError("must not run")),
    )
    EditorBootVerifier().verify(VerifyContext(
        task_id=task_id, project_root=tmp_path, feature_baseline_ref=baseline,
    ))
    s = ProjectStateStore(_paths.MEMORY_FILE)
    runs = s.load().verify_runs
    assert any(r.kind is VerifyKind.EDITOR_BOOT and r.ok for r in runs)


# --- KIND ---


def test_kind_is_editor_boot():
    assert EditorBootVerifier.KIND is VerifyKind.EDITOR_BOOT
    assert EditorBootVerifier().KIND is VerifyKind.EDITOR_BOOT
