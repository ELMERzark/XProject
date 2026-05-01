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
from ..tools.cmake_files import add_paths_to_cmake_list
from ..tools.uuid_dedupe import dedupe_uuids_in_files, scan_project_uuids
from ..tools.git import (
    CommitResult,
    GitCommandError,
    GitForbiddenSubcommandError,
    git_commit,
    git_status,
)
from ..tools.mcp import mcp_call
from ..tools.scene import mcp_batch as _mcp_batch_call
from ..tools.scene import require_mcp_alive


# Substrings git emits when ``commit`` becomes a no-op. We only need this in
# ``commit_marker`` to swallow rare race-conditions where ``git_status``
# returned dirty but the subsequent ``git_commit`` saw nothing to record
# (e.g. a parallel reset). For the normal path we pre-check with git_status
# and skip the commit altogether.
_GIT_NOOP_SUBSTRINGS: tuple[str, ...] = (
    "nothing to commit",
    "nothing added to commit",
    "no changes added to commit",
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
    # ``(rel_path, old_uuid, new_uuid)`` for each AZ_COMPONENT / AZ_RTTI UUID
    # that ``tools.uuid_dedupe`` rewrote because the LLM-given UUID collided
    # with one already in the project (or with another file in this batch).
    # Empty tuple = LLM's UUIDs were all unique; no rewrite happened.
    uuid_remap: tuple[tuple[str, str, str], ...] = ()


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

        # V8: scene-construction batch path. If the specialist emitted
        # ``mcp_batch`` (level_designer-style task), route through MCP
        # instead of source-file write. Source files and mcp_batch are
        # mutually exclusive in practice — a task either edits .h/.cpp
        # OR mutates Editor scene, never both.
        if result.mcp_batch:
            return self._apply_mcp_batch(
                result,
                task_id=task_id,
                attempt=attempt,
                max_attempts=max_attempts,
                kind=kind,
            )

        # 0. UUID dedupe: prevent the LLM from reusing AZ_COMPONENT / AZ_RTTI
        #    UUIDs that already live in Gem/. Same goal as cmake_files: keep
        #    LLM artifacts honest without rewriting the LLM. ``known`` mutates
        #    as we go so two specs in the same batch can't double-allocate.
        known_uuids = scan_project_uuids(self.project_root)
        normalized_pairs = [
            (relpath.replace("\\", "/"), content) for relpath, content in result.files
        ]
        normalized_pairs, uuid_remap = dedupe_uuids_in_files(
            normalized_pairs, known=known_uuids
        )

        # 1. Write each file via the ADR-008 enforced writer.
        written: list[SpecFile] = []
        try:
            for normalized_rel, content in normalized_pairs:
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
                uuid_remap=tuple(uuid_remap),
            )

        # 1b. Maintain Gem/xxproject_files.cmake so cmake actually compiles
        # the new .h/.cpp on the next BuildVerifier run. Without this,
        # build PASS becomes a lie — V1 / smoke #4 hit exactly that.
        # Out-of-scope paths (design docs, lua, python tests) are silently
        # skipped by ``add_paths_to_cmake_list`` itself.
        cmake_path = self.project_root / "Gem" / "xxproject_files.cmake"
        cmake_changed = False
        try:
            cmake_changed, _added = add_paths_to_cmake_list(
                cmake_path, [f.relative_path for f in written]
            )
        except OSError as exc:
            return ApplyResult(
                ok=False,
                files_written=tuple(written),
                commit_sha=None,
                commit_message=None,
                error=f"cmake list update failed: {exc}",
                uuid_remap=tuple(uuid_remap),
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
                uuid_remap=tuple(uuid_remap),
            )

        # 3. Commit. nothing-to-commit is treated as ok (e.g. file content matched
        #    what was already on disk — apply succeeded, just nothing new for git).
        summary = result.summary or "(no summary)"
        paths = [f.relative_path for f in written]
        if cmake_changed:
            # Bundle the cmake update into the same task commit so a single
            # task_id/attempt fully describes one compile-ready state.
            paths.append("Gem/xxproject_files.cmake")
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
                uuid_remap=tuple(uuid_remap),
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
                    uuid_remap=tuple(uuid_remap),
                )
            return ApplyResult(
                ok=False,
                files_written=tuple(written),
                commit_sha=None,
                commit_message=None,
                error=msg,
                uuid_remap=tuple(uuid_remap),
            )

        return ApplyResult(
            ok=True,
            files_written=tuple(written),
            commit_sha=commit.sha,
            commit_message=commit.message,
            error=None,
            uuid_remap=tuple(uuid_remap),
        )

    def _apply_mcp_batch(
        self,
        result: SpecialistResult,
        *,
        task_id: str,
        attempt: int,
        max_attempts: int,
        kind: str,
    ) -> ApplyResult:
        """V8: ship a level_designer-style mcp_batch through the live
        Editor, then save the level + commit any changed scene files.

        Failure modes:
          - MCP server not reachable → ok=False with actionable refusal text
          - No level loaded → ok=False (level_designer needs an active level
            to mutate; opening one is its own task)
          - Some op in the batch fails → ok=False with the failed op index
            (server stops at first failure by default, see ``stop_on_error``)
          - level_save fails → ok=False
          - git_commit shows no changes → ok=True with no commit (rare —
            usually a no-op batch; the cmake/uuid hard guarantees don't apply
            to scene mutations so we don't enforce committable-changes here)
        """
        avail = require_mcp_alive()
        if not avail.alive or avail.refusal_reason is not None:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"mcp_batch refused: {avail.refusal_reason}",
            )

        # 1. Run the batch through the live Editor.
        batch = _mcp_batch_call(result.mcp_batch, stop_on_error=True)
        if not batch.ok:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"mcp_batch failed: {batch.error}",
            )

        # 2. Save the level so the .prefab file on disk reflects the new
        #    scene state. This makes the change visible to git + reviewable
        #    + restorable across Editor sessions.
        save_result = mcp_call("level_save", {})
        if not save_result.ok:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"level_save failed after batch: {save_result.error}",
            )

        # 3. Commit whatever git_status sees changed in the scene tree.
        #    For level_designer tasks the candidate paths are
        #    ``Levels/**/*.prefab`` plus possibly any spawnable assets.
        #    We trust git_status to enumerate them rather than predicting
        #    which files the engine touched.
        try:
            status = git_status(cwd=self.project_root)
        except (GitCommandError, GitForbiddenSubcommandError) as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"git_status failed after level_save: {exc}",
            )

        committable = sorted(
            set(status.staged) | set(status.modified) | set(status.untracked)
        )
        if not committable:
            # Batch ran + saved but nothing changed on disk — surprising
            # but legal (e.g. spec was a no-op). Return ok with no commit.
            return ApplyResult(
                ok=True, files_written=(),
                commit_sha=None, commit_message=None, error=None,
            )

        summary = result.summary or "(no summary)"
        try:
            commit = git_commit(
                summary,
                paths=committable,
                cwd=self.project_root,
                task_id=task_id,
                attempt=attempt,
                max_attempts=max_attempts,
                kind=kind,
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

        # ``files_written`` carries the committed level / asset paths so
        # downstream verifiers / reports can list them like normal.
        written = tuple(
            SpecFile(relative_path=p, abs_path=(self.project_root / p).resolve())
            for p in committable
        )
        return ApplyResult(
            ok=True,
            files_written=written,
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
        """Commit working-tree changes as a verify-result / failed-summary marker.

        Earlier revisions used ``--allow-empty`` so every verify round produced
        a marker commit even when nothing in git-tracked space changed. That
        produced "file list is empty" commits which are noise in ``git log``.
        The audit trail still lives in ``maf/memory/`` (verify_runs) and
        ``maf/reports/`` so dropping the empty commit doesn't lose information.

        Current policy: only commit when ``git_status`` shows real changes.
        No changes → silent no-op (``ok=True``, ``commit_sha=None``).
        """
        try:
            status = git_status(cwd=self.project_root)
        except GitForbiddenSubcommandError as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None, error=str(exc),
            )
        except GitCommandError as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"git_status failed: {exc}",
            )

        # Untracked files don't count — we never want a marker commit to
        # accidentally pull random scratch / log output into the audit chain.
        # Renames are still considered changes worth recording.
        committable = list(set(status.staged) | set(status.modified) | set(status.deleted) | set(status.renamed))
        if not committable:
            return ApplyResult(
                ok=True, files_written=(),
                commit_sha=None, commit_message=None, error=None,
            )

        try:
            commit = git_commit(
                summary,
                paths=committable,
                cwd=self.project_root,
                task_id=task_id,
                attempt=attempt,
                max_attempts=max_attempts,
                kind=kind,
            )
        except GitForbiddenSubcommandError as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None, error=str(exc),
            )
        except GitCommandError as exc:
            msg = str(exc)
            # Race: status said dirty but commit saw nothing (e.g. another
            # actor reset between calls). Treat as benign no-op.
            if any(s in msg for s in _GIT_NOOP_SUBSTRINGS):
                return ApplyResult(
                    ok=True, files_written=(),
                    commit_sha=None, commit_message=None, error=None,
                )
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None, error=msg,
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
        marker_clean: bool = False,
    ) -> None:
        self.project_root = Path(project_root) if project_root else _paths.PROJECT_ROOT
        self.track_disk_writes = track_disk_writes
        # Mirrors GitApplyLayer's "no commit when working tree is clean" policy.
        # Default False keeps marker commits visible in tests that don't care
        # about clean-tree skip semantics; flip to True to verify the skip path.
        self.marker_clean = marker_clean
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
        if self.marker_clean:
            # Simulate the "no real changes; skip commit" path GitApplyLayer
            # takes when verifiers wrote nothing into git-tracked space.
            r = ApplyResult(
                ok=True, files_written=(),
                commit_sha=None, commit_message=None, error=None,
            )
            self.applied.append(r)
            return r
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
