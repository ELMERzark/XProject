"""Tests for tools.git (status / diff / commit / log_for_task + push hardening)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from xxproject_maf.tools.git import (
    GitCommandError,
    GitForbiddenSubcommandError,
    _format_commit_message,
    _run_git,
    git_commit,
    git_diff,
    git_log_for_task,
    git_status,
)


# --- skip the whole module if git isn't on PATH ---


@pytest.fixture(scope="module")
def git_available() -> bool:
    if shutil.which("git") is None:
        pytest.skip("git not on PATH; skipping git tool tests")
    return True


@pytest.fixture
def repo(tmp_path: Path, git_available: bool) -> Path:
    """A throw-away git repo with one initial commit so log/diff have something to chew on."""
    cwd = tmp_path / "repo"
    cwd.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=cwd, check=True)
    subprocess.run(["git", "config", "user.email", "maf-test@example.invalid"], cwd=cwd, check=True)
    subprocess.run(["git", "config", "user.name", "maf-test"], cwd=cwd, check=True)
    subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=cwd, check=True)
    (cwd / "README.md").write_text("seed\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=cwd, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "seed"], cwd=cwd, check=True)
    return cwd


# --- forbidden subcommands (ADR-001) ---


def test_push_forbidden(repo: Path):
    with pytest.raises(GitForbiddenSubcommandError, match="forbidden"):
        _run_git(["push", "origin", "main"], cwd=repo)


def test_remote_subcommand_forbidden(repo: Path):
    with pytest.raises(GitForbiddenSubcommandError, match="forbidden"):
        _run_git(["remote", "add", "x", "ssh://example/repo.git"], cwd=repo)


def test_reset_forbidden(repo: Path):
    with pytest.raises(GitForbiddenSubcommandError, match="forbidden"):
        _run_git(["reset", "--hard", "HEAD~1"], cwd=repo)


def test_clean_forbidden(repo: Path):
    with pytest.raises(GitForbiddenSubcommandError, match="forbidden"):
        _run_git(["clean", "-fd"], cwd=repo)


def test_dash_c_option_forbidden(repo: Path):
    with pytest.raises(GitForbiddenSubcommandError, match="not allowed"):
        _run_git(["-c", "core.editor=vim", "commit", "--amend"], cwd=repo)


def test_exec_path_option_forbidden(repo: Path):
    with pytest.raises(GitForbiddenSubcommandError, match="not allowed"):
        _run_git(["--exec-path", "status"], cwd=repo)


# --- git_status ---


def test_git_status_clean_repo(repo: Path):
    s = git_status(repo)
    assert s.clean is True
    assert s.branch == "main"
    assert s.modified == ()
    assert s.staged == ()
    assert s.untracked == ()


def test_git_status_detects_modified(repo: Path):
    (repo / "README.md").write_text("seed v2\n", encoding="utf-8")
    s = git_status(repo)
    assert s.clean is False
    assert "README.md" in s.modified


def test_git_status_detects_untracked(repo: Path):
    (repo / "new.txt").write_text("x", encoding="utf-8")
    s = git_status(repo)
    assert "new.txt" in s.untracked


def test_git_status_detects_staged(repo: Path):
    (repo / "a.txt").write_text("a", encoding="utf-8")
    subprocess.run(["git", "add", "a.txt"], cwd=repo, check=True)
    s = git_status(repo)
    assert "a.txt" in s.staged


# --- git_diff ---


def test_git_diff_working_tree(repo: Path):
    (repo / "README.md").write_text("changed seed\n", encoding="utf-8")
    diff = git_diff(cwd=repo)
    assert "diff --git" in diff
    assert "changed seed" in diff


def test_git_diff_path_filter(repo: Path):
    (repo / "a.txt").write_text("aaa", encoding="utf-8")
    (repo / "b.txt").write_text("bbb", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    diff = git_diff(cwd=repo, staged=True, paths=["a.txt"])
    assert "a.txt" in diff
    assert "b.txt" not in diff


# --- _format_commit_message ---


def test_format_message_work_kind():
    msg = _format_commit_message(
        "implement player move",
        task_id="T1abc",
        attempt=2,
        max_attempts=5,
        kind="work",
    )
    assert msg == "[maf-task: T1abc attempt 2/5] implement player move"


def test_format_message_verify_result():
    msg = _format_commit_message(
        "build OK; editor boot OK",
        task_id="T1abc",
        attempt=2,
        max_attempts=None,
        kind="verify-result",
    )
    assert msg == "[maf-task: T1abc attempt 2 verify-result] build OK; editor boot OK"


def test_format_message_failed_summary():
    msg = _format_commit_message(
        "5 attempts exhausted, escalating",
        task_id="T1abc",
        attempt=None,
        max_attempts=None,
        kind="failed-summary",
    )
    assert msg == "[maf-task: T1abc attempt-failed-summary] 5 attempts exhausted, escalating"


def test_format_message_no_task_id_passes_through():
    msg = _format_commit_message("hi", task_id=None, attempt=None, max_attempts=None, kind="work")
    assert msg == "hi"


def test_format_message_unknown_kind_rejected():
    with pytest.raises(ValueError, match="unknown commit kind"):
        _format_commit_message("x", task_id="T1", attempt=1, max_attempts=5, kind="bogus")


# --- git_commit ---


def test_git_commit_with_task_prefix(repo: Path):
    p = repo / "feature.txt"
    p.write_text("hello", encoding="utf-8")
    result = git_commit(
        "add feature.txt",
        paths=["feature.txt"],
        cwd=repo,
        task_id="T9zXyZ",
        attempt=1,
        max_attempts=5,
        kind="work",
    )
    assert result.message.startswith("[maf-task: T9zXyZ attempt 1/5]")
    # Confirm SHA matches reality.
    head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    )
    assert head.stdout.strip() == result.sha


def test_git_commit_empty_paths_raises(repo: Path):
    with pytest.raises(ValueError, match="paths must not be empty"):
        git_commit("x", paths=[], cwd=repo, task_id="T1")


def test_git_commit_nothing_to_commit_raises(repo: Path):
    # Nothing changed.
    with pytest.raises(GitCommandError, match="nothing to commit"):
        git_commit("noop", paths=["README.md"], cwd=repo, task_id="T1")


def test_git_commit_allow_empty_marker(repo: Path):
    """Verify-result commits sometimes have no file change but still need an audit point."""
    result = git_commit(
        "build OK",
        paths=["README.md"],
        cwd=repo,
        task_id="T2",
        attempt=1,
        kind="verify-result",
        allow_empty=True,
    )
    assert result.sha


def test_git_commit_no_task_id_strips_prefix(repo: Path):
    p = repo / "x.txt"
    p.write_text("x", encoding="utf-8")
    r = git_commit("plain", paths=["x.txt"], cwd=repo)
    assert r.message == "plain"


# --- git_log_for_task ---


def test_git_log_for_task_finds_matching_commits(repo: Path):
    # Two task commits + one unrelated.
    (repo / "a.txt").write_text("a", encoding="utf-8")
    git_commit("first", paths=["a.txt"], cwd=repo, task_id="T_TARGET", attempt=1, max_attempts=5, kind="work")
    (repo / "b.txt").write_text("b", encoding="utf-8")
    git_commit("second", paths=["b.txt"], cwd=repo, task_id="T_TARGET", attempt=2, max_attempts=5, kind="work")
    (repo / "c.txt").write_text("c", encoding="utf-8")
    git_commit("unrelated", paths=["c.txt"], cwd=repo, task_id="T_OTHER", attempt=1, max_attempts=5, kind="work")

    refs = git_log_for_task("T_TARGET", cwd=repo)
    msgs = [r.message for r in refs]
    assert len(refs) == 2
    assert all("T_TARGET" in m for m in msgs)
    assert all("T_OTHER" not in m for m in msgs)


def test_git_log_for_task_empty_task_id_returns_empty(repo: Path):
    assert git_log_for_task("", cwd=repo) == []


def test_git_log_for_task_no_match_returns_empty(repo: Path):
    refs = git_log_for_task("NOPE", cwd=repo)
    assert refs == []


# --- meta: ensure module surface really doesn't expose push ---


def test_module_does_not_export_push_helper():
    from xxproject_maf.tools import git as git_mod
    public = [name for name in dir(git_mod) if not name.startswith("_")]
    assert "git_push" not in public
    assert "push" not in public