"""ApplyLayer: how :class:`SpecialistResult` actually lands on disk.

Two implementations:
  - :class:`GitApplyLayer`   real: writes files via ``tools.files.write_file``,
                              then commits via ``tools.git.git_commit`` honoring
                              ADR-001 (no push) + ADR-007 (per-attempt commit).
  - :class:`FakeApplyLayer`  test: records writes + fake commit shas in memory.

The split keeps the state machine testable: TaskController sees the same
``ApplyResult`` regardless of which layer is wired up.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Sequence

from .. import paths as _paths
from ..tools.files import PathLike, write_file
from ..tools.git import (
    CommitResult,
    GitCommandError,
    GitForbiddenSubcommandError,
    git_commit,
    git_status,
)
from .specialist import SpecialistResult


@dataclass(frozen=True)
class SpecFile:
    """One file as the apply layer will see it (post-normalization)."""

    relative_path: str
    abs_path: Path


@dataclass(frozen=True)
class ApplyResult:
    """Outcome of applying one :class:`SpecialistResult`."""

    ok: bool
    files_written: tuple[SpecFile, ...]
    commit_sha: Optional[str]
    commit_message: Optional[str]
    error: Optional[str]    # populated when ok=False; otherwise None


# --- ABC ---


class ApplyLayer(ABC):
    """Abstract apply layer. Subclasses do real I/O or fake it for tests."""

    @abstractmethod
    def apply(
        self,
        result: SpecialistResult,
        *,
        task_id: str,
        attempt: int,
        max_attempts: int,
        kind: str = "work",
    ) -> ApplyResult:
        """Land ``result`` on disk and (optionally) commit. Returns plumbing.

        ``kind`` is forwarded to git's commit-prefix logic per ADR-007:
          - ``"work"``           -> ``[maf-task: ID attempt N/M]``
          - ``"verify-result"``  -> ``[maf-task: ID attempt N verify-result]``
          - ``"failed-summary"`` -> ``[maf-task: ID attempt-failed-summary]``
        """
        raise NotImplementedError

    @abstractmethod
    def commit_marker(
        self,
        summary: str,
        *,
        task_id: str,
        attempt: Optional[int] = None,
        max_attempts: Optional[int] = None,
        kind: str = "verify-result",
    ) -> ApplyResult:
        """Commit a marker (no new files) — used after verify rounds, etc.

        ``GitApplyLayer`` uses ``--allow-empty`` so the audit chain is intact
        even when verifiers wrote nothing into the working tree.
        """
        raise NotImplementedError


# --- real (git) apply ---


class GitApplyLayer(ApplyLayer):
    """Real apply: writes files + auto-commits to the local git repo.

    Honors ADR-001 (the wrapped ``git_commit`` has no push surface) and
    ADR-007 (every attempt + verify round gets its own commit).
    """

    def __init__(self, *, project_root: Optional[PathLike] = None) -> None:
        self.project_root = Path(project_root) if project_root else _paths.PROJECT_ROOT

    def apply(
        self,
        result: SpecialistResult,
        *,
        task_id: str,
        attempt: int,
        max_attempts: int,
        kind: str = "work",
    ) -> ApplyResult:
        if not result.ok:
            return ApplyResult(
                ok=False,
                files_written=(),
                commit_sha=None,
                commit_message=None,
                error=f"specialist refused: {result.refusal_reason or '(no reason given)'}",
            )

        # 1. Write each file via the ADR-008 enforced writer.
        written: list[SpecFile] = []
        try:
            for relpath, content in result.files:
                normalized_rel = relpath.replace("\\", "/")
                target = self.project_root / normalized_rel
                write_file(target, content)
                written.append(SpecFile(relative_path=normalized_rel, abs_path=target.resolve()))
        except OSError as exc:
            return ApplyResult(
                ok=False,
                files_written=tuple(written),
                commit_sha=None,
                commit_message=None,
                error=f"file write failed after {len(written)} files: {exc}",
            )

        # 2. Empty result is legal — specialist might intentionally produce no files.
        #    Skip the commit in that case (allow_empty marker is for verify-result).
        if not written:
            return ApplyResult(
                ok=True,
                files_written=(),
                commit_sha=None,
                commit_message=None,
                error=None,
            )

        # 3. Commit. nothing-to-commit is treated as ok (e.g. file content matched
        #    what was already on disk — apply succeeded, just nothing new for git).
        summary = result.summary or "(no summary)"
        paths = [f.relative_path for f in written]
        try:
            commit = git_commit(
                summary,
                paths=paths,
                cwd=self.project_root,
                task_id=task_id,
                attempt=attempt,
                max_attempts=max_attempts,
                kind=kind,
            )
        except GitForbiddenSubcommandError as exc:  # ADR-001 tripwire
            return ApplyResult(
                ok=False,
                files_written=tuple(written),
                commit_sha=None,
                commit_message=None,
                error=str(exc),
            )
        except GitCommandError as exc:
            msg = str(exc)
            if "nothing to commit" in msg:
                return ApplyResult(
                    ok=True,
                    files_written=tuple(written),
                    commit_sha=None,
                    commit_message=None,
                    error=None,
                )
            return ApplyResult(
                ok=False,
                files_written=tuple(written),
                commit_sha=None,
                commit_message=None,
                error=msg,
            )

        return ApplyResult(
            ok=True,
            files_written=tuple(written),
            commit_sha=commit.sha,
            commit_message=commit.message,
            error=None,
        )

    def commit_marker(
        self,
        summary: str,
        *,
        task_id: str,
        attempt: Optional[int] = None,
        max_attempts: Optional[int] = None,
        kind: str = "verify-result",
    ) -> ApplyResult:
        # Use a real path that always exists (Gem/) so git has something to add;
        # ``--allow-empty`` then makes the actual commit even if Gem/ wasn't dirty.
        sentinel_paths = ["Gem"] if (self.project_root / "Gem").exists() else ["."]
        try:
            commit = git_commit(
                summary,
                paths=sentinel_paths,
                cwd=self.project_root,
                task_id=task_id,
                attempt=attempt,
                max_attempts=max_attempts,
                kind=kind,
                allow_empty=True,
            )
        except GitForbiddenSubcommandError as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None, error=str(exc),
            )
        except GitCommandError as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None, error=str(exc),
            )
        return ApplyResult(
            ok=True,
            files_written=(),
            commit_sha=commit.sha,
            commit_message=commit.message,
            error=None,
        )


# --- fake apply (tests / dry-run) ---


class FakeApplyLayer(ApplyLayer):
    """Test apply: records what would have been written, returns synthetic shas.

    Use ``track_disk_writes=True`` to actually write to ``project_root``
    (handy for tests that want to verify file content); leave it False for
    pure-state-machine tests where bytes don't matter.
    """

    def __init__(
        self,
        *,
        project_root: Optional[PathLike] = None,
        track_disk_writes: bool = False,
    ) -> None:
        self.project_root = Path(project_root) if project_root else _paths.PROJECT_ROOT
        self.track_disk_writes = track_disk_writes
        self.applied: list[ApplyResult] = []
        self._commit_counter = 0

    def _next_sha(self) -> str:
        self._commit_counter += 1
        # Deterministic 7-char hex-ish stub.
        return f"abc{self._commit_counter:04x}"

    def apply(
        self,
        result: SpecialistResult,
        *,
        task_id: str,
        attempt: int,
        max_attempts: int,
        kind: str = "work",
    ) -> ApplyResult:
        if not result.ok:
            r = ApplyResult(
                ok=False,
                files_written=(),
                commit_sha=None,
                commit_message=None,
                error=f"specialist refused: {result.refusal_reason}",
            )
            self.applied.append(r)
            return r

        written: list[SpecFile] = []
        for relpath, content in result.files:
            relpath = relpath.replace("\\", "/")
            abs_path = self.project_root / relpath
            if self.track_disk_writes:
                write_file(abs_path, content)
            written.append(SpecFile(relative_path=relpath, abs_path=abs_path.resolve()))

        sha = self._next_sha() if written else None
        message = (
            f"[maf-task: {task_id} attempt {attempt}/{max_attempts}] "
            f"{result.summary or '(no summary)'}"
        ) if written else None

        r = ApplyResult(
            ok=True,
            files_written=tuple(written),
            commit_sha=sha,
            commit_message=message,
            error=None,
        )
        self.applied.append(r)
        return r

    def commit_marker(
        self,
        summary: str,
        *,
        task_id: str,
        attempt: Optional[int] = None,
        max_attempts: Optional[int] = None,
        kind: str = "verify-result",
    ) -> ApplyResult:
        sha = self._next_sha()
        prefix = f"[maf-task: {task_id} {kind}]"
        if attempt is not None:
            prefix = f"[maf-task: {task_id} attempt {attempt} {kind}]"
        r = ApplyResult(
            ok=True,
            files_written=(),
            commit_sha=sha,
            commit_message=f"{prefix} {summary}",
            error=None,
        )
        self.applied.append(r)
        return r
