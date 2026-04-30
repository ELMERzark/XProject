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

import time
from dataclasses import dataclass, field
from typing import Optional

from .. import paths as _paths
from ..memory import (
    Feature,
    FeatureState,
    ProjectStateStore,
    Task,
    TaskState,
)
from .feature_supervisor import FeatureSupervisor
from .task_controller import TaskController, TaskExecutionResult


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

    def __post_init__(self) -> None:
        if self.store is None:
            self.store = ProjectStateStore(_paths.MEMORY_FILE)

    # --- public entry ---

    def run_until_idle(self) -> MainLoopSummary:
        """Process open features one at a time until the queue is empty."""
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
            tasks = self._ensure_tasks_for_feature(feature)
            for task in tasks:
                # Skip tasks that already finished (idempotent re-runs).
                if task.state is TaskState.VERIFIED:
                    continue
                result = self.task_controller.run_one_task(task.id)
                results.append(result)
                # Stop processing remaining tasks under this feature once one
                # is blocked / escalated — the supervisor likely needs to look
                # at it before later tasks make sense. Saves wasted attempts.
                if not result.verified:
                    break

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
