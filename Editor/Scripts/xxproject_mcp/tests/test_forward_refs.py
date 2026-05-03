"""V9.4 forward-ref tests — ``{{op[N].field}}`` substitution in
mcp_batch ops, plus end-to-end via ``_run_batch``."""
from __future__ import annotations

import pytest

from xxproject_mcp.maf_pump import (
    RefResolutionError,
    _resolve_refs,
    _run_batch,
)
from xxproject_mcp.registry import mcp_tool


def _result_record(op_index: int, value: dict) -> dict:
    """Mock the shape of an entry in results_by_index."""
    return {"op_index": op_index, "ok": True, "result": value}


# --- _resolve_refs primitives ---


def test_resolve_no_refs_passes_through():
    args = {"name": "Cube", "position": [1, 2, 3]}
    out = _resolve_refs(args, results_by_index={}, current_op_index=0)
    assert out == args


def test_resolve_full_string_match_preserves_type(fake_azlmbr):
    """A value that's ENTIRELY one ref returns the substituted value
    with its original type — string, int, dict, whatever."""
    results = {0: _result_record(0, {"entity_id": "12345", "count": 7})}
    out = _resolve_refs(
        {"parent_id": "{{op[0].entity_id}}", "n": "{{op[0].count}}"},
        results_by_index=results, current_op_index=1,
    )
    assert out == {"parent_id": "12345", "n": 7}    # 7 stayed int


def test_resolve_embedded_ref_concats_as_string():
    results = {0: _result_record(0, {"entity_id": "12345"})}
    out = _resolve_refs(
        {"label": "child-of-{{op[0].entity_id}}-suffix"},
        results_by_index=results, current_op_index=1,
    )
    assert out == {"label": "child-of-12345-suffix"}


def test_resolve_walks_into_nested_dict():
    results = {0: _result_record(0, {"entity_id": "abc"})}
    out = _resolve_refs(
        {"args": {"inner": {"deep": "{{op[0].entity_id}}"}}},
        results_by_index=results, current_op_index=1,
    )
    assert out == {"args": {"inner": {"deep": "abc"}}}


def test_resolve_walks_into_lists():
    results = {0: _result_record(0, {"entity_id": "X"})}
    out = _resolve_refs(
        {"items": ["a", "{{op[0].entity_id}}", "b"]},
        results_by_index=results, current_op_index=1,
    )
    assert out == {"items": ["a", "X", "b"]}


def test_resolve_handles_whitespace_in_ref():
    """LLM might emit ``{{ op[0].entity_id }}`` with spaces — we accept."""
    results = {0: _result_record(0, {"entity_id": "X"})}
    out = _resolve_refs(
        "{{ op[0].entity_id }}",
        results_by_index=results, current_op_index=1,
    )
    assert out == "X"


def test_resolve_skips_non_string_scalars():
    """Numbers, bools, None pass through unchanged."""
    out = _resolve_refs(
        {"count": 42, "flag": True, "x": None, "f": 1.5},
        results_by_index={}, current_op_index=0,
    )
    assert out == {"count": 42, "flag": True, "x": None, "f": 1.5}


# --- error paths ---


def test_resolve_self_ref_raises():
    """An op cannot reference itself — would never make sense."""
    with pytest.raises(RefResolutionError, match="references itself"):
        _resolve_refs(
            {"parent_id": "{{op[1].entity_id}}"},
            results_by_index={}, current_op_index=1,
        )


def test_resolve_forward_ref_raises():
    """An op cannot reference an op that hasn't run yet."""
    with pytest.raises(RefResolutionError, match="has not run yet"):
        _resolve_refs(
            {"parent_id": "{{op[5].entity_id}}"},
            results_by_index={0: _result_record(0, {"entity_id": "X"})},
            current_op_index=1,
        )


def test_resolve_failed_op_ref_raises():
    """If op[N] failed, ref to its result raises."""
    results = {0: {"op_index": 0, "ok": False, "error": "tool failed"}}
    with pytest.raises(RefResolutionError, match="did not return a successful result"):
        _resolve_refs(
            {"parent_id": "{{op[0].entity_id}}"},
            results_by_index=results, current_op_index=1,
        )


def test_resolve_missing_field_raises():
    """Field not in the result dict → raise with helpful "available" hint."""
    results = {0: _result_record(0, {"entity_id": "X", "name": "N"})}
    with pytest.raises(RefResolutionError, match="not in the result"):
        _resolve_refs(
            {"x": "{{op[0].nonexistent}}"},
            results_by_index=results, current_op_index=1,
        )


def test_resolve_non_dict_result_raises():
    results = {0: {"op_index": 0, "ok": True, "result": "not-a-dict"}}
    with pytest.raises(RefResolutionError, match="is not a dict"):
        _resolve_refs(
            {"x": "{{op[0].entity_id}}"},
            results_by_index=results, current_op_index=1,
        )


# --- _run_batch integration ---


@pytest.fixture
def fake_tools(fake_azlmbr):
    """Register two fake tools that record their args + return predictable
    EntityId-shaped results so the batch runner can be tested end-to-end."""
    calls: list[dict] = []

    @mcp_tool("test_create", summary="fake create — returns synthetic entity_id")
    def _create(args: dict) -> dict:
        calls.append({"tool": "test_create", "args": args})
        # Synthesize an "entity_id" so the next op can ref it.
        return {"entity_id": f"E{len(calls)}", "name": args.get("name", "?")}

    @mcp_tool("test_record", summary="fake record — just stores args, no return value")
    def _record(args: dict) -> dict:
        calls.append({"tool": "test_record", "args": args})
        return {"applied": True}

    return calls


def test_batch_resolves_parent_id_from_prior_op(fake_tools):
    """The canonical V9.4 use case: op[0] creates parent, op[1] creates
    child with parent_id = op[0].entity_id."""
    ops = [
        {"tool": "test_create", "args": {"name": "Parent"}},
        {"tool": "test_create", "args": {
            "name": "Child", "parent_id": "{{op[0].entity_id}}",
        }},
    ]
    count, failed_at, results = _run_batch(ops)
    assert count == 2
    assert failed_at is None
    # op[1] received resolved parent_id = op[0].entity_id = "E1"
    assert fake_tools[1]["args"]["parent_id"] == "E1"
    # Audit: resolved_args present on op[1] (since substitution happened)
    assert results[1]["resolved_args"]["parent_id"] == "E1"


def test_batch_no_resolved_args_when_no_refs(fake_tools):
    """Audit field only added when a substitution actually happened."""
    ops = [
        {"tool": "test_create", "args": {"name": "Solo"}},
    ]
    _, _, results = _run_batch(ops)
    assert "resolved_args" not in results[0]


def test_batch_three_children_under_one_spawner(fake_tools):
    """Spawner + 3 trigger volumes — V9.4 motivating example."""
    ops = [
        {"tool": "test_create", "args": {"name": "Spawner"}},
        {"tool": "test_create", "args": {"name": "T1", "parent_id": "{{op[0].entity_id}}"}},
        {"tool": "test_create", "args": {"name": "T2", "parent_id": "{{op[0].entity_id}}"}},
        {"tool": "test_create", "args": {"name": "T3", "parent_id": "{{op[0].entity_id}}"}},
    ]
    count, failed_at, _ = _run_batch(ops)
    assert count == 4
    assert failed_at is None
    # All three children pointed at op[0].entity_id ("E1")
    for i in (1, 2, 3):
        assert fake_tools[i]["args"]["parent_id"] == "E1"


def test_batch_ref_chain(fake_tools):
    """op[2] can ref op[1] which itself was created with a ref to op[0]."""
    ops = [
        {"tool": "test_create", "args": {"name": "A"}},
        {"tool": "test_create", "args": {"name": "B", "parent_id": "{{op[0].entity_id}}"}},
        {"tool": "test_create", "args": {"name": "C", "parent_id": "{{op[1].entity_id}}"}},
    ]
    _run_batch(ops)
    # E1 = op[0], E2 = op[1] (B parented under A), E3 = op[2] (C parented under B)
    assert fake_tools[1]["args"]["parent_id"] == "E1"
    assert fake_tools[2]["args"]["parent_id"] == "E2"


def test_batch_unresolvable_ref_fails_at_that_op(fake_tools):
    """Bad ref → that op fails, batch stops, prior ops keep their results."""
    ops = [
        {"tool": "test_create", "args": {"name": "Good"}},
        {"tool": "test_create", "args": {"name": "Bad", "parent_id": "{{op[99].entity_id}}"}},
        {"tool": "test_create", "args": {"name": "NeverReached"}},
    ]
    count, failed_at, results = _run_batch(ops)
    assert count == 2    # op[0] OK, op[1] fail, op[2] never ran
    assert failed_at == 1
    assert results[0]["ok"] is True
    assert results[1]["ok"] is False
    assert "forward-ref resolution failed" in results[1]["error"]
    assert "op[99]" in results[1]["error"]


def test_batch_self_ref_fails():
    """Self-ref should error before tool dispatch."""
    @mcp_tool("must_not_run", summary="never invoked")
    def _never(args):
        raise AssertionError("must not be invoked when self-ref errors")
    ops = [
        {"tool": "must_not_run", "args": {"x": "{{op[0].entity_id}}"}},
    ]
    count, failed_at, results = _run_batch(ops)
    assert failed_at == 0
    assert "references itself" in results[0]["error"]
