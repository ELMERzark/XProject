"""Tests for Specialist surface (FakeSpecialist scripted behavior + ABC)."""
from __future__ import annotations

import pytest

from xxproject_maf.supervisors.specialist import (
    AttemptContext,
    FakeSpecialist,
    Specialist,
    SpecialistResult,
)


def _ctx(attempt: int = 1) -> AttemptContext:
    return AttemptContext(
        task_id="T1", task_title="t", task_description="d",
        attempt=attempt, max_attempts=5,
    )


def test_specialist_is_abstract():
    with pytest.raises(TypeError):
        Specialist()  # type: ignore[abstract]


def test_fake_specialist_returns_canned_results():
    r1 = SpecialistResult(files=(("a.h", "x"),), summary="first")
    r2 = SpecialistResult(files=(("b.h", "y"),), summary="second")
    fake = FakeSpecialist([r1, r2])
    assert fake.produce_spec(_ctx(1)) is r1
    assert fake.produce_spec(_ctx(2)) is r2


def test_fake_specialist_records_history():
    fake = FakeSpecialist([SpecialistResult(summary="ok"), SpecialistResult(summary="ok")])
    fake.produce_spec(_ctx(1))
    fake.produce_spec(_ctx(2))
    assert len(fake.history) == 2
    assert fake.history[0].attempt == 1
    assert fake.history[1].attempt == 2


def test_fake_specialist_extra_call_raises_by_default():
    fake = FakeSpecialist([SpecialistResult(summary="only-one")])
    fake.produce_spec(_ctx(1))
    with pytest.raises(IndexError, match="out of scripted"):
        fake.produce_spec(_ctx(2))


def test_fake_specialist_repeat_last():
    only = SpecialistResult(summary="x")
    fake = FakeSpecialist([only], on_extra_call="repeat_last")
    assert fake.produce_spec(_ctx(1)) is only
    assert fake.produce_spec(_ctx(2)) is only
    assert fake.produce_spec(_ctx(3)) is only


def test_specialist_result_file_count():
    r = SpecialistResult(files=(("a", "x"), ("b", "y")))
    assert r.file_count == 2


def test_specialist_result_default_ok_true():
    r = SpecialistResult()
    assert r.ok is True
    assert r.refusal_reason == ""


def test_specialist_result_refusal():
    r = SpecialistResult(ok=False, refusal_reason="task too vague")
    assert r.ok is False
    assert r.refusal_reason == "task too vague"


def test_attempt_context_carries_prior_errors():
    from xxproject_maf.memory import VerifyKind
    from xxproject_maf.verifiers.base import VerifyOutcome
    prior = (
        VerifyOutcome(
            ok=False, kind=VerifyKind.BUILD, verify_run_id="V1",
            errors=("C2039 Vector3",), artifacts_dir=None, summary="FAIL", elapsed_sec=1.0,
        ),
    )
    ctx = AttemptContext(
        task_id="T1", task_title="t", task_description="d",
        attempt=2, max_attempts=5,
        prior_errors=("C2039 Vector3",), prior_outcomes=prior,
    )
    assert ctx.attempt == 2
    assert ctx.prior_errors == ("C2039 Vector3",)
    assert len(ctx.prior_outcomes) == 1
