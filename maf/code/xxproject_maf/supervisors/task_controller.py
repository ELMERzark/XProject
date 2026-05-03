"""Single-task state machine: 5-attempt loop with verifier dispatch.

Per V2_overview.md section 5, a task goes through:

    while attempt < MAX_ATTEMPTS_PER_TASK:
        spec  = specialist.produce_spec(...)
        apply.apply(spec)                   <-- ADR-007 commit
        deterministic_verifiers.run()       <-- build / test / editor_boot
        apply.commit_marker(verify-result)
        if any deterministic verifier failed: continue
        if design_consistency_verifier configured and it failed: continue
        if task.requires_human_gate: human_gate.verify()
        return verified
    -> escalation: queue HumanGate, set task state HUMAN_GATE

This module implements that loop; the LLM glue that produces specs lives
in :mod:`.specialist` (still abstract in γ.1) and the verifiers came from
β. Apply is pluggable so tests can swap GitApplyLayer → FakeApplyLayer.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional, Sequence

from .. import paths as _paths
from ..memory import (
    HumanGateState,
    IssueSeverity,
    ProjectStateStore,
    Task,
    TaskState,
)
from ..tools import state as state_tool
from ..tools.context_collector import collect_public_api_context
from ..verifiers import (
    Verifier,
    VerifyContext,
    VerifyOutcome,
)
from .apply import ApplyLayer, ApplyResult, GitApplyLayer
from .specialist import AttemptContext, AttemptOutcome, Specialist, SpecialistResult


DEFAULT_MAX_ATTEMPTS = 5  # ADR-005


@dataclass(frozen=True)
class TaskExecutionResult:
    """Outcome of running ``run_one_task``."""

    task_id: str
    verified: bool                            # True if all verify gates passed
    attempts: tuple[AttemptOutcome, ...]
    blocked_by: str = ""                      # "specialist" / "deterministic" /
                                              # "design" / "human_gate" / "too_many_attempts"
    final_state: Optional[TaskState] = None    # what TaskState we left memory in


@dataclass
class TaskController:
    """Run the per-task 5-attempt loop.

    Constructor parameters wire up the dependencies. ``deterministic_verifiers``
    is a sequence in execution order (build first, then test, then editor_boot
    is the typical order). ``design_verifier`` and ``human_gate_verifier`` are
    optional — pass ``None`` to skip those gates.
    """

    specialist: Specialist
    apply: ApplyLayer
    deterministic_verifiers: Sequence[Verifier] = field(default_factory=tuple)
    design_verifier: Optional[Verifier] = None
    human_gate_verifier: Optional[Verifier] = None
    max_attempts: int = DEFAULT_MAX_ATTEMPTS
    store: Optional[ProjectStateStore] = None

    def __post_init__(self) -> None:
        if self.store is None:
            self.store = ProjectStateStore(_paths.MEMORY_FILE)

    # --- public entry ---

    def run_one_task(self, task_id: str) -> TaskExecutionResult:
        """Execute one task end-to-end. Updates memory state along the way."""
        task = self._load_task(task_id)
        attempts: list[AttemptOutcome] = []

        # Mark task in_progress (idempotent).
        self.store.update_task_state(task_id, TaskState.IN_PROGRESS)

        for attempt_n in range(1, self.max_attempts + 1):
            ctx = self._build_attempt_context(task, attempt_n, attempts)
            outcome = self._run_one_attempt(ctx)
            attempts.append(outcome)

            # V9.6: ATOMIC state transition. The pre-V9.6 code split this
            # into two ProjectStateStore transactions for the OK path (mark
            # IN_PROGRESS first, then VERIFIED), which left a window where
            # a TaskStop / crash between them stranded the task at
            # IN_PROGRESS with attempts=1 even though the actual work
            # (entity create + git commit) had completed. The next maf run
            # would then see IN_PROGRESS, re-run the same task, get
            # whatever per-task verifier verdict on the second pass, and
            # often eventually escalate to HUMAN_GATE attempts=N. Hit
            # multiple times during V9.x dev.
            #
            # Single transaction now: VERIFIED if ok, FAILING if not.
            # Same atomic operation that increments attempts.
            final_state = TaskState.VERIFIED if outcome.ok else TaskState.FAILING
            self.store.update_task_state(
                task_id,
                final_state,
                last_error=outcome.failure_summary or None,
                increment_attempts=True,
            )

            if outcome.ok:
                return TaskExecutionResult(
                    task_id=task_id,
                    verified=True,
                    attempts=tuple(attempts),
                    blocked_by="",
                    final_state=TaskState.VERIFIED,
                )
            # otherwise loop continues with prior_errors fed in next attempt

        # Exhausted budget — escalate.
        self._escalate(task_id, attempts)
        return TaskExecutionResult(
            task_id=task_id,
            verified=False,
            attempts=tuple(attempts),
            blocked_by="too_many_attempts",
            final_state=TaskState.HUMAN_GATE,
        )

    # --- per-attempt pipeline ---

    def _run_one_attempt(self, ctx: AttemptContext) -> AttemptOutcome:
        # 1. Specialist
        spec_result = self.specialist.produce_spec(ctx)
        if not spec_result.ok:
            return AttemptOutcome(
                attempt=ctx.attempt,
                specialist_summary=spec_result.refusal_reason or "(specialist refused)",
                files_written=(),
                commit_sha=None,
                verify_outcomes=(),
                ok=False,
                failure_stage="specialist",
                failure_summary=f"specialist refused: {spec_result.refusal_reason or 'no reason'}",
            )

        # 2. Apply (writes + ADR-007 work commit)
        apply_result = self.apply.apply(
            spec_result,
            task_id=ctx.task_id,
            attempt=ctx.attempt,
            max_attempts=ctx.max_attempts,
            kind="work",
        )
        if not apply_result.ok:
            return AttemptOutcome(
                attempt=ctx.attempt,
                specialist_summary=spec_result.summary,
                files_written=tuple(f.relative_path for f in apply_result.files_written),
                commit_sha=apply_result.commit_sha,
                verify_outcomes=(),
                ok=False,
                failure_stage="apply",
                failure_summary=apply_result.error or "apply failed",
            )

        # 3. Deterministic verifier loop (build, test, editor_boot, ...).
        verify_outcomes: list[VerifyOutcome] = []
        verify_ctx = VerifyContext(task_id=ctx.task_id)
        deterministic_failed = False
        for v in self.deterministic_verifiers:
            outcome = v.verify(verify_ctx)
            verify_outcomes.append(outcome)
            if not outcome.ok:
                deterministic_failed = True
                # Don't short-circuit — gather *all* deterministic verdicts in one
                # round so the next attempt's prior_errors gives the specialist
                # full context (a build error AND a test error need fixing together).

        # 4. Verify-result marker commit (ADR-007).
        verify_summary = self._format_verify_summary(verify_outcomes)
        self.apply.commit_marker(
            verify_summary,
            task_id=ctx.task_id,
            attempt=ctx.attempt,
            kind="verify-result",
        )

        if deterministic_failed:
            return AttemptOutcome(
                attempt=ctx.attempt,
                specialist_summary=spec_result.summary,
                files_written=tuple(f.relative_path for f in apply_result.files_written),
                commit_sha=apply_result.commit_sha,
                verify_outcomes=tuple(verify_outcomes),
                ok=False,
                failure_stage="deterministic",
                failure_summary=verify_summary,
            )

        # 5. Design verifier (LLM, optional).
        if self.design_verifier is not None:
            design_outcome = self.design_verifier.verify(verify_ctx)
            verify_outcomes.append(design_outcome)
            if not design_outcome.ok:
                return AttemptOutcome(
                    attempt=ctx.attempt,
                    specialist_summary=spec_result.summary,
                    files_written=tuple(f.relative_path for f in apply_result.files_written),
                    commit_sha=apply_result.commit_sha,
                    verify_outcomes=tuple(verify_outcomes),
                    ok=False,
                    failure_stage="design",
                    failure_summary=design_outcome.summary.splitlines()[0],
                )

        # 6. Human gate (optional).
        if self.human_gate_verifier is not None:
            gate_outcome = self.human_gate_verifier.verify(verify_ctx)
            verify_outcomes.append(gate_outcome)
            if not gate_outcome.ok:
                return AttemptOutcome(
                    attempt=ctx.attempt,
                    specialist_summary=spec_result.summary,
                    files_written=tuple(f.relative_path for f in apply_result.files_written),
                    commit_sha=apply_result.commit_sha,
                    verify_outcomes=tuple(verify_outcomes),
                    ok=False,
                    failure_stage="human_gate",
                    failure_summary=gate_outcome.summary.splitlines()[0],
                )

        # 7. All gates passed.
        return AttemptOutcome(
            attempt=ctx.attempt,
            specialist_summary=spec_result.summary,
            files_written=tuple(f.relative_path for f in apply_result.files_written),
            commit_sha=apply_result.commit_sha,
            verify_outcomes=tuple(verify_outcomes),
            ok=True,
        )

    # --- helpers ---

    def _build_attempt_context(
        self,
        task: Task,
        attempt: int,
        prior_attempts: list[AttemptOutcome],
    ) -> AttemptContext:
        prior_errors: tuple[str, ...] = ()
        prior_outcomes: tuple[VerifyOutcome, ...] = ()
        if prior_attempts:
            last = prior_attempts[-1]
            prior_errors = self._collect_prior_errors(last)
            prior_outcomes = last.verify_outcomes
        # Capture the *current* public API surface so this specialist sees
        # what previous tasks already committed (e.g. an EBus header from
        # an earlier task in the same feature). v6 fix for cross-task drift.
        public_api_snapshot = collect_public_api_context(_paths.PROJECT_ROOT)
        return AttemptContext(
            task_id=task.id,
            task_title=task.title,
            task_description=task.description,
            attempt=attempt,
            max_attempts=self.max_attempts,
            prior_errors=prior_errors,
            prior_outcomes=prior_outcomes,
            feature_id=task.feature_id,
            feature_text=self._lookup_feature_text(task.feature_id),
            specialist_role=task.specialist_role or "",
            public_api_snapshot=public_api_snapshot,
        )

    def _collect_prior_errors(self, outcome: AttemptOutcome) -> tuple[str, ...]:
        """Flatten verify_outcomes' errors into one list for the next prompt."""
        merged: list[str] = []
        for vo in outcome.verify_outcomes:
            if not vo.ok:
                merged.extend(vo.errors)
        if outcome.failure_summary and not merged:
            merged.append(outcome.failure_summary)
        return tuple(merged)

    def _lookup_feature_text(self, feature_id: str) -> str:
        if not feature_id:
            return ""
        for f in self.store.load().features:
            if f.id == feature_id:
                return f.text
        return ""

    def _format_verify_summary(self, outcomes: list[VerifyOutcome]) -> str:
        """One-line marker for the verify-result commit."""
        if not outcomes:
            return "no deterministic verifiers configured"
        bits = []
        for vo in outcomes:
            tag = "PASS" if vo.ok else "FAIL"
            bits.append(f"{vo.kind.value}={tag}")
        return ", ".join(bits)

    def _load_task(self, task_id: str) -> Task:
        for t in self.store.load().tasks:
            if t.id == task_id:
                return t
        raise KeyError(f"task not found: {task_id}")

    def _escalate(self, task_id: str, attempts: list[AttemptOutcome]) -> None:
        """Final attempts-exhausted action: ADR-007 summary commit + queue HumanGate.

        We deliberately enqueue a gate via the store API rather than running
        the HumanGateVerifier here — escalation is asynchronous; the user
        will answer via CLI on their own time, and γ.2+ supervisors decide
        what to do with the answer. Phase γ.1 just gets the question into
        the queue and marks the task HUMAN_GATE.
        """
        summary = self._format_failed_summary(attempts)
        # ADR-007 failed-summary commit.
        self.apply.commit_marker(
            summary,
            task_id=task_id,
            kind="failed-summary",
        )
        # Queue the gate for human review.
        evidence = self._evidence_paths_for(task_id)
        state_tool.request_human_gate(
            task_id,
            question=(
                f"Task {task_id}: {self.max_attempts} attempts exhausted. "
                f"Last failure: {attempts[-1].failure_summary if attempts else '(no attempts)'}"
            ),
            options=("retry", "skip", "edit-and-resume"),
            evidence_paths=evidence,
        )
        self.store.update_task_state(task_id, TaskState.HUMAN_GATE, last_error=summary)
        self.store.open_issue(
            source="TaskController",
            severity=IssueSeverity.ERROR,
            summary=f"task {task_id} exhausted {self.max_attempts} attempts; awaiting human gate",
            task_id=task_id,
        )

    def _format_failed_summary(self, attempts: list[AttemptOutcome]) -> str:
        if not attempts:
            return "no attempts recorded"
        last = attempts[-1]
        return (
            f"{self.max_attempts} attempts exhausted. last stage: {last.failure_stage}; "
            f"last error: {last.failure_summary[:120]}"
        )

    def _evidence_paths_for(self, task_id: str) -> tuple[str, ...]:
        """Best-effort: find any verify_run artifacts_dir entries for this task."""
        paths: list[str] = []
        for vr in self.store.load().verify_runs:
            if vr.task_id == task_id and vr.artifacts_dir:
                paths.append(vr.artifacts_dir)
        return tuple(paths[-10:])  # cap at 10 most recent
