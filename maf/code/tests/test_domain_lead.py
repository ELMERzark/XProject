"""Tests for DomainLead (per-role specialist dispatcher)."""
from __future__ import annotations

import pytest

from xxproject_maf.supervisors import (
    AttemptContext,
    DomainLead,
    FakeSpecialist,
    SpecialistResult,
)


def _ctx(role: str = "", *, attempt: int = 1, task_id: str = "T1") -> AttemptContext:
    return AttemptContext(
        task_id=task_id,
        task_title="t",
        task_description="d",
        attempt=attempt,
        max_attempts=5,
        specialist_role=role,
    )


# --- routing ---


def test_routes_to_matching_role():
    a_specialist = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="A")])
    b_specialist = FakeSpecialist([SpecialistResult(files=(("b", "y"),), summary="B")])
    lead = DomainLead(specialists={"gameplay_programmer": a_specialist, "test_writer": b_specialist})
    out_a = lead.produce_spec(_ctx(role="gameplay_programmer"))
    assert out_a.summary == "A"
    out_b = lead.produce_spec(_ctx(role="test_writer", attempt=1))
    assert out_b.summary == "B"


def test_routes_history_records_role_task_attempt():
    a_specialist = FakeSpecialist(
        [SpecialistResult(files=(("a", "x"),), summary="ok")] * 5,
        on_extra_call="repeat_last",
    )
    lead = DomainLead(specialists={"gameplay_programmer": a_specialist})
    lead.produce_spec(_ctx(role="gameplay_programmer", task_id="T1", attempt=1))
    lead.produce_spec(_ctx(role="gameplay_programmer", task_id="T1", attempt=2))
    lead.produce_spec(_ctx(role="gameplay_programmer", task_id="T2", attempt=1))
    assert lead.history == [
        ("gameplay_programmer", "T1", 1),
        ("gameplay_programmer", "T1", 2),
        ("gameplay_programmer", "T2", 1),
    ]


# --- empty role uses default ---


def test_empty_role_uses_default():
    g = FakeSpecialist([SpecialistResult(files=(("g", "x"),), summary="generic")])
    lead = DomainLead(specialists={"generic": g})
    out = lead.produce_spec(_ctx(role=""))
    assert out.summary == "generic"
    # ctx forwarded into FakeSpecialist; the empty role stays empty (no fallback marker
    # because the request was "no preference", not "wanted X but missing").
    assert lead.history[0][0] == "generic"


# --- unknown role falls back to default + marks fallback ---


def test_unknown_role_falls_back_to_default_and_records_default_in_ctx():
    g = FakeSpecialist([SpecialistResult(files=(("g", "x"),), summary="generic")])
    lead = DomainLead(specialists={"generic": g})
    lead.produce_spec(_ctx(role="unknown_role"))
    # The specialist should have seen ctx.specialist_role = "generic" because
    # DomainLead rewrites it to the actual fallback role for the audit trail.
    assert g.history[0].specialist_role == "generic"


def test_history_records_default_role_for_unknown_request():
    g = FakeSpecialist([SpecialistResult(files=(("g", "x"),), summary="generic")])
    lead = DomainLead(specialists={"generic": g})
    lead.produce_spec(_ctx(role="unknown_role", task_id="T9"))
    # History should use the role we actually dispatched to (default), not
    # the requested-but-missing one.
    assert lead.history == [("generic", "T9", 1)]


# --- no match + no default → refusal ---


def test_no_match_no_default_refuses():
    a = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="A")])
    lead = DomainLead(specialists={"gameplay_programmer": a})  # no "generic"
    out = lead.produce_spec(_ctx(role="unknown_role"))
    assert out.ok is False
    assert "no specialist for role 'unknown_role'" in out.refusal_reason
    assert "gameplay_programmer" in out.refusal_reason


def test_empty_registry_refuses():
    lead = DomainLead(specialists={})
    out = lead.produce_spec(_ctx(role=""))
    assert out.ok is False
    assert "(none)" in out.refusal_reason


# --- specialist output is forwarded verbatim ---


def test_specialist_output_passes_through():
    refusal = SpecialistResult(ok=False, refusal_reason="LLM said no")
    a = FakeSpecialist([refusal])
    lead = DomainLead(specialists={"x": a})
    out = lead.produce_spec(_ctx(role="x"))
    assert out is refusal


# --- register + has_role ---


def test_register_adds_at_runtime():
    lead = DomainLead(specialists={})
    a = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="A")])
    lead.register("gameplay_programmer", a)
    assert lead.has_role("gameplay_programmer")
    out = lead.produce_spec(_ctx(role="gameplay_programmer"))
    assert out.summary == "A"


def test_register_replaces_existing():
    a1 = FakeSpecialist([SpecialistResult(files=(("a", "1"),), summary="v1")])
    a2 = FakeSpecialist([SpecialistResult(files=(("a", "2"),), summary="v2")])
    lead = DomainLead(specialists={"x": a1})
    lead.register("x", a2)
    out = lead.produce_spec(_ctx(role="x"))
    assert out.summary == "v2"


def test_register_rejects_empty_role():
    lead = DomainLead(specialists={})
    with pytest.raises(ValueError, match="must not be empty"):
        lead.register("", FakeSpecialist([SpecialistResult()]))


def test_known_roles_returns_sorted():
    lead = DomainLead(specialists={
        "z": FakeSpecialist([SpecialistResult()]),
        "a": FakeSpecialist([SpecialistResult()]),
        "m": FakeSpecialist([SpecialistResult()]),
    })
    assert lead.known_roles() == ("a", "m", "z")


# --- defensive copy of registry ---


def test_constructor_copies_registry():
    src = {"a": FakeSpecialist([SpecialistResult()])}
    lead = DomainLead(specialists=src)
    src["b"] = FakeSpecialist([SpecialistResult()])
    assert "b" not in lead.known_roles()


# --- specialist receives the ctx (including prior_errors) ---


def test_ctx_forwarded_to_specialist_with_prior_errors():
    a = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="A")])
    lead = DomainLead(specialists={"gameplay_programmer": a})
    ctx = AttemptContext(
        task_id="T1", task_title="t", task_description="d",
        attempt=2, max_attempts=5,
        prior_errors=("C2039",),
        specialist_role="gameplay_programmer",
    )
    lead.produce_spec(ctx)
    seen = a.history[0]
    assert seen.attempt == 2
    assert seen.prior_errors == ("C2039",)


# --- TaskController + DomainLead integration ---


def test_task_controller_reads_role_from_task_into_ctx(tmp_path, monkeypatch):
    """End-to-end: a Task with specialist_role='gameplay_programmer' should
    cause DomainLead to dispatch to that role's specialist, not the default."""
    from xxproject_maf import paths as _paths
    from xxproject_maf.memory import ProjectStateStore, VerifyKind
    from xxproject_maf.supervisors import (
        FakeApplyLayer, TaskController,
    )
    from xxproject_maf.verifiers import Verifier, VerifyContext, VerifyOutcome

    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        s = ProjectStateStore(_paths.MEMORY_FILE)
        f = s.append_feature("F1")
        t = s.add_task(f.id, title="implement Player", specialist_role="gameplay_programmer")

        class _Pass(Verifier):
            KIND = VerifyKind.BUILD
            def __init__(self):
                super().__init__(store=None)
            def verify(self, ctx: VerifyContext) -> VerifyOutcome:
                run = self.store.record_verify_run(ctx.task_id, self.KIND, True, errors=[])
                return VerifyOutcome(
                    ok=True, kind=self.KIND, verify_run_id=run.id,
                    errors=(), artifacts_dir=None, summary="PASS", elapsed_sec=0.0,
                )

        gp = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="gameplay")])
        ge = FakeSpecialist([SpecialistResult(files=(("a", "x"),), summary="generic")])
        lead = DomainLead(specialists={"gameplay_programmer": gp, "generic": ge})

        controller = TaskController(
            specialist=lead,
            apply=FakeApplyLayer(),
            deterministic_verifiers=[_Pass()],
        )
        controller.run_one_task(t.id)

        # gameplay_programmer specialist got called; generic did not.
        assert len(gp.history) == 1
        assert len(ge.history) == 0
        # And ctx into gp received the right role.
        assert gp.history[0].specialist_role == "gameplay_programmer"
        # DomainLead history records the dispatch correctly.
        assert lead.history == [("gameplay_programmer", t.id, 1)]
    finally:
        monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
        _paths.reload_from_env()