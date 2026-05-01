"""Tests for batch_run — the multi-op tool that makes large map building fast."""
from __future__ import annotations

from xxproject_mcp.registry import mcp_tool
from xxproject_mcp.tools.batch import batch_run


def _seed_tools():
    """Re-register ``batch_run`` (registry was reset by autouse fixture) +
    a couple of helper tools the batch tests will dispatch into."""
    mcp_tool("batch_run", requires_main_thread=True)(batch_run)

    @mcp_tool("echo")
    def echo(args): return args

    @mcp_tool("times2")
    def times2(args): return {"out": args["v"] * 2}

    @mcp_tool("boom")
    def boom(args): raise ValueError("intended boom")


def test_runs_each_op_in_order_and_returns_per_op_result():
    _seed_tools()
    out = batch_run({"ops": [
        {"tool": "echo",   "args": {"hi": "there"}},
        {"tool": "times2", "args": {"v": 21}},
    ]})
    assert out["count"] == 2
    assert out["failed_at"] is None
    assert out["results"][0] == {"ok": True, "result": {"hi": "there"}}
    assert out["results"][1] == {"ok": True, "result": {"out": 42}}


def test_stop_on_error_default_halts_at_first_failure():
    _seed_tools()
    out = batch_run({"ops": [
        {"tool": "echo",  "args": {}},
        {"tool": "boom",  "args": {}},
        {"tool": "echo",  "args": {"never": "ran"}},
    ]})
    # Only the first 2 ops have results — the 3rd was skipped.
    assert out["count"] == 2
    assert out["failed_at"] == 1
    assert out["results"][0]["ok"] is True
    assert out["results"][1]["ok"] is False
    assert "intended boom" in out["results"][1]["error"]


def test_continue_on_error_runs_all_ops():
    _seed_tools()
    out = batch_run({"ops": [
        {"tool": "echo",  "args": {"a": 1}},
        {"tool": "boom",  "args": {}},
        {"tool": "echo",  "args": {"b": 2}},
    ], "stop_on_error": False})
    assert out["count"] == 3
    assert out["failed_at"] == 1   # records the first failure index regardless
    assert out["results"][0]["ok"] is True
    assert out["results"][1]["ok"] is False
    assert out["results"][2]["ok"] is True
    assert out["results"][2]["result"] == {"b": 2}


def test_unknown_tool_in_op_recorded_as_error_at_index():
    _seed_tools()
    out = batch_run({"ops": [
        {"tool": "echo",       "args": {}},
        {"tool": "no_such",    "args": {}},
    ]})
    assert out["failed_at"] == 1
    assert "no such tool" in out["results"][1]["error"]


def test_op_missing_tool_field_clean_error():
    _seed_tools()
    out = batch_run({"ops": [
        {"args": {}},   # no 'tool'
    ]})
    assert out["count"] == 1
    assert out["failed_at"] == 0
    assert "missing 'tool'" in out["results"][0]["error"]


def test_op_args_not_object_clean_error():
    _seed_tools()
    out = batch_run({"ops": [
        {"tool": "echo", "args": "nope"},
    ]})
    assert out["failed_at"] == 0
    assert "'args' not an object" in out["results"][0]["error"]


def test_nested_batch_run_explicitly_refused():
    """Keeps semantics + error attribution simple."""
    _seed_tools()
    out = batch_run({"ops": [
        {"tool": "batch_run", "args": {"ops": []}},
    ]})
    assert out["failed_at"] == 0
    assert "nested" in out["results"][0]["error"].lower()


def test_empty_ops_list_returns_empty_results():
    _seed_tools()
    out = batch_run({"ops": []})
    assert out["count"] == 0
    assert out["failed_at"] is None
    assert out["results"] == []


def test_ops_must_be_list():
    _seed_tools()
    import pytest
    with pytest.raises(ValueError):
        batch_run({"ops": "not a list"})


def test_op_not_object_clean_error_with_index():
    _seed_tools()
    out = batch_run({"ops": ["not an object", {"tool": "echo", "args": {}}]})
    assert out["failed_at"] == 0
    assert "not an object" in out["results"][0]["error"]
