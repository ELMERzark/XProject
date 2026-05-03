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

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

from .. import paths as _paths
from ..tools import scene_spec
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

    def __init__(
        self,
        *,
        project_root: Optional[PathLike] = None,
        # File-queue MCP routing knobs — only matter when SpecialistResult
        # carries an mcp_batch. Defaults match the design doc: 5s poll
        # interval, 10 min timeout. Tests pass smaller values.
        mcp_queue_dir: Optional[Path] = None,
        mcp_poll_interval_sec: float = 5.0,
        mcp_poll_timeout_sec: float = 600.0,
        mcp_announce: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.project_root = Path(project_root) if project_root else _paths.PROJECT_ROOT
        self.mcp_queue_dir = Path(mcp_queue_dir) if mcp_queue_dir else None
        self.mcp_poll_interval_sec = mcp_poll_interval_sec
        self.mcp_poll_timeout_sec = mcp_poll_timeout_sec
        # Default to print so the user sees the "click pump" instruction.
        # Tests pass a list-append to silence + capture.
        self._mcp_announce: Callable[[str], None] = mcp_announce or print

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

        # V8-hybrid: if specialist emitted mcp_batch, route to file-queue
        # path (write spec → wait for Editor pump → read result). The
        # source-file path below only applies to file-emitting specialists.
        if result.mcp_batch:
            return self._apply_mcp_batch_via_file_queue(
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

    def _apply_mcp_batch_via_file_queue(
        self,
        result: SpecialistResult,
        *,
        task_id: str,
        attempt: int,
        max_attempts: int,
        kind: str,
    ) -> ApplyResult:
        """V8-hybrid: deliver an mcp_batch through the file queue.

        Pipeline:
          1. Build spec dict (auto-derives expected_entity_names from batch)
          2. Atomic-write to ``maf/mcp_queue/{task_id}.attemptN.spec.json``
          3. Print "click pump in Editor" instruction
          4. Poll for matching ``.result.json`` (interval / timeout from
             constructor; defaults 5s / 600s)
          5. Parse result; if pump reported failure, surface as ApplyResult
          6. git_status → filter to scene paths (Levels/, Prefabs/) →
             commit them with the task's ADR-007 prefix

        Failure modes returned as ApplyResult(ok=False, error=...):
          - poll timeout (Editor never pumped or pump never wrote result)
          - result file unparseable / wrong schema version
          - pump reported failure (.error from result file)
          - git_status / git_commit raised
        """
        qdir = self.mcp_queue_dir or scene_spec.queue_dir()
        spec_path = qdir / scene_spec.spec_filename(task_id, attempt)
        result_path = qdir / scene_spec.result_filename(task_id, attempt)

        # 1. Build + atomic write spec
        spec_dict = scene_spec.build_spec_dict(
            task_id=task_id,
            feature_id="",   # not threaded through apply layer in v0; audit-only
            attempt=attempt,
            max_attempts=max_attempts,
            summary=result.summary or "(no summary)",
            mcp_batch=list(result.mcp_batch),
            created_at=_now_iso(),
        )
        try:
            scene_spec.atomic_write_json(spec_path, spec_dict)
        except OSError as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"failed to write spec to {spec_path}: {exc}",
            )

        # 2. Announce
        # V9.10 D: include reload_tools() in the suggested invocation.
        # Pain it solves: user edits Editor/Scripts/xxproject_mcp/tools/*
        # then triggers MAF; the running Editor still has the old module
        # cached, MAF pump hits stale code, bug reappears post-fix. The
        # reload step (V9.3) is one line but easy to forget. Prompting
        # here makes it the default invocation; the parenthetical lets
        # users skip when nothing changed.
        self._mcp_announce(f"")
        self._mcp_announce(f"⏸  Task {task_id} pending Editor pump.")
        self._mcp_announce(f"   spec: {spec_path}")
        self._mcp_announce(f"   In Editor Python Console, run:")
        self._mcp_announce(
            f"     >>> import xxproject_mcp; "
            f"xxproject_mcp.reload_tools(); xxproject_mcp.pump()"
        )
        self._mcp_announce(
            f"   (reload_tools() picks up edits to Editor/Scripts/xxproject_mcp;"
        )
        self._mcp_announce(
            f"    skip it if you haven't touched those files since last pump.)"
        )
        self._mcp_announce(
            f"   Polling for result every {self.mcp_poll_interval_sec}s "
            f"(timeout {self.mcp_poll_timeout_sec}s)..."
        )

        # 3. Poll
        deadline = time.monotonic() + self.mcp_poll_timeout_sec
        while time.monotonic() < deadline:
            if result_path.exists():
                break
            time.sleep(self.mcp_poll_interval_sec)
        else:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=(
                    f"Editor pump timeout ({self.mcp_poll_timeout_sec}s); "
                    f"spec at {spec_path}. Run xxproject_mcp.pump() in Editor "
                    f"to process it manually for the next attempt."
                ),
            )

        # 4. Parse result
        try:
            raw = json.loads(result_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"failed to read result file {result_path}: {exc}",
            )
        try:
            parsed = scene_spec.parse_result_dict(raw)
        except scene_spec.ResultParseError as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"result file schema invalid: {exc}",
            )

        self._mcp_announce(
            f"   ✓ result received "
            f"(batch {parsed.batch_count} ops, "
            f"level_save={'OK' if parsed.level_save_ok else 'no'}, "
            f"verify {parsed.self_verify_found_count}/{parsed.self_verify_expected_count})"
        )

        # 5. If pump reported failure, surface — don't commit anything
        if not parsed.ok:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"pump reported failure: {parsed.error}",
            )

        # 6. Commit scene-path changes (Levels/, Prefabs/)
        try:
            status = git_status(cwd=self.project_root)
        except (GitCommandError, GitForbiddenSubcommandError) as exc:
            return ApplyResult(
                ok=False, files_written=(),
                commit_sha=None, commit_message=None,
                error=f"git_status failed after pump: {exc}",
            )
        candidates = sorted(set(status.staged) | set(status.modified) | set(status.untracked))
        committable = [p for p in candidates if _is_scene_path(p)]

        if not committable:
            # Pump succeeded but no scene-tree changes detected. Could be a
            # legitimate no-op (batch ops didn't affect persisted level state)
            # or save target is outside Levels/. Return ok with no commit;
            # caller treats as successful task with empty file list.
            return ApplyResult(
                ok=True, files_written=(),
                commit_sha=None, commit_message=None, error=None,
            )

        summary = result.summary or "(no summary)"
        try:
            commit = git_commit(
                summary, paths=committable, cwd=self.project_root,
                task_id=task_id, attempt=attempt, max_attempts=max_attempts, kind=kind,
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

        written = tuple(
            SpecFile(relative_path=p, abs_path=(self.project_root / p).resolve())
            for p in committable
        )
        return ApplyResult(
            ok=True, files_written=written,
            commit_sha=commit.sha, commit_message=commit.message, error=None,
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


# --- module-level helpers for V8-hybrid file-queue path ---


# Path prefixes that count as "scene state owned by Editor". After a pump
# successfully runs an mcp_batch + level_save, these are the on-disk
# changes worth committing to the task's git history. Anything else
# (build artifacts, asset cache, log files) gets ignored by git via
# .gitignore — committable filtering is just the safety belt.
_SCENE_PATH_PREFIXES: tuple[str, ...] = ("Levels/", "Prefabs/")


def _is_scene_path(p: str) -> bool:
    """Forward-slash relative path classifier. Conservative — only paths
    we KNOW are level-designer outputs, not anything Editor might touch."""
    norm = p.replace("\\", "/")
    return any(norm.startswith(prefix) for prefix in _SCENE_PATH_PREFIXES)


def _now_iso() -> str:
    """ISO 8601 UTC with trailing Z (matches scene_spec / maf_pump format)."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
