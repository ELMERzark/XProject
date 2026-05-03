"""Outer loop: iterate the feature queue, run TaskController per task.

γ.3 added :class:`FeatureSupervisor` integration. With a supervisor wired
in, one feature can produce N tasks (LLM-driven decomposition); without
one, the loop falls back to the γ.1 1-feature-1-task path so smoke tests
+ MAF without a configured LLM still make progress.

``maf add`` mid-run is supported via :meth:`run_until_idle`'s outer while:
each iteration re-reads ``store.get_open_features()`` so queue mutations
between feature processings get picked up. Real-time interrupt is still
not handled — that's a δ concern.

The loop sequences; supervisors + controller decide what to do.
"""
from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .. import paths as _paths
from ..memory import (
    Feature,
    FeatureState,
    ProjectStateStore,
    Task,
    TaskState,
)
from ..verifiers import Verifier, VerifyContext
from .feature_supervisor import FeatureSupervisor
from .task_controller import TaskController, TaskExecutionResult


def _git_head_ref(project_root: Path) -> Optional[str]:
    """Snapshot ``git rev-parse HEAD`` for cpp-gate baseline. Returns None
    when git is unavailable / repo is detached / fails — verifiers must
    treat None as "no gate, run unconditionally"."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    ref = proc.stdout.strip()
    return ref or None


@dataclass(frozen=True)
class MainLoopSummary:
    """End-of-run report."""

    features_seen: int
    tasks_executed: int
    tasks_verified: int
    tasks_blocked: int
    elapsed_sec: float
    task_results: tuple[TaskExecutionResult, ...]


@dataclass
class MainLoop:
    """Drive the feature queue through TaskController until it's empty.

    Default ``max_features_per_run=None`` means "process every open feature
    until none remain". Tests override it to bound iterations.

    ``feature_supervisor`` is optional. When provided, each feature is
    decomposed via :meth:`FeatureSupervisor.decompose_into_store`; when
    omitted, the loop falls back to the γ.1 1-feature-1-task path so
    setups without a configured LLM still work.
    """

    task_controller: TaskController
    store: Optional[ProjectStateStore] = None
    feature_supervisor: Optional[FeatureSupervisor] = None
    max_features_per_run: Optional[int] = None
    max_iterations: int = 1000   # absolute safety cap on the outer while
    feature_end_verifiers: list[Verifier] = field(default_factory=list)
    project_root: Optional[Path] = None    # git-baseline cwd; defaults to paths.PROJECT_ROOT

    def __post_init__(self) -> None:
        if self.store is None:
            self.store = ProjectStateStore(_paths.MEMORY_FILE)
        if self.project_root is None:
            self.project_root = _paths.PROJECT_ROOT

    # --- public entry ---

    def run_until_idle(self) -> MainLoopSummary:
        """Process open features one at a time until the queue is empty.

        V9.6: at entry, run a stuck-task recovery pass so any task that
        was orphaned by a prior TaskStop / process death (state stuck at
        IN_PROGRESS / FAILING but its mcp_queue result.json says ok=true)
        gets auto-marked VERIFIED + feature cascaded. Replaces the manual
        ``maf clean stuck`` users had to run between sessions during V9.x.
        """
        # V9.6 auto-recovery — never raises (recovery helper itself
        # catches errors). Logged so users see what was healed.
        try:
            from ..tools.recovery import clean_stuck as _clean_stuck
            recovered = _clean_stuck(store=self.store)
            if recovered["cleaned"]:
                print(f"[main_loop] auto-recovery: marked {len(recovered['cleaned'])} "
                      f"stranded task(s) verified ({recovered['cleaned']})")
                if recovered["features_cascaded"]:
                    print(f"[main_loop] auto-recovery: cascaded {len(recovered['features_cascaded'])} "
                          f"feature(s) to verified ({recovered['features_cascaded']})")
        except Exception as exc:    # noqa: BLE001
            # Recovery is best-effort. A bug in the recovery code must
            # not block the main loop from running.
            print(f"[main_loop] auto-recovery skipped ({type(exc).__name__}: {exc})")

        started = time.monotonic()
        results: list[TaskExecutionResult] = []
        features_seen = 0
        iterations = 0

        while iterations < self.max_iterations:
            iterations += 1

            if self.max_features_per_run is not None and features_seen >= self.max_features_per_run:
                break

            feature = self._next_feature()
            if feature is None:
                break

            features_seen += 1
            # Snapshot HEAD before any task in this feature commits — feature_end
            # verifiers diff against this to scope their work to "what changed
            # in this feature" rather than "every commit ever".
            feature_baseline_ref = _git_head_ref(self.project_root)

            tasks = self._ensure_tasks_for_feature(feature)
            any_blocked = False
            last_executed_task_id: Optional[str] = None
            for task in tasks:
                # Skip tasks that already finished (idempotent re-runs).
                if task.state is TaskState.VERIFIED:
                    continue
                result = self.task_controller.run_one_task(task.id)
                results.append(result)
                last_executed_task_id = task.id
                # Stop processing remaining tasks under this feature once one
                # is blocked / escalated — the supervisor likely needs to look
                # at it before later tasks make sense. Saves wasted attempts.
                if not result.verified:
                    any_blocked = True
                    break

            # Feature-end verifiers run only when every task verified, so we
            # don't run an expensive Editor smoke against a feature that's
            # already known to be broken at an earlier task.
            if (
                self.feature_end_verifiers
                and not any_blocked
                and last_executed_task_id is not None
            ):
                self._run_feature_end_verifiers(
                    feature_id=feature.id,
                    last_task_id=last_executed_task_id,
                    feature_baseline_ref=feature_baseline_ref,
                )

            # Update feature state based on its tasks.
            self._update_feature_state(feature.id)

        elapsed = time.monotonic() - started
        verified = sum(1 for r in results if r.verified)
        blocked = sum(1 for r in results if not r.verified)
        return MainLoopSummary(
            features_seen=features_seen,
            tasks_executed=len(results),
            tasks_verified=verified,
            tasks_blocked=blocked,
            elapsed_sec=elapsed,
            task_results=tuple(results),
        )

    # --- helpers ---

    def _next_feature(self) -> Optional[Feature]:
        """Pick the oldest pending or in_progress feature; None when queue empty."""
        for f in self.store.load().features:
            if f.state in (FeatureState.PENDING, FeatureState.IN_PROGRESS):
                return f
        return None

    def _ensure_tasks_for_feature(self, feature: Feature) -> list[Task]:
        """Return the tasks associated with ``feature`` in execution order.

        - With a feature_supervisor configured: idempotent decompose. Already
          linked tasks are returned as-is; otherwise the supervisor is
          consulted (LLM call) to produce a fresh task list.
        - Without a supervisor: γ.1 single-task fallback.
        """
        if self.feature_supervisor is not None:
            return self.feature_supervisor.decompose_into_store(feature.id, self.store)
        return [self._single_task_for_feature(feature)]

    def _single_task_for_feature(self, feature: Feature) -> Task:
        """γ.1 fallback: 1 feature → 1 task, reusing any existing one."""
        state = self.store.load()
        for tid in feature.task_ids:
            for t in state.tasks:
                if t.id == tid and t.state in (
                    TaskState.PENDING, TaskState.IN_PROGRESS, TaskState.FAILING,
                ):
                    return t
        title = (feature.text[:120] + ("..." if len(feature.text) > 120 else "")).strip() or "(empty feature)"
        return self.store.add_task(
            feature.id,
            title=title,
            description=feature.text,
            owner_layer="MainLoop_gamma1",
            specialist_role="generic",
        )

    def _run_feature_end_verifiers(
        self,
        *,
        feature_id: str,
        last_task_id: str,
        feature_baseline_ref: Optional[str],
    ) -> None:
        """Invoke each feature_end verifier with a context carrying the
        feature_id + the pre-feature HEAD ref. The ``task_id`` is the last
        task that ran in this feature — verifiers attach their verify_run
        record + any new issues to it (the schema currently keys both on
        task_id; bumping that to a feature-level scope is a γ.7+ change)."""
        ctx = VerifyContext(
            task_id=last_task_id,
            feature_id=feature_id,
            feature_baseline_ref=feature_baseline_ref,
        )
        for v in self.feature_end_verifiers:
            try:
                v.verify(ctx)
            except Exception:    # noqa: BLE001
                # Verifier crashes must not abort the outer loop — they're
                # report-only by contract. The verifier is expected to have
                # written a failure verify_run before raising; if not, the
                # loss is acceptable for now (logged via the supervisor's
                # higher-level summary).
                pass

    def _update_feature_state(self, feature_id: str) -> None:
        """If all tasks under feature are VERIFIED, mark feature VERIFIED.

        If any task is HUMAN_GATE / BLOCKED, mark feature BLOCKED so the
        outer ``run_until_idle`` short-circuits past it on the next pass.
        """
        with self.store.transaction() as state:
            feature = next((f for f in state.features if f.id == feature_id), None)
            if feature is None:
                return
            task_states = []
            for tid in feature.task_ids:
                t = next((t for t in state.tasks if t.id == tid), None)
                if t is not None:
                    task_states.append(t.state)
            if not task_states:
                return
            if all(s is TaskState.VERIFIED for s in task_states):
                feature.state = FeatureState.VERIFIED
            elif any(s in (TaskState.HUMAN_GATE, TaskState.BLOCKED) for s in task_states):
                feature.state = FeatureState.BLOCKED
            else:
                feature.state = FeatureState.IN_PROGRESS
