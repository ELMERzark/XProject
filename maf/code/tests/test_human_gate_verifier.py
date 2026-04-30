"""Tests for HumanGateVerifier.

The poll loop is driven by ``sleep_fn`` which we inject in tests. The hook
is invoked in place of ``time.sleep``; we use it to mutate gate state
between polls so we can simulate "user answered after 3 polls" without
threading or real waits.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import HumanGateState, IssueSeverity, ProjectStateStore, VerifyKind
from xxproject_maf.verifiers import HumanGateVerifier, VerifyContext


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _seed_task() -> str:
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("F")
    return s.add_task(f.id, title="ship cube prototype").id


def _make_sleep_that_answers_on(call_no: int, answer: str) -> Callable[[float], None]:
    """Build a sleep_fn that, on the Nth call, finds the latest pending gate
    and writes ``answer`` to it (simulating a user). All other calls no-op."""
    state = {"calls": 0}

    def fake_sleep(_seconds: float) -> None:
        state["calls"] += 1
        if state["calls"] == call_no:
            store = ProjectStateStore(_paths.MEMORY_FILE)
            data = store.load()
            for g in data.human_gate_pending:
                if g.state is HumanGateState.PENDING:
                    store.answer_human_gate(g.id, answer)
                    return

    return fake_sleep


def _no_sleep(_seconds: float) -> None:
    pass


# --- happy path: affirmative answer ---


def test_yes_answer_passes():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=2, answer="yes")
    verifier = HumanGateVerifier(
        question="ship M1?",
        timeout_sec=10.0,
        poll_interval_sec=0.01,
        sleep_fn=sleep_fn,
    )
    out = verifier.verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert "APPROVED" in out.summary
    assert "yes" in out.summary


def test_chinese_affirmative_passes():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="通过")
    out = HumanGateVerifier(
        question="ok?", timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert "APPROVED" in out.summary


def test_lgtm_substring_match_passes():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="LGTM, ship it")
    out = HumanGateVerifier(
        question="ok?", timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is True


# --- negative path ---


def test_no_answer_rejected():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="no")
    out = HumanGateVerifier(
        question="ship?", timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "REJECTED" in out.summary
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    assert len(issues) == 1
    assert issues[0].severity is IssueSeverity.ERROR
    assert issues[0].source == "HumanGateVerifier"


def test_chinese_negative_rejected():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="拒绝")
    out = HumanGateVerifier(
        question="ok?", timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "REJECTED" in out.summary


# --- unclassified answer ---


def test_unclassified_answer_passes_with_warning():
    """User said something — supervisor decides. Default ok=True with the
    raw answer surfaced in errors[]."""
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="please double check the parry timing")
    out = HumanGateVerifier(
        question="ok?", timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert "unclassified" in out.summary
    assert any("parry timing" in e for e in out.errors)
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    # No issue opened on unclassified — supervisor decides whether the answer is gating.
    assert [i for i in state.issues if i.open] == []


# --- timeout ---


def test_timeout_sets_state_and_fails():
    task_id = _seed_task()
    # Never answer.
    out = HumanGateVerifier(
        question="ok?",
        timeout_sec=0.05,    # actual elapsed-time budget; deadline checked after each sleep
        poll_interval_sec=0.001,
        sleep_fn=_no_sleep,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "TIMEOUT" in out.summary
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    # Gate state flipped to TIMEOUT.
    timeout_gates = [g for g in state.human_gate_pending if g.state is HumanGateState.TIMEOUT]
    assert len(timeout_gates) == 1
    # Issue opened on timeout.
    issues = [i for i in state.issues if i.open]
    assert len(issues) == 1
    assert "timed out" in issues[0].summary


def test_timeout_open_issues_disabled_by_ctx():
    task_id = _seed_task()
    HumanGateVerifier(
        question="ok?", timeout_sec=0.05, poll_interval_sec=0.001, sleep_fn=_no_sleep,
    ).verify(VerifyContext(task_id=task_id, open_issues_on_failure=False))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert [i for i in state.issues if i.open] == []
    # Gate still marked timeout regardless of issue policy.
    timeout_gates = [g for g in state.human_gate_pending if g.state is HumanGateState.TIMEOUT]
    assert len(timeout_gates) == 1


# --- artifacts dir / verify_run plumbing ---


def test_verify_run_recorded_with_artifacts_dir():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="yes")
    out = HumanGateVerifier(
        question="ok?", timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    runs = [r for r in state.verify_runs if r.id == out.verify_run_id]
    assert len(runs) == 1
    assert runs[0].kind is VerifyKind.HUMAN_GATE
    assert runs[0].ok is True
    assert out.artifacts_dir is not None
    # Should point at the human_gate report directory.
    assert "human_gate" in out.artifacts_dir.replace("\\", "/")


# --- abort path: empty question ---


def test_empty_question_aborts():
    task_id = _seed_task()
    out = HumanGateVerifier(question="   ").verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "CONFIG_ERROR" in out.summary
    assert "empty" in str(out.errors).lower()


# --- options + evidence forwarded to gate ---


def test_options_and_evidence_forwarded_to_gate():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="yes")
    HumanGateVerifier(
        question="手感如何？",
        options=("yes", "no", "需要调整"),
        evidence_paths=("maf/reports/editor_boot/T1/full.log",),
        timeout_sec=5.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    gate = state.human_gate_pending[-1]
    assert "需要调整" in gate.options
    assert "maf/reports/editor_boot/T1/full.log" in gate.evidence_paths


# --- pre-existing TIMEOUT state respected ---


def test_already_timeout_gate_returns_timeout_outcome():
    """If somehow the gate is already TIMEOUT before our verify finishes
    polling (e.g. a parallel actor flipped it), we should report TIMEOUT
    rather than report PENDING-style behavior."""
    task_id = _seed_task()

    # On the first sleep, manually flip the gate to TIMEOUT (race scenario).
    def race(_s: float):
        store = ProjectStateStore(_paths.MEMORY_FILE)
        with store.transaction() as state:
            for g in state.human_gate_pending:
                if g.state is HumanGateState.PENDING:
                    g.state = HumanGateState.TIMEOUT
                    return

    out = HumanGateVerifier(
        question="ok?", timeout_sec=10.0, poll_interval_sec=0.001, sleep_fn=race,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "TIMEOUT" in out.summary


# --- KIND consistency ---


def test_kind_is_human_gate():
    assert HumanGateVerifier.KIND is VerifyKind.HUMAN_GATE


# --- custom dictionary ---


def test_custom_affirmative_dictionary():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="ship it")
    out = HumanGateVerifier(
        question="ok?",
        affirmative_answers=("ship it",),
        negative_answers=(),
        timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert "APPROVED" in out.summary


# --- summary content ---


def test_summary_includes_gate_id_and_answer():
    task_id = _seed_task()
    sleep_fn = _make_sleep_that_answers_on(call_no=1, answer="yes")
    out = HumanGateVerifier(
        question="ok?", timeout_sec=10.0, poll_interval_sec=0.01, sleep_fn=sleep_fn,
    ).verify(VerifyContext(task_id=task_id))
    assert "gate=" in out.summary
    assert "yes" in out.summary
