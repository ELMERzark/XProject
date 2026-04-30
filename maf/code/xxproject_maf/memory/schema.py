"""Pydantic v2 schema for the MAF V2 project state machine.

Schema version: 2 (V1 is dead and was wiped from disk; no migration path).

Design notes:
  - Every entity has a stable string ``id`` produced by :func:`new_id`.
    IDs are ``"<prefix><random6>"`` — short enough to type, namespaced by
    prefix so logs are readable (F1uV3a, T8mYzc, V0pQrK, ...).
  - Timestamps are stored as ISO-8601 with timezone (UTC).
  - All enums use ``str`` subclassing so JSON round-trip is symmetric.
  - Lists and dicts default via ``Field(default_factory=...)`` to avoid the
    classic mutable-default trap.
  - The root :class:`ProjectState` carries a ``version`` field for future
    migrations; loaders refuse versions != 2 to surface drift early.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

# --- enums ---


class FeatureState(str, Enum):
    """Lifecycle of a top-level feature (one user request)."""

    PENDING = "pending"           # in queue, not yet decomposed
    IN_PROGRESS = "in_progress"   # at least one task started
    VERIFIED = "verified"         # all tasks verified
    BLOCKED = "blocked"           # at least one task in human_gate / failing


class TaskState(str, Enum):
    """Lifecycle of a single task (one work unit, atomic verify boundary)."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    VERIFIED = "verified"
    FAILING = "failing"           # an attempt failed, will retry (under MAX_ATTEMPTS_PER_TASK)
    BLOCKED = "blocked"           # generic blocker (e.g. dep not done)
    HUMAN_GATE = "human_gate"     # waiting for user decision


class VerifyKind(str, Enum):
    """What a verify run was checking. See V2_overview.md verify table for full list."""

    BUILD = "build"
    PYTHON_TEST = "python_test"
    EDITOR_BOOT = "editor_boot"
    DESIGN_CONSISTENCY = "design_consistency"
    HUMAN_GATE = "human_gate"
    LINT = "lint"
    MCP = "mcp"


class IssueSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class HumanGateState(str, Enum):
    PENDING = "pending"
    ANSWERED = "answered"
    TIMEOUT = "timeout"


# --- ID generation ---


_PREFIX_BY_KIND = {
    "feature": "F",
    "task": "T",
    "verify": "V",
    "issue": "I",
    "gate": "G",
}


def new_id(kind: str) -> str:
    """Generate a stable short id like ``F<6 chars>``.

    ``kind`` must be one of ``feature / task / verify / issue / gate``.
    Uses ``secrets.token_urlsafe`` for URL-safe random, then strips ``-_``
    to keep the IDs alphanumeric. Length 6 ≈ 56 bits of entropy after stripping
    — overkill for a single project but cheap.
    """
    if kind not in _PREFIX_BY_KIND:
        raise ValueError(f"unknown id kind: {kind!r}; expected one of {sorted(_PREFIX_BY_KIND)}")
    raw = secrets.token_urlsafe(8).replace("-", "").replace("_", "")
    return _PREFIX_BY_KIND[kind] + raw[:6]


def _utcnow_iso() -> str:
    """Current UTC time, ISO-8601 with offset (e.g. ``2026-04-30T13:50:00+00:00``)."""
    return datetime.now(timezone.utc).isoformat()


# --- submodels ---


class _Base(BaseModel):
    """Shared model config: forbid extras to catch typos early."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class Feature(_Base):
    """One user-facing requirement. Decomposes into tasks."""

    id: str = Field(default_factory=lambda: new_id("feature"))
    text: str                                              # user prompt verbatim
    state: FeatureState = FeatureState.PENDING
    created_at: str = Field(default_factory=_utcnow_iso)
    task_ids: list[str] = Field(default_factory=list)


class Task(_Base):
    """One atomic work unit with verify boundary."""

    id: str = Field(default_factory=lambda: new_id("task"))
    feature_id: str
    title: str                                             # short — ~80 chars
    description: str = ""                                  # long form, what to build
    state: TaskState = TaskState.PENDING
    owner_layer: str = ""                                  # e.g. "Gameplay" / "Systems"
    specialist_role: str = ""                              # which prompt in code/prompts/
    requires_human_gate: bool = False                      # if True, force gate before verified
    verify_run_ids: list[str] = Field(default_factory=list)
    attempts: int = 0                                      # incremented per fixer round
    last_error: Optional[str] = None                       # short summary, full trace in verify_runs
    commit_shas: list[str] = Field(default_factory=list)   # all auto-commits for this task
    created_at: str = Field(default_factory=_utcnow_iso)


class VerifyRun(_Base):
    """One invocation of a verifier (build / test / editor / design / etc)."""

    id: str = Field(default_factory=lambda: new_id("verify"))
    task_id: str
    kind: VerifyKind
    ok: bool
    errors: list[str] = Field(default_factory=list)        # short summaries
    artifacts_dir: Optional[str] = None                    # maf/reports/<kind>/<task_id>/<ts>/
    ts: str = Field(default_factory=_utcnow_iso)


class Issue(_Base):
    """An open problem flagged by a verifier or specialist that needs follow-up."""

    id: str = Field(default_factory=lambda: new_id("issue"))
    source: str                                            # e.g. "BuildVerifier" / "DesignConsistency"
    severity: IssueSeverity
    task_id: Optional[str] = None
    open: bool = True
    summary: str
    opened_at: str = Field(default_factory=_utcnow_iso)
    closed_at: Optional[str] = None


class HumanGate(_Base):
    """A user-blocking question + the eventual answer."""

    id: str = Field(default_factory=lambda: new_id("gate"))
    task_id: str
    question: str
    options: list[str] = Field(default_factory=list)        # optional multiple choice
    evidence_paths: list[str] = Field(default_factory=list) # screenshots, log excerpts, etc
    state: HumanGateState = HumanGateState.PENDING
    answer: Optional[str] = None
    answered_at: Optional[str] = None
    created_at: str = Field(default_factory=_utcnow_iso)


class ComponentState(_Base):
    """Per-AZ-Component bookkeeping (scaffold + future deepening passes)."""

    class_name: str
    module_id: str
    h_path: str
    cpp_path: str
    passes_completed: int = 0
    last_verified_at: Optional[str] = None
    last_verify_ok: Optional[bool] = None


# --- root ---


class ProjectState(_Base):
    """Top-level state machine persisted to ``maf/memory/project_state.json``."""

    version: int = 2
    features: list[Feature] = Field(default_factory=list)
    tasks: list[Task] = Field(default_factory=list)
    verify_runs: list[VerifyRun] = Field(default_factory=list)
    issues: list[Issue] = Field(default_factory=list)
    human_gate_pending: list[HumanGate] = Field(default_factory=list)
    component_state: dict[str, ComponentState] = Field(default_factory=dict)
    covered_modules: list[str] = Field(default_factory=list)
