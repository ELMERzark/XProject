"""Tests for TaskController state machine.

Strategy: drive the controller with FakeSpecialist + FakeApplyLayer +
mock verifiers. Every test verifies (a) memory state transitions and
(b) AttemptOutcome / TaskExecutionResult fields.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Sequence

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import (
    HumanGateState,
    IssueSeverity,
    ProjectStateStore,
    TaskState,
    VerifyKind,
)
from xxproject_maf.supervisors import (
    FakeApplyLayer,
    FakeSpecialist,
    SpecialistResult,
    TaskController,
)
from xxproject_maf.verifiers import (
    Verifier,
    VerifyContext,
    VerifyOutcome,
)


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _seed(title: str = "implement player") -> tuple[str, str]:
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("F text")
    t = s.add_task(f.id, title=title, description="desc")
    return f.id, t.id


# --- mock verifier ---


class _ScriptedVerifier(Verifier):
    """Returns canned VerifyOutcomes from a queue."""

    def __init__(self, kind: VerifyKind, outcomes: Sequence[bool], errors_per_call: Sequence[Sequence[str]] = ()):
        super().__init__(store=None)
        self._kind = kind
        self._outcomes = list(outcomes)
        self._errors = [tuple(e) for e in errors_per_call] or [() for _ in outcomes]
        self._calls = 0

    KIND = VerifyKind.BUILD  # default; overridden via instance

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        idx = self._calls
        self._calls += 1
        if idx >= len(self._outcomes):
            ok = self._outcomes[-1]
            errors = self._errors[-1]
        else:
            ok = self._outcomes[idx]
            errors = self._errors[idx] if idx < len(self._errors) else ()
        run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self._kind,
            ok=ok,
            errors=list(errors),
        )
        return VerifyOutcome(
            ok=ok,
            kind=self._kind,
            verify_run_id=run.id,
            errors=tuple(errors),
            artifacts_dir=None,
            summary=("PASS" if ok else "FAIL"),
            elapsed_sec=0.01,
        )


def _verifier(kind: VerifyKind, outcomes, errors_per_call=()) -> _ScriptedVerifier:
    v = _ScriptedVerifier(kind, outcomes, errors_per_call)
    v._kind = kind
    return v


# --- happy path ---


def test_first_attempt_passes_all_gates():
    _, task_id = _seed()
    spec = SpecialistResult(files=(("Gem/Source/A.h", "x"),), summary="add A")
    controller = TaskController(
        specialist=FakeSpecialist([spec]),
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [True]), _verifier(VerifyKind.PYTHON_TEST, [True])],
    )
    result = controller.run_one_task(task_id)
    assert result.verified is True
    assert len(result.attempts) == 1
    assert result.attempts[0].ok is True
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    task = next(t for t in state.tasks if t.id == task_id)
    assert task.state is TaskState.VERIFIED


# --- attempt-2 success after attempt-1 build failure ---


def test_failed_build_then_pass_on_attempt_2():
    _, task_id = _seed()
    spec_v1 = SpecialistResult(files=(("Gem/Source/A.h", "buggy"),), summary="add A v1")
    spec_v2 = SpecialistResult(files=(("Gem/Source/A.h", "fixed"),), summary="fix include")
    fake_specialist = FakeSpecialist([spec_v1, spec_v2])
    controller = TaskController(
        specialist=fake_specialist,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[
            _verifier(VerifyKind.BUILD, [False, True], errors_per_call=[("C2039 Vector3",), ()]),
            _verifier(VerifyKind.PYTHON_TEST, [True, True]),
        ],
    )
    result = controller.run_one_task(task_id)
    assert result.verified is True
    assert len(result.attempts) == 2
    # Attempt 2's context should have prior_errors carrying C2039.
    ctx_2 = fake_specialist.history[1]
    assert any("C2039" in e for e in ctx_2.prior_errors)


# --- exhaust all 5 attempts -> escalate ---


def test_all_attempts_fail_escalates():
    _, task_id = _seed()
    fake = FakeSpecialist(
        [SpecialistResult(files=(("Gem/Source/A.h", str(i)),), summary=f"v{i}") for i in range(1, 6)]
    )
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [False]*5, [("err",)] * 5)],
        max_attempts=5,
    )
    result = controller.run_one_task(task_id)
    assert result.verified is False
    assert result.blocked_by == "too_many_attempts"
    assert len(result.attempts) == 5

    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    task = next(t for t in state.tasks if t.id == task_id)
    assert task.state is TaskState.HUMAN_GATE
    # Escalation queued a gate.
    pending = [g for g in state.human_gate_pending if g.state is HumanGateState.PENDING]
    assert len(pending) == 1
    assert "5 attempts exhausted" in pending[0].question
    # And opened an issue.
    open_issues = [i for i in state.issues if i.open]
    assert any("exhausted 5 attempts" in i.summary for i in open_issues)


# --- design verifier failure forces refine ---


def test_design_verifier_failure_triggers_refine():
    _, task_id = _seed()
    fake = FakeSpecialist([
        SpecialistResult(files=(("a", "v1"),), summary="v1"),
        SpecialistResult(files=(("a", "v2"),), summary="v2"),
    ])
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [True, True])],
        design_verifier=_verifier(
            VerifyKind.DESIGN_CONSISTENCY,
            [False, True],
            errors_per_call=[("missing roll mechanic",), ()],
        ),
    )
    result = controller.run_one_task(task_id)
    assert result.verified
    assert len(result.attempts) == 2
    assert result.attempts[0].failure_stage == "design"
    # Attempt 2 saw the prior error.
    ctx2 = fake.history[1]
    assert any("missing roll" in e for e in ctx2.prior_errors)


# --- specialist refusal counts as attempt failure ---


def test_specialist_refusal_records_attempt_failure_and_continues():
    _, task_id = _seed()
    fake = FakeSpecialist([
        SpecialistResult(ok=False, refusal_reason="task too vague"),
        SpecialistResult(files=(("a", "ok"),), summary="ok"),
    ])
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [True, True])],
    )
    result = controller.run_one_task(task_id)
    assert result.verified
    assert result.attempts[0].failure_stage == "specialist"
    assert "task too vague" in result.attempts[0].failure_summary


# --- empty deterministic verifier list short-circuits to design / human gate ---


def test_no_deterministic_verifiers_advances_to_design():
    _, task_id = _seed()
    fake = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="s")])
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[],
        design_verifier=_verifier(VerifyKind.DESIGN_CONSISTENCY, [True]),
    )
    result = controller.run_one_task(task_id)
    assert result.verified


# --- human gate failure ---


def test_human_gate_rejection_fails_attempt():
    _, task_id = _seed()
    fake = FakeSpecialist([
        SpecialistResult(files=(("a", "x"),), summary="s"),
        SpecialistResult(files=(("a", "y"),), summary="s2"),
    ])
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [True, True])],
        human_gate_verifier=_verifier(
            VerifyKind.HUMAN_GATE, [False, True],
            errors_per_call=[("user said no",), ()],
        ),
    )
    result = controller.run_one_task(task_id)
    assert result.verified
    assert result.attempts[0].failure_stage == "human_gate"


# --- task state lifecycle ---


def test_task_state_transitions_through_lifecycle():
    _, task_id = _seed()
    fake = FakeSpecialist([
        SpecialistResult(files=(("a", "x"),), summary="s"),
        SpecialistResult(files=(("a", "y"),), summary="s2"),
    ])
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [False, True], [("e",), ()])],
    )
    result = controller.run_one_task(task_id)
    assert result.verified
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    task = next(t for t in state.tasks if t.id == task_id)
    # Task ends VERIFIED, attempts = 2.
    assert task.state is TaskState.VERIFIED
    assert task.attempts == 2
    # last_error should hold something from attempt 1's failure.
    # (controller only sets last_error on failure attempts; final pass leaves prior value)
    # We don't assert exact content because last_error is whatever the failed attempt's summary was.


# --- apply failure mid-flight ---


def test_apply_failure_records_attempt_failure():
    _, task_id = _seed()
    fake = FakeSpecialist([
        SpecialistResult(files=(("a", "x"),), summary="v1"),
        SpecialistResult(files=(("a", "x"),), summary="v2"),
    ])

    class _BrokenApply(FakeApplyLayer):
        def __init__(self):
            super().__init__()
            self._calls = 0
        def apply(self, *a, **kw):
            self._calls += 1
            if self._calls == 1:
                from xxproject_maf.supervisors.apply import ApplyResult
                return ApplyResult(ok=False, files_written=(), commit_sha=None,
                                   commit_message=None, error="disk full")
            return super().apply(*a, **kw)

    controller = TaskController(
        specialist=fake,
        apply=_BrokenApply(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [True])],
    )
    result = controller.run_one_task(task_id)
    assert result.attempts[0].failure_stage == "apply"
    assert "disk full" in result.attempts[0].failure_summary


# --- AttemptContext content sanity ---


def test_attempt_context_carries_feature_and_task_info():
    fid, task_id = _seed(title="implement Player")
    fake = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="s")])
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [True])],
    )
    controller.run_one_task(task_id)
    ctx = fake.history[0]
    assert ctx.task_id == task_id
    assert ctx.task_title == "implement Player"
    assert ctx.feature_id == fid
    assert ctx.feature_text == "F text"


# --- unknown task id ---


def test_unknown_task_id_raises_keyerror():
    fake = FakeSpecialist([SpecialistResult()])
    controller = TaskController(
        specialist=fake,
        apply=FakeApplyLayer(),
        deterministic_verifiers=[_verifier(VerifyKind.BUILD, [True])],
    )
    with pytest.raises(KeyError, match="task not found"):
        controller.run_one_task("T_DNE")
