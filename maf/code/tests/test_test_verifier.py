"""Tests for TestVerifier (deterministic pytest verifier)."""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import IssueSeverity, ProjectStateStore, VerifyKind
from xxproject_maf.tools.testrun import RunResult
from xxproject_maf.verifiers import TestVerifier, VerifyContext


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
    t = s.add_task(f.id, title="add player tests")
    return t.id


def _fake(*, ok: bool, passed: int = 0, failed: int = 0, errors: int = 0, summary: str = "", log_path: Path | None = None) -> RunResult:
    return RunResult(
        ok=ok,
        exit_code=0 if ok else 1,
        elapsed_sec=0.5,
        passed=passed,
        failed=failed,
        errors=errors,
        skipped=0,
        short_summary=summary,
        full_log_path=log_path,
        cmd=("py", "-m", "pytest"),
    )


# --- happy path ---


def test_test_verifier_records_pass_run(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    monkeypatch.setattr(
        "xxproject_maf.verifiers.test_verifier.run_python_tests",
        lambda **kw: _fake(ok=True, passed=12, summary="12 passed in 0.34s"),
    )
    outcome = TestVerifier().verify(VerifyContext(task_id=task_id))
    assert outcome.ok is True
    assert outcome.kind is VerifyKind.PYTHON_TEST
    assert outcome.errors == ()

    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert any(r.id == outcome.verify_run_id for r in state.verify_runs)
    assert [i for i in state.issues if i.open] == []


# --- failure path: parses FAILED lines ---


def test_test_verifier_failed_extracts_test_ids(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    summary = (
        "=========== short test summary info ===========\n"
        "FAILED tests/test_player.py::test_move - AssertionError: expected 1 got 2\n"
        "FAILED tests/test_player.py::test_jump - TimeoutError: > 5s\n"
        "ERROR tests/test_combat.py - fixture 'enemy' not found\n"
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.test_verifier.run_python_tests",
        lambda **kw: _fake(ok=False, passed=8, failed=2, errors=1, summary=summary),
    )

    outcome = TestVerifier().verify(VerifyContext(task_id=task_id))
    assert outcome.ok is False
    assert any("test_move" in e for e in outcome.errors)
    assert any("test_jump" in e for e in outcome.errors)
    assert any("test_combat.py" in e for e in outcome.errors)

    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    assert len(issues) == 3
    assert all(i.severity is IssueSeverity.ERROR for i in issues)
    assert all(i.task_id == task_id for i in issues)
    assert all(i.source == "TestVerifier" for i in issues)


def test_test_verifier_no_parseable_failures_falls_back_quietly(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    # ok=False but the summary doesn't contain a parseable FAILED line.
    monkeypatch.setattr(
        "xxproject_maf.verifiers.test_verifier.run_python_tests",
        lambda **kw: _fake(ok=False, summary="internal error: pytest crashed"),
    )
    outcome = TestVerifier().verify(VerifyContext(task_id=task_id))
    assert outcome.ok is False
    # No parseable test ids → no issues opened, but verify_run still recorded.
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert any(r.id == outcome.verify_run_id for r in state.verify_runs)
    assert [i for i in state.issues if i.open] == []


def test_test_verifier_max_issue_count_caps(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    summary = "\n".join(
        f"FAILED tests/test_x.py::test_{i} - AssertionError" for i in range(20)
    )
    monkeypatch.setattr(
        "xxproject_maf.verifiers.test_verifier.run_python_tests",
        lambda **kw: _fake(ok=False, failed=20, summary=summary),
    )
    TestVerifier(max_issue_count=4).verify(VerifyContext(task_id=task_id))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert len([i for i in state.issues if i.open]) == 4


def test_test_verifier_open_issues_disabled_by_ctx(monkeypatch: pytest.MonkeyPatch):
    task_id = _seed_task()
    monkeypatch.setattr(
        "xxproject_maf.verifiers.test_verifier.run_python_tests",
        lambda **kw: _fake(ok=False, failed=2, summary="FAILED tests/x.py::a - boom"),
    )
    TestVerifier().verify(VerifyContext(task_id=task_id, open_issues_on_failure=False))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert [i for i in state.issues if i.open] == []


# --- artifacts_dir ---


def test_test_verifier_artifacts_dir_recorded(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    task_id = _seed_task()
    log_dir = tmp_path / "reports" / "tests" / task_id / "20260430T140000Z"
    log_dir.mkdir(parents=True)
    log_path = log_dir / "full.log"
    log_path.write_text("(log)\n", encoding="utf-8")
    monkeypatch.setattr(
        "xxproject_maf.verifiers.test_verifier.run_python_tests",
        lambda **kw: _fake(ok=True, log_path=log_path),
    )
    outcome = TestVerifier().verify(VerifyContext(task_id=task_id))
    assert outcome.artifacts_dir is not None
    assert Path(outcome.artifacts_dir).resolve() == log_dir.resolve()


# --- KIND consistency ---


def test_test_verifier_kind_attribute_consistent():
    assert TestVerifier.KIND is VerifyKind.PYTHON_TEST
    assert TestVerifier().KIND is VerifyKind.PYTHON_TEST


# --- test_root override propagates ---


def test_test_verifier_uses_explicit_test_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    task_id = _seed_task()
    captured = {}

    def fake_run(**kwargs):
        captured.update(kwargs)
        return _fake(ok=True)

    monkeypatch.setattr("xxproject_maf.verifiers.test_verifier.run_python_tests", fake_run)
    explicit_root = tmp_path / "custom_test_dir"
    TestVerifier(test_root=explicit_root, filter_expr="player").verify(
        VerifyContext(task_id=task_id)
    )
    assert captured["test_root"] == explicit_root
    assert captured["filter_expr"] == "player"


def test_test_verifier_default_root_is_gem_python_tests(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Default test_root resolves to <project_root>/Gem/PythonTests."""
    task_id = _seed_task()
    captured = {}

    def fake_run(**kwargs):
        captured.update(kwargs)
        return _fake(ok=True)

    monkeypatch.setattr("xxproject_maf.verifiers.test_verifier.run_python_tests", fake_run)
    TestVerifier().verify(VerifyContext(task_id=task_id))
    assert captured["test_root"] == _paths.PROJECT_ROOT / "Gem" / "PythonTests"


# --- failure regex covers both FAILED and ERROR lines ---


def test_failure_regex_handles_error_without_dash():
    # ERROR line with no " - " separator.
    summary = "ERROR tests/test_foo.py\n"
    from xxproject_maf.verifiers.test_verifier import TestVerifier as TV, _FAIL_LINE_RE
    m = _FAIL_LINE_RE.match(summary.strip())
    assert m is not None
    assert m.group("id") == "tests/test_foo.py"
    assert m.group("msg") is None
