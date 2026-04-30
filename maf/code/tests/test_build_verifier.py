"""Tests for BuildVerifier (deterministic build verifier wrapping cmake).

These tests stub out the actual cmake call by pointing ``cmake_exe`` at a
binary that doesn't exist OR by monkeypatching ``build_project`` directly.
The unit-test surface is the BUILD_RESULT -> VERIFY_RUN -> ISSUE pipeline,
not cmake itself (which already has its own tests in test_build.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import IssueSeverity, ProjectStateStore, VerifyKind
from xxproject_maf.tools.build import BuildDiagnostic, BuildResult
from xxproject_maf.verifiers import BuildVerifier, VerifyContext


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
    t = s.add_task(f.id, title="implement Player")
    return t.id


def _fake_result(*, ok: bool, errors: list[BuildDiagnostic], log_path: Path | None = None) -> BuildResult:
    return BuildResult(
        ok=ok,
        target="Editor",
        profile="profile",
        elapsed_sec=2.5,
        exit_code=0 if ok else 1,
        errors=tuple(errors),
        warnings=(),
        full_log_path=log_path,
        cmd=("cmake", "--build", "."),
    )


def _diag(*, code: str, file: str, line: int, msg: str, level: str = "error") -> BuildDiagnostic:
    return BuildDiagnostic(
        level=level,
        code=code,
        path=file,
        line=line,
        column=None,
        message=msg,
        raw=f"{file}({line}): {level} {code}: {msg}",
    )


# --- happy path ---


def test_build_verifier_records_pass_run(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    captured = {}

    def fake_build_project(**kwargs):
        captured.update(kwargs)
        return _fake_result(ok=True, errors=[])

    monkeypatch.setattr("xxproject_maf.verifiers.build_verifier.build_project", fake_build_project)

    verifier = BuildVerifier(target="Editor", profile="profile", timeout_sec=60)
    outcome = verifier.verify(VerifyContext(task_id=task_id))

    assert outcome.ok is True
    assert outcome.kind is VerifyKind.BUILD
    assert outcome.errors == ()

    # verify_run record exists in memory.
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    runs = [r for r in state.verify_runs if r.id == outcome.verify_run_id]
    assert len(runs) == 1
    assert runs[0].ok is True
    assert runs[0].kind is VerifyKind.BUILD

    # No issues opened on a passing build.
    open_issues = [i for i in state.issues if i.open]
    assert open_issues == []

    # Verify the underlying tool got the right kwargs.
    assert captured["target"] == "Editor"
    assert captured["profile"] == "profile"
    assert captured["task_id"] == task_id


# --- failure path ---


def test_build_verifier_failed_opens_issues(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    diags = [
        _diag(code="C2039", file="Foo.cpp", line=10, msg="'Vector3' is not a member of 'AZ'"),
        _diag(code="C2065", file="Bar.cpp", line=22, msg="'Quat': undeclared identifier"),
        _diag(code="C2039", file="Foo.cpp", line=10, msg="duplicate (same file/code, different msg)"),
    ]

    def fake_build_project(**kwargs):
        return _fake_result(ok=False, errors=diags)

    monkeypatch.setattr("xxproject_maf.verifiers.build_verifier.build_project", fake_build_project)

    verifier = BuildVerifier(max_issue_count=10)
    outcome = verifier.verify(VerifyContext(task_id=task_id))

    assert outcome.ok is False
    assert outcome.kind is VerifyKind.BUILD
    assert len(outcome.errors) == len(diags)  # all 3 in trimmed output (under 10 limit)

    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    # Distinct (code, file) pairs only — 2 unique, so 2 issues.
    assert len(issues) == 2
    assert all(i.severity is IssueSeverity.ERROR for i in issues)
    assert all(i.task_id == task_id for i in issues)
    assert all(i.source == "BuildVerifier" for i in issues)


def test_build_verifier_max_issue_count_caps(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    # 10 distinct errors but max_issue_count=3.
    diags = [
        _diag(code=f"C{1000+i}", file=f"f{i}.cpp", line=i, msg=f"err {i}")
        for i in range(10)
    ]

    monkeypatch.setattr(
        "xxproject_maf.verifiers.build_verifier.build_project",
        lambda **kw: _fake_result(ok=False, errors=diags),
    )
    BuildVerifier(max_issue_count=3).verify(VerifyContext(task_id=task_id))

    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert len([i for i in state.issues if i.open]) == 3


def test_build_verifier_open_issues_disabled_by_ctx(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    diags = [_diag(code="C2039", file="Foo.cpp", line=1, msg="bad")]
    monkeypatch.setattr(
        "xxproject_maf.verifiers.build_verifier.build_project",
        lambda **kw: _fake_result(ok=False, errors=diags),
    )
    outcome = BuildVerifier().verify(
        VerifyContext(task_id=task_id, open_issues_on_failure=False)
    )
    assert outcome.ok is False
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert [i for i in state.issues if i.open] == []


def test_build_verifier_trims_errors_above_10(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    diags = [
        _diag(code=f"C{1000+i}", file=f"f{i}.cpp", line=i, msg=f"err {i}")
        for i in range(15)
    ]
    monkeypatch.setattr(
        "xxproject_maf.verifiers.build_verifier.build_project",
        lambda **kw: _fake_result(ok=False, errors=diags),
    )
    outcome = BuildVerifier().verify(VerifyContext(task_id=task_id))
    assert len(outcome.errors) == 10
    assert "more" in outcome.errors[-1]


def test_build_verifier_artifacts_dir_recorded(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    task_id = _seed_task()
    log_dir = tmp_path / "reports" / "build" / task_id / "20260430T140000Z"
    log_dir.mkdir(parents=True)
    log_path = log_dir / "full.log"
    log_path.write_text("(fake log)\n", encoding="utf-8")

    monkeypatch.setattr(
        "xxproject_maf.verifiers.build_verifier.build_project",
        lambda **kw: _fake_result(ok=True, errors=[], log_path=log_path),
    )
    outcome = BuildVerifier().verify(VerifyContext(task_id=task_id))
    assert outcome.artifacts_dir is not None
    assert Path(outcome.artifacts_dir).resolve() == log_dir.resolve()


# --- summary ---


def test_build_verifier_summary_includes_status_and_counts(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    diag = _diag(code="C2039", file="x.cpp", line=1, msg="bad")
    monkeypatch.setattr(
        "xxproject_maf.verifiers.build_verifier.build_project",
        lambda **kw: _fake_result(ok=False, errors=[diag]),
    )
    outcome = BuildVerifier().verify(VerifyContext(task_id=task_id))
    assert "FAIL" in outcome.summary
    assert "C2039" in outcome.summary


def test_build_verifier_kind_attribute_consistent():
    assert BuildVerifier.KIND is VerifyKind.BUILD
    assert BuildVerifier().KIND is VerifyKind.BUILD


# --- elapsed measurement ---


def test_build_verifier_records_elapsed(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    monkeypatch.setattr(
        "xxproject_maf.verifiers.build_verifier.build_project",
        lambda **kw: _fake_result(ok=True, errors=[]),
    )
    outcome = BuildVerifier().verify(VerifyContext(task_id=task_id))
    assert isinstance(outcome.elapsed_sec, float)
    assert outcome.elapsed_sec >= 0.0


# --- format diag helper ---


def test_format_diag_handles_missing_path():
    diag = BuildDiagnostic(level="error", code="LNK2019", path=None, line=None, column=None, message="undef", raw="")
    formatted = BuildVerifier()._format_diag(diag)
    assert "LNK2019" in formatted
    assert "undef" in formatted


def test_format_diag_handles_missing_code():
    diag = BuildDiagnostic(level="error", code=None, path="x.cpp", line=10, column=None, message="oh no", raw="")
    formatted = BuildVerifier()._format_diag(diag)
    assert "x.cpp:10" in formatted
    assert "oh no" in formatted
