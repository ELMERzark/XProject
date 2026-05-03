"""Shared types for the L4 verifier layer.

Why isn't this an agent-framework agent class? Because four out of five
verifiers (Build / Test / EditorBoot / HumanGate) don't need a language
model — they call deterministic tools and bookkeep the result. Wrapping
them in an LLM agent only adds tokens, latency, and one more place for
hallucinations to creep in. The one that DOES use an LLM
(DesignConsistencyVerifier, beta.3) will hold its own agent_framework
agent internally and still expose the same :class:`Verifier` surface.

Contract:
  - ``verify(ctx)`` returns a :class:`VerifyOutcome` synchronously.
  - The verifier is responsible for writing a :class:`VerifyRun` record
    into the project state machine via the injected store, and for
    opening an issue per failure when ``open_issues_on_failure=True``.
  - Verifiers MUST NOT mutate task state — that's the supervisor's job.
    They report; supervisors decide.

This separation is what lets beta wire verifiers in observe-only mode
without wrenching the (still nonexistent) outer loop.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from ..memory import ProjectStateStore, VerifyKind
from .. import paths as _paths


@dataclass(frozen=True)
class VerifyContext:
    """Inputs every verifier needs.

    Kept narrow on purpose: anything verifier-specific (build target,
    pytest filter, log_to override) lives on the verifier instance, not
    in this struct. Adding fields here means EVERY verifier has to
    consider them, so we keep it tight.

    ``feature_id`` and ``feature_baseline_ref`` are populated when a
    verifier runs at *feature-end* (after every task in the feature
    finished); ``MainLoop`` snapshots ``git rev-parse HEAD`` before
    processing the feature into ``feature_baseline_ref`` so verifiers
    that want a "did anything cpp-shaped change in this whole feature"
    gate (EditorBootVerifier in particular) can do
    ``git diff <ref>..HEAD --name-only`` without the supervisor having
    to track per-task diffs. Both default to ``None`` so per-task
    callers (TaskController) don't have to think about them.
    """

    task_id: str
    project_root: Path = field(default_factory=lambda: _paths.PROJECT_ROOT)
    open_issues_on_failure: bool = True
    feature_id: Optional[str] = None
    feature_baseline_ref: Optional[str] = None


@dataclass(frozen=True)
class VerifyOutcome:
    """One verifier's report. Compatible across all verifier kinds."""

    ok: bool
    kind: VerifyKind
    verify_run_id: str
    errors: tuple[str, ...]      # short summaries (file:line code: msg) — first 10 max
    artifacts_dir: Optional[str]  # path to maf/reports/<kind>/<task>/<ts>/
    summary: str                  # human-readable / prompt-ready text
    elapsed_sec: float = 0.0


class Verifier(ABC):
    """Abstract base for all verifiers. Subclasses set ``KIND`` + implement ``verify``."""

    KIND: VerifyKind  # set by subclass; matches memory.VerifyKind enum

    def __init__(self, *, store: Optional[ProjectStateStore] = None) -> None:
        # Late binding so tests that mutate paths.MEMORY_FILE pick up the new
        # location without re-importing.
        self._store_override = store

    @property
    def store(self) -> ProjectStateStore:
        if self._store_override is not None:
            return self._store_override
        return ProjectStateStore(_paths.MEMORY_FILE)

    @abstractmethod
    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        """Run this verifier against ``ctx``; return its report."""
        raise NotImplementedError


def trim_errors(items: list[str], *, limit: int = 10) -> tuple[str, ...]:
    """Trim a long error list down to ``limit`` entries with a "+ N more" tail.

    Used by every verifier so verify_run records don't explode into multi-MB
    text when the tool reports thousands of identical compile errors.
    """
    if len(items) <= limit:
        return tuple(items)
    head = list(items[: limit - 1])
    head.append(f"... + {len(items) - (limit - 1)} more")
    return tuple(head)
