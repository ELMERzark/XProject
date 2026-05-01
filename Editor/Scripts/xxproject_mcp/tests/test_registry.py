"""Tests for the @mcp_tool registry."""
from __future__ import annotations

import pytest

from xxproject_mcp.registry import (
    all_records,
    get_tool,
    list_tool_names,
    mcp_tool,
)


def test_register_and_lookup():
    @mcp_tool("foo", summary="does foo")
    def foo(args):
        return {"got": args}

    rec = get_tool("foo")
    assert rec is not None
    assert rec.name == "foo"
    assert rec.summary == "does foo"
    assert rec.fn({"x": 1}) == {"got": {"x": 1}}


def test_lookup_unknown_returns_none():
    assert get_tool("does_not_exist") is None


def test_list_tool_names_returns_sorted_snapshot():
    @mcp_tool("zulu")
    def _z(args): return None
    @mcp_tool("alpha")
    def _a(args): return None
    @mcp_tool("mike")
    def _m(args): return None
    assert list_tool_names() == ["alpha", "mike", "zulu"]


def test_re_registering_a_name_replaces_silently():
    """Dev iteration: re-importing a tool module shouldn't crash."""
    @mcp_tool("dup")
    def _v1(args): return "v1"
    @mcp_tool("dup")
    def _v2(args): return "v2"
    assert get_tool("dup").fn({}) == "v2"


def test_requires_main_thread_default_true():
    @mcp_tool("default_main")
    def _f(args): return None
    assert get_tool("default_main").requires_main_thread is True


def test_requires_main_thread_can_be_false():
    @mcp_tool("pure", requires_main_thread=False)
    def _p(args): return None
    assert get_tool("pure").requires_main_thread is False


def test_empty_or_non_string_name_rejected():
    with pytest.raises(ValueError):
        mcp_tool("")(lambda a: None)
    with pytest.raises(ValueError):
        mcp_tool(None)(lambda a: None)    # type: ignore[arg-type]


def test_all_records_returns_in_name_order():
    @mcp_tool("c")
    def _c(args): return None
    @mcp_tool("a")
    def _a(args): return None
    @mcp_tool("b")
    def _b(args): return None
    names = [r.name for r in all_records()]
    assert names == ["a", "b", "c"]
