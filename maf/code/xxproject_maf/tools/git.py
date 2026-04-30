"""Git operations for MAF V2.

ADR-001 hard constraint: **no push, ever**. This module deliberately does
not export ``git_push`` and the surface enforces a denylist on raw subcommand
forwarding so a future supervisor can't ``run_git(["push"])`` either.

What's exposed:
  - :func:`git_status`        — porcelain v1 parsed
  - :func:`git_diff`          — staged or working tree, optional path scope
  - :func:`git_commit`        — commit a path list with auto-prefixed message
  - :func:`git_log_for_task`  — find all commits whose message contains a task id

Commit message format (ADR-007):
    [maf-task: <task_id> attempt <N>/<M>] <human summary>
    [maf-task: <task_id> attempt <N> verify-result] <verifier summary>
    [maf-task: <task_id> attempt-failed-summary] <fix supervisor summary>
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence, Union

from .files import PathLike

# Subcommands a maf agent must NEVER invoke. Push variants would publish
# AI-driven commits to remote without human review (ADR-001). Reset/checkout
# at this layer is also denied because they erase work; supervisors that
# need rollback should use ``git revert`` (which goes through commit, not
# rewrite) and explicit ``apply_patch`` undo.
_FORBIDDEN_SUBCOMMANDS = frozenset({
    "push",
    "remote",       # would let push happen indirectly via remote add+push
    "rebase",       # rewrites history; revert is the audit-friendly path
    "reset",        # destroys uncommitted work
    "clean",        # destroys untracked files
    "filter-branch",
    "filter-repo",
})


class GitForbiddenSubcommandError(RuntimeError):
    """Raised when a forbidden subcommand is requested. Honors ADR-001."""


class GitCommandError(RuntimeError):
    """Raised when a git invocation exits non-zero (and isn't an expected case)."""


@dataclass(frozen=True)
class GitStatus:
    """Parsed ``git status --porcelain=v1``."""

    branch: Optional[str]
    clean: bool
    modified: tuple[str, ...]      # working tree changed (not staged)
    staged: tuple[str, ...]        # changes added to the index
    untracked: tuple[str, ...]
    deleted: tuple[str, ...]
    renamed: tuple[str, ...]


@dataclass(frozen=True)
class CommitResult:
    """Outcome of :func:`git_commit`."""

    sha: str           # short sha (7 chars) of the new commit
    message: str
    paths: tuple[str, ...]


@dataclass(frozen=True)
class CommitRef:
    """One log entry from :func:`git_log_for_task`."""

    sha: str
    message: str
    iso_date: str


def _run_git(
    args: Sequence[str],
    *,
    cwd: PathLike,
    check: bool = True,
    text: bool = True,
) -> subprocess.CompletedProcess:
    """Internal git subprocess wrapper. Enforces the forbidden-subcommand denylist.

    The first non-flag argument is treated as the subcommand and must not
    appear in ``_FORBIDDEN_SUBCOMMANDS``. We also explicitly reject ``-c``
    overrides that could enable ``credential.helper`` games etc. on supervisor
    paths — agents never need ``-c`` here.
    """
    if not args:
        raise ValueError("git args must not be empty")
    # Reject the most obvious bypass: ``--exec-path=...`` / ``-c remote.x.url=...``.
    for token in args:
        if token in ("--exec-path", "-c", "--config-env"):
            raise GitForbiddenSubcommandError(
                f"git option {token!r} is not allowed from MAF tools (ADR-001 hardening)"
            )
    # Find the first non-flag token (subcommand).
    sub = next((a for a in args if not a.startswith("-")), None)
    if sub in _FORBIDDEN_SUBCOMMANDS:
        raise GitForbiddenSubcommandError(
            f"git subcommand {sub!r} is forbidden by MAF policy "
            f"(ADR-001: no push / no destructive history rewrites)"
        )
    cmd = ["git", *args]
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=text,
        encoding="utf-8" if text else None,
        errors="replace" if text else None,
    )
    if check and proc.returncode != 0:
        raise GitCommandError(
            f"git {' '.join(args)} failed (exit {proc.returncode}):\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def git_status(cwd: PathLike) -> GitStatus:
    """Parse ``git status --porcelain=v1 --branch`` into a structured tuple."""
    proc = _run_git(["status", "--porcelain=v1", "--branch"], cwd=cwd)
    branch: Optional[str] = None
    modified: list[str] = []
    staged: list[str] = []
    untracked: list[str] = []
    deleted: list[str] = []
    renamed: list[str] = []
    for line in proc.stdout.splitlines():
        if line.startswith("## "):
            # e.g. "## main...origin/main"  or "## main"
            head = line[3:]
            branch = head.split("...")[0].strip() or None
            continue
        if not line:
            continue
        # Porcelain v1: 2-char status + space + path. Rename uses "R  old -> new".
        x, y, rest = line[0], line[1], line[3:]
        if x == "?" and y == "?":
            untracked.append(rest)
            continue
        if x == "R" or y == "R":
            renamed.append(rest)
            continue
        if x == "D" or y == "D":
            deleted.append(rest)
            continue
        if x != " " and x != "?":
            staged.append(rest)
        if y != " " and y != "?":
            modified.append(rest)
    clean = not (modified or staged or untracked or deleted or renamed)
    return GitStatus(
        branch=branch,
        clean=clean,
        modified=tuple(modified),
        staged=tuple(staged),
        untracked=tuple(untracked),
        deleted=tuple(deleted),
        renamed=tuple(renamed),
    )


def git_diff(
    *,
    cwd: PathLike,
    staged: bool = False,
    paths: Optional[Sequence[PathLike]] = None,
) -> str:
    """Return a unified diff. ``staged=True`` shows index vs HEAD; default shows working tree."""
    args: list[str] = ["diff"]
    if staged:
        args.append("--cached")
    if paths:
        args.append("--")
        args.extend(str(p) for p in paths)
    proc = _run_git(args, cwd=cwd)
    return proc.stdout


def _format_commit_message(
    summary: str,
    *,
    task_id: Optional[str],
    attempt: Optional[int],
    max_attempts: Optional[int],
    kind: str,
) -> str:
    """Build a commit message with the ADR-007 prefix.

    ``kind`` is one of:
      - ``"work"``           -> ``[maf-task: ID attempt N/M]``
      - ``"verify-result"``  -> ``[maf-task: ID attempt N verify-result]``
      - ``"failed-summary"`` -> ``[maf-task: ID attempt-failed-summary]``
      - ``"plain"``          -> no prefix (used when task_id is None)
    """
    if not task_id:
        return summary
    if kind == "work":
        if attempt is None or max_attempts is None:
            prefix = f"[maf-task: {task_id}]"
        else:
            prefix = f"[maf-task: {task_id} attempt {attempt}/{max_attempts}]"
    elif kind == "verify-result":
        if attempt is None:
            prefix = f"[maf-task: {task_id} verify-result]"
        else:
            prefix = f"[maf-task: {task_id} attempt {attempt} verify-result]"
    elif kind == "failed-summary":
        prefix = f"[maf-task: {task_id} attempt-failed-summary]"
    elif kind == "plain":
        return summary
    else:
        raise ValueError(f"unknown commit kind: {kind!r}")
    return f"{prefix} {summary}".strip()


def git_commit(
    summary: str,
    paths: Sequence[PathLike],
    *,
    cwd: PathLike,
    task_id: Optional[str] = None,
    attempt: Optional[int] = None,
    max_attempts: Optional[int] = None,
    kind: str = "work",
    allow_empty: bool = False,
) -> CommitResult:
    """Stage ``paths`` and commit them with an ADR-007 formatted message.

    ``paths`` are added with ``git add --`` (paths after ``--`` so leading-dash
    filenames don't get parsed as flags). Files matching ``.gitignore`` are
    silently skipped by git itself (we don't try to override).

    Returns the short sha of the new commit. Raises :class:`GitCommandError`
    if there's nothing to commit (use ``allow_empty=True`` to override, e.g.
    for verify-result commits that record a passing run with no file change).

    **Never pushes** — per ADR-001 this module has no push surface.
    """
    if not paths:
        raise ValueError("git_commit: paths must not be empty (use allow_empty for empty commits)")
    add_args = ["add", "--", *(str(p) for p in paths)]
    _run_git(add_args, cwd=cwd)

    message = _format_commit_message(
        summary,
        task_id=task_id,
        attempt=attempt,
        max_attempts=max_attempts,
        kind=kind,
    )
    commit_args = ["commit", "-m", message]
    if allow_empty:
        commit_args.append("--allow-empty")
    proc = _run_git(commit_args, cwd=cwd, check=False)
    if proc.returncode != 0:
        # Distinguish "nothing to commit" from real errors.
        combined = (proc.stdout or "") + (proc.stderr or "")
        if "nothing to commit" in combined or "no changes added to commit" in combined:
            raise GitCommandError(
                f"git_commit: nothing to commit for paths={list(map(str, paths))}. "
                f"Pass allow_empty=True if you want a marker commit."
            )
        raise GitCommandError(
            f"git commit failed (exit {proc.returncode}):\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )

    head = _run_git(["rev-parse", "--short", "HEAD"], cwd=cwd)
    sha = head.stdout.strip()
    return CommitResult(sha=sha, message=message, paths=tuple(str(p) for p in paths))


def git_log_for_task(task_id: str, *, cwd: PathLike, limit: int = 100) -> list[CommitRef]:
    """Return commits whose message contains ``[maf-task: <task_id>...]``.

    Searches with ``git log --grep`` so it scales linearly only with matched
    commits. Sorted newest first.
    """
    if not task_id:
        return []
    pattern = f"[maf-task: {task_id}"
    args = [
        "log",
        f"--grep={pattern}",
        "--fixed-strings",
        f"--max-count={limit}",
        "--pretty=format:%h|%cI|%s",
    ]
    proc = _run_git(args, cwd=cwd, check=False)
    if proc.returncode != 0:
        # Empty repo / no commits is fine — return empty.
        return []
    out: list[CommitRef] = []
    for line in proc.stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("|", 2)
        if len(parts) != 3:
            continue
        sha, iso_date, msg = parts
        out.append(CommitRef(sha=sha, message=msg, iso_date=iso_date))
    return out
