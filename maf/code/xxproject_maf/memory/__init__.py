"""MAF V2 project state machine.

Two artifacts on disk:
  - ``project_state.json`` — structured state (features, tasks, verify runs,
    issues, human gates, component state). Loaded into :class:`ProjectState`
    via :class:`ProjectStateStore`.
  - ``agent_traces/`` — raw prompt/output dumps per agent run, for audit.
    Not parsed; tools just append.

Top-level API:
  - :class:`ProjectStateStore` — load / save / transaction
  - :class:`ProjectState` — root pydantic model
  - All enums and submodels (Feature, Task, VerifyRun, Issue, HumanGate, ...)
"""
from __future__ import annotations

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
    new_id,
)
from .store import (
    ProjectStateStore,
    StateConflictError,
    StateLockError,
)

__all__ = [
    "ComponentState",
    "Feature",
    "FeatureState",
    "HumanGate",
    "HumanGateState",
    "Issue",
    "IssueSeverity",
    "ProjectState",
    "ProjectStateStore",
    "StateConflictError",
    "StateLockError",
    "Task",
    "TaskState",
    "VerifyKind",
    "VerifyRun",
    "new_id",
]
