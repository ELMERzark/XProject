"""Persistence + transactional API for ProjectState.

Two layers:
  - Low-level: ``load`` / ``save`` (pure file I/O via ``tools.files.write_json``)
  - High-level: ``transaction()`` context manager (load -> yield mutable state ->
    save on success, no-op on exception) + ergonomic mutators that wrap the
    common state changes (append_feature, queue_human_gate, ...).

Concurrency: a sibling ``project_state.json.lock`` file is acquired before
read-modify-write to make transactions safe across CLI invocations. The lock
is advisory (file presence + PID); it is NOT cross-platform fcntl, but it's
enough for "two CLI commands run back-to-back / by accident in parallel".
"""
from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional, Union

from pydantic import ValidationError

from ..tools.files import write_json
from .schema import (
    ComponentState,
    Feature,
    FeatureState,
    HumanGate,
    HumanGateState,
    Issue,
    IssueSeverity,
    ProjectState,
    Task,
    TaskState,
    VerifyKind,
    VerifyRun,
    _utcnow_iso,
)

PathLike = Union[str, Path]


class StateLockError(RuntimeError):
    """Raised when the state file lock cannot be acquired within timeout."""


class StateConflictError(RuntimeError):
    """Raised when on-disk schema version mismatches what the loader supports."""


_SUPPORTED_VERSION = 2


def _read_lock_pid(lock_path: Path) -> Optional[int]:
    try:
        return int(lock_path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _process_alive(pid: int) -> bool:
    """Best-effort liveness check.

    On Windows ``os.kill(pid, 0)`` raises ``OSError`` for dead PIDs and works
    for live ones. We do not try to be perfect — stale locks get reaped on
    next successful acquire below.
    """
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    except Exception:
        return True  # err on the side of "alive" if we can't tell
    return True


class ProjectStateStore:
    """File-backed store for :class:`ProjectState`.

    Construct with the path to ``project_state.json`` (or pass ``None`` to use
    the default from :mod:`xxproject_maf.paths`). Use :meth:`transaction` for
    almost everything; raw :meth:`load` / :meth:`save` are exposed for tests
    and migration tools only.
    """

    def __init__(self, path: Optional[PathLike] = None) -> None:
        if path is None:
            from .. import paths as _paths  # late import to honor reload_from_env() in tests
            path = _paths.MEMORY_FILE
        self.path: Path = Path(path)
        self.lock_path: Path = self.path.with_suffix(self.path.suffix + ".lock")

    # ----- low-level -----

    def load(self) -> ProjectState:
        """Load and validate; return a fresh empty state when file is absent."""
        if not self.path.exists():
            return ProjectState()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise StateConflictError(f"corrupt project_state.json: {exc}") from exc
        if not isinstance(raw, dict):
            raise StateConflictError(f"project_state.json must be an object, got {type(raw).__name__}")
        version = raw.get("version", 1)
        if version != _SUPPORTED_VERSION:
            raise StateConflictError(
                f"project_state.json version {version} not supported (this build expects {_SUPPORTED_VERSION}). "
                f"V1 has no migration; back up the file and start fresh."
            )
        try:
            return ProjectState.model_validate(raw)
        except ValidationError as exc:
            raise StateConflictError(f"project_state.json failed schema validation:\n{exc}") from exc

    def save(self, state: ProjectState) -> None:
        """Write the state out via the ADR-008 enforced ``write_json`` path."""
        write_json(self.path, state.model_dump(mode="json"))

    # ----- locking -----

    @contextmanager
    def _lock(self, timeout_sec: float = 10.0, poll_sec: float = 0.05) -> Iterator[None]:
        """Acquire an exclusive advisory lock via O_CREAT|O_EXCL on the .lock file.

        On stale-lock detection (PID dead), the orphan is reaped and we retry.
        Raises :class:`StateLockError` on timeout.
        """
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + timeout_sec
        my_pid = os.getpid()
        while True:
            try:
                fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                try:
                    os.write(fd, str(my_pid).encode("utf-8"))
                finally:
                    os.close(fd)
                break
            except FileExistsError:
                holder_pid = _read_lock_pid(self.lock_path)
                if holder_pid is not None and not _process_alive(holder_pid):
                    # Stale lock from a crashed process — reap and retry.
                    try:
                        self.lock_path.unlink()
                        continue
                    except FileNotFoundError:
                        continue
                    except (PermissionError, OSError):
                        # Windows: AV / indexer holds a handle on the dead
                        # process's lock file, blocks unlink. PID is dead
                        # though, so the lock is logically ours — overwrite
                        # the file with our PID and proceed. (write_text
                        # truncates + replaces atomically on the same name,
                        # which Windows allows even when external readers
                        # have a handle.)
                        try:
                            self.lock_path.write_text(str(my_pid), encoding="utf-8")
                            break    # treat as acquired
                        except (PermissionError, OSError):
                            pass     # fall through to retry / timeout
                if time.monotonic() >= deadline:
                    raise StateLockError(
                        f"could not acquire {self.lock_path} within {timeout_sec}s "
                        f"(held by PID {holder_pid})"
                    )
                time.sleep(poll_sec)
        try:
            yield
        finally:
            try:
                self.lock_path.unlink()
            except FileNotFoundError:
                pass
            except (PermissionError, OSError):
                # Windows: AV / file indexer / OneDrive can hold a transient
                # handle on the just-created lock file, blocking unlink.
                # The transaction body already returned (state was saved on
                # line 181 above), so we're not at risk of losing data —
                # we just leave a stale lock file. Next ``_lock`` call sees
                # the PID, finds it dead, and reaps via line 147-150.
                pass

    # ----- transactions -----

    @contextmanager
    def transaction(self, *, timeout_sec: float = 10.0) -> Iterator[ProjectState]:
        """Load, yield mutable state, save on clean exit.

        If the body raises, the lock is released without writing — disk state
        is untouched. Yields the same instance every call (in-memory mutations
        carry through to ``save``).
        """
        with self._lock(timeout_sec=timeout_sec):
            state = self.load()
            yield state
            self.save(state)

    # ----- ergonomic mutators -----
    # Every mutator opens its own transaction so callers can do one-shot ops
    # without thinking about locking. For multi-step composite work, callers
    # should use ``transaction()`` themselves to avoid lock thrashing.

    def append_feature(self, text: str) -> Feature:
        """Add a new feature to the queue (state=pending)."""
        with self.transaction() as state:
            feature = Feature(text=text)
            state.features.append(feature)
            return feature

    def get_open_features(self) -> list[Feature]:
        """Return features whose state is not VERIFIED."""
        return [f for f in self.load().features if f.state is not FeatureState.VERIFIED]

    def add_task(
        self,
        feature_id: str,
        title: str,
        *,
        description: str = "",
        owner_layer: str = "",
        specialist_role: str = "",
        requires_human_gate: bool = False,
    ) -> Task:
        with self.transaction() as state:
            feature = _find_feature(state, feature_id)
            task = Task(
                feature_id=feature_id,
                title=title,
                description=description,
                owner_layer=owner_layer,
                specialist_role=specialist_role,
                requires_human_gate=requires_human_gate,
            )
            state.tasks.append(task)
            feature.task_ids.append(task.id)
            if feature.state is FeatureState.PENDING:
                feature.state = FeatureState.IN_PROGRESS
            return task

    def update_task_state(
        self,
        task_id: str,
        new_state: TaskState,
        *,
        last_error: Optional[str] = None,
        increment_attempts: bool = False,
    ) -> Task:
        with self.transaction() as state:
            task = _find_task(state, task_id)
            task.state = new_state
            if last_error is not None:
                task.last_error = last_error
            if increment_attempts:
                task.attempts += 1
            return task

    def record_verify_run(
        self,
        task_id: str,
        kind: VerifyKind,
        ok: bool,
        *,
        errors: Optional[list[str]] = None,
        artifacts_dir: Optional[str] = None,
    ) -> VerifyRun:
        with self.transaction() as state:
            task = _find_task(state, task_id)
            run = VerifyRun(
                task_id=task_id,
                kind=kind,
                ok=ok,
                errors=list(errors or []),
                artifacts_dir=artifacts_dir,
            )
            state.verify_runs.append(run)
            task.verify_run_ids.append(run.id)
            return run

    def open_issue(
        self,
        source: str,
        severity: IssueSeverity,
        summary: str,
        *,
        task_id: Optional[str] = None,
    ) -> Issue:
        with self.transaction() as state:
            issue = Issue(source=source, severity=severity, summary=summary, task_id=task_id)
            state.issues.append(issue)
            return issue

    def close_issue(self, issue_id: str) -> Issue:
        with self.transaction() as state:
            issue = _find_issue(state, issue_id)
            issue.open = False
            issue.closed_at = _utcnow_iso()
            return issue

    def queue_human_gate(
        self,
        task_id: str,
        question: str,
        *,
        options: Optional[list[str]] = None,
        evidence_paths: Optional[list[str]] = None,
    ) -> HumanGate:
        with self.transaction() as state:
            _find_task(state, task_id)  # validate
            gate = HumanGate(
                task_id=task_id,
                question=question,
                options=list(options or []),
                evidence_paths=list(evidence_paths or []),
            )
            state.human_gate_pending.append(gate)
            return gate

    def answer_human_gate(self, gate_id: str, answer: str) -> HumanGate:
        with self.transaction() as state:
            gate = _find_gate(state, gate_id)
            if gate.state is not HumanGateState.PENDING:
                raise StateConflictError(
                    f"gate {gate_id} is in state {gate.state.value}, cannot answer again"
                )
            gate.state = HumanGateState.ANSWERED
            gate.answer = answer
            gate.answered_at = _utcnow_iso()
            return gate

    def update_component_state(
        self,
        class_name: str,
        *,
        module_id: Optional[str] = None,
        h_path: Optional[str] = None,
        cpp_path: Optional[str] = None,
        last_verify_ok: Optional[bool] = None,
        increment_passes: bool = False,
    ) -> ComponentState:
        with self.transaction() as state:
            entry = state.component_state.get(class_name)
            if entry is None:
                if not (module_id and h_path and cpp_path):
                    raise StateConflictError(
                        f"first-time update_component_state for {class_name!r} requires "
                        f"module_id + h_path + cpp_path"
                    )
                entry = ComponentState(
                    class_name=class_name,
                    module_id=module_id,
                    h_path=h_path,
                    cpp_path=cpp_path,
                )
                state.component_state[class_name] = entry
            else:
                if module_id is not None:
                    entry.module_id = module_id
                if h_path is not None:
                    entry.h_path = h_path
                if cpp_path is not None:
                    entry.cpp_path = cpp_path
            if last_verify_ok is not None:
                entry.last_verify_ok = last_verify_ok
                entry.last_verified_at = _utcnow_iso()
            if increment_passes:
                entry.passes_completed += 1
            return entry


# --- internal lookup helpers ---


def _find_feature(state: ProjectState, feature_id: str) -> Feature:
    for f in state.features:
        if f.id == feature_id:
            return f
    raise StateConflictError(f"feature not found: {feature_id}")


def _find_task(state: ProjectState, task_id: str) -> Task:
    for t in state.tasks:
        if t.id == task_id:
            return t
    raise StateConflictError(f"task not found: {task_id}")


def _find_issue(state: ProjectState, issue_id: str) -> Issue:
    for i in state.issues:
        if i.id == issue_id:
            return i
    raise StateConflictError(f"issue not found: {issue_id}")


def _find_gate(state: ProjectState, gate_id: str) -> HumanGate:
    for g in state.human_gate_pending:
        if g.id == gate_id:
            return g
    raise StateConflictError(f"human gate not found: {gate_id}")
