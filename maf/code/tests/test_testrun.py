"""Tests for tools.testrun (pytest wrapper)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from xxproject_maf.tools.testrun import (
    RunResult,
    _parse_counts,
    _short_summary,
    run_python_tests,
    summarize_for_prompt,
)


# --- _parse_counts ---


def test_parse_counts_all_passed():
    assert _parse_counts("============================= 12 passed in 0.34s =============================") == (12, 0, 0, 0)


def test_parse_counts_mixed_pass_fail():
    text = "============= 3 failed, 9 passed in 1.20s ============="
    assert _parse_counts(text) == (9, 3, 0, 0)


def test_parse_counts_with_skipped_and_errors():
    text = "==== 2 errors, 1 failed, 5 passed, 3 skipped in 2.0s ===="
    passed, failed, errors, skipped = _parse_counts(text)
    assert (passed, failed, errors, skipped) == (5, 1, 2, 3)


def test_parse_counts_zero_when_unparseable():
    assert _parse_counts("nothing relevant here") == (0, 0, 0, 0)


# --- _short_summary ---


def test_short_summary_returns_tail():
    text = "\n".join(f"line{i}" for i in range(50))
    out = _short_summary(text, tail_lines=5)
    assert out.splitlines() == ["line45", "line46", "line47", "line48", "line49"]


def test_short_summary_keeps_full_when_short():
    text = "only\ntwo lines"
    assert _short_summary(text, tail_lines=10) == text


# --- run_python_tests integration with a tiny tempfile pytest target ---


def test_run_python_tests_passes(tmp_path: Path):
    test_file = tmp_path / "test_passing.py"
    test_file.write_text(
        "def test_one(): assert 1 == 1\n"
        "def test_two(): assert True\n",
        encoding="utf-8",
    )
    r = run_python_tests(
        python_exe=sys.executable,
        test_root=tmp_path,
        timeout_sec=30,
    )
    assert r.ok is True
    assert r.exit_code == 0
    assert r.passed == 2
    assert r.failed == 0


def test_run_python_tests_fails(tmp_path: Path):
    test_file = tmp_path / "test_failing.py"
    test_file.write_text(
        "def test_will_fail(): assert 1 == 2\n",
        encoding="utf-8",
    )
    r = run_python_tests(
        python_exe=sys.executable,
        test_root=tmp_path,
        timeout_sec=30,
    )
    assert r.ok is False
    assert r.failed == 1
    assert r.passed == 0


def test_run_python_tests_no_tests_collected_is_ok(tmp_path: Path):
    """pytest exit 5 (no tests collected) should be reported as ok with passed=0."""
    r = run_python_tests(
        python_exe=sys.executable,
        test_root=tmp_path,    # empty dir
        timeout_sec=30,
    )
    assert r.exit_code == 5
    assert r.ok is True
    assert r.passed == 0
    assert r.failed == 0


def test_run_python_tests_filter_expression(tmp_path: Path):
    test_file = tmp_path / "test_pick.py"
    test_file.write_text(
        "def test_foo(): assert True\n"
        "def test_bar(): assert True\n",
        encoding="utf-8",
    )
    r = run_python_tests(
        python_exe=sys.executable,
        test_root=tmp_path,
        filter_expr="foo",
        timeout_sec=30,
    )
    assert r.ok is True
    assert r.passed == 1
    assert r.failed == 0


def test_run_python_tests_writes_full_log(tmp_path: Path):
    test_file = tmp_path / "test_log.py"
    test_file.write_text("def test_x(): assert True\n", encoding="utf-8")
    log_root = tmp_path / "reports" / "tests"
    r = run_python_tests(
        python_exe=sys.executable,
        test_root=tmp_path,
        timeout_sec=30,
        log_to=log_root,
        task_id="T_LOG",
    )
    assert r.full_log_path is not None
    assert r.full_log_path.exists()
    data = r.full_log_path.read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")


def test_run_python_tests_missing_python_returns_synthetic_error():
    r = run_python_tests(
        python_exe="/definitely/not/here/python.exe",
        test_root=".",
        timeout_sec=5,
    )
    assert r.ok is False
    assert r.exit_code == -2


def test_summarize_pass_run():
    r = RunResult(
        ok=True, exit_code=0, elapsed_sec=0.1,
        passed=12, failed=0, errors=0, skipped=1,
        short_summary="12 passed", full_log_path=None,
        cmd=("py", "-m", "pytest"),
    )
    out = summarize_for_prompt(r)
    assert "PASS" in out
    assert "passed=12" in out


def test_summarize_fail_run():
    r = RunResult(
        ok=False, exit_code=1, elapsed_sec=0.5,
        passed=10, failed=2, errors=0, skipped=0,
        short_summary="FAILED: test_x — assertion error",
        full_log_path=None, cmd=(),
    )
    out = summarize_for_prompt(r)
    assert "FAIL" in out
    assert "failed=2" in out
    assert "test_x" in out
