"""Tests for tools.scene (MAF-side MCP wrapper).

Same MockTransport pattern as test_mcp.py — no real MCP server needed.
"""
from __future__ import annotations

import json

import httpx
import pytest

from xxproject_maf.tools.scene import (
    BatchResult,
    McpAvailability,
    mcp_batch,
    mcp_entity_list,
    require_mcp_alive,
)


def _client_with(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


# --- mcp_batch ---


def test_batch_success_returns_per_op_results():
    """Server reports 3 ops all succeeded → BatchResult.ok=True with 3 entries."""
    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        assert body["tool"] == "batch_run"
        assert len(body["args"]["ops"]) == 3
        return httpx.Response(200, json={
            "ok": True,
            "result": {
                "count": 3,
                "failed_at": None,
                "results": [
                    {"ok": True, "result": {"entity_id": "10"}},
                    {"ok": True, "result": {"entity_id": "11"}},
                    {"ok": True, "result": None},
                ],
            },
        })

    # mcp_batch uses the global ``mcp_call`` which doesn't take a client kwarg
    # the same way; we exercise the wrapper by mocking the underlying mcp_call.
    import xxproject_maf.tools.scene as scene_mod

    captured = {}
    def fake_mcp_call(tool, args, *, base_url, timeout_sec):
        captured["tool"] = tool
        captured["args"] = args
        return _ok_payload({
            "count": 3, "failed_at": None,
            "results": [
                {"ok": True, "result": {"entity_id": "10"}},
                {"ok": True, "result": {"entity_id": "11"}},
                {"ok": True, "result": None},
            ],
        })
    scene_mod.mcp_call = fake_mcp_call

    out = mcp_batch([
        {"tool": "entity_create", "args": {"name": "A"}},
        {"tool": "entity_create", "args": {"name": "B"}},
        {"tool": "level_save", "args": {}},
    ])
    assert out.ok is True
    assert out.failed_at is None
    assert len(out.per_op) == 3
    assert captured["tool"] == "batch_run"
    assert captured["args"]["stop_on_error"] is True


def test_batch_first_op_fail_reports_index():
    import xxproject_maf.tools.scene as scene_mod
    def fake(tool, args, *, base_url, timeout_sec):
        return _ok_payload({
            "count": 2, "failed_at": 0,
            "results": [
                {"ok": False, "error": "boom"},
                {"ok": True, "result": None},
            ],
        })
    scene_mod.mcp_call = fake

    out = mcp_batch([{"tool": "x", "args": {}}, {"tool": "y", "args": {}}])
    assert out.ok is False
    assert out.failed_at == 0
    assert "boom" in out.error


def test_batch_transport_failure_returns_clean_error():
    import xxproject_maf.tools.scene as scene_mod
    def fake(tool, args, *, base_url, timeout_sec):
        from xxproject_maf.tools.mcp import McpCallResult
        return McpCallResult(
            ok=False, status_code=0, tool=tool, payload=None,
            error="transport error: connection refused",
            elapsed_sec=0.1, request_args=args,
        )
    scene_mod.mcp_call = fake

    out = mcp_batch([{"tool": "x", "args": {}}])
    assert out.ok is False
    assert out.failed_at is None
    assert "transport error" in out.error


def test_batch_stop_on_error_passed_through():
    import xxproject_maf.tools.scene as scene_mod
    captured = {}
    def fake(tool, args, *, base_url, timeout_sec):
        captured["stop_on_error"] = args["stop_on_error"]
        return _ok_payload({"count": 0, "failed_at": None, "results": []})
    scene_mod.mcp_call = fake

    mcp_batch([], stop_on_error=False)
    assert captured["stop_on_error"] is False


# --- mcp_entity_list ---


def test_entity_list_returns_entries():
    import xxproject_maf.tools.scene as scene_mod
    def fake(tool, args, *, base_url, timeout_sec):
        assert tool == "entity_list"
        return _ok_payload({
            "count": 2,
            "entities": [
                {"entity_id": "10", "name": "Spawn"},
                {"entity_id": "11", "name": "Wall"},
            ],
        })
    scene_mod.mcp_call = fake

    out = mcp_entity_list()
    assert len(out) == 2
    assert out[0]["name"] == "Spawn"


def test_entity_list_failure_returns_empty_list():
    """Quiet on failure — caller treats empty list as 'unverified'."""
    import xxproject_maf.tools.scene as scene_mod
    def fake(tool, args, *, base_url, timeout_sec):
        from xxproject_maf.tools.mcp import McpCallResult
        return McpCallResult(
            ok=False, status_code=0, tool=tool, payload=None,
            error="server down", elapsed_sec=0.1, request_args=args,
        )
    scene_mod.mcp_call = fake

    out = mcp_entity_list()
    assert out == []


# --- require_mcp_alive ---


def test_require_mcp_alive_when_server_dead():
    import xxproject_maf.tools.scene as scene_mod
    scene_mod.is_mcp_server_alive = lambda *, base_url: False

    avail = require_mcp_alive()
    assert avail.alive is False
    assert avail.refusal_reason is not None
    assert "Editor" in avail.refusal_reason or "xxproject_mcp" in avail.refusal_reason


def test_require_mcp_alive_when_server_up_no_level():
    import xxproject_maf.tools.scene as scene_mod
    scene_mod.is_mcp_server_alive = lambda *, base_url: True

    def fake_call(tool, args, *, base_url, timeout_sec=...):
        return _ok_payload({"loaded": False, "name": "", "path": "", "via": "x"})
    scene_mod.mcp_call = fake_call

    avail = require_mcp_alive()
    assert avail.alive is True
    assert avail.level_loaded is False
    assert "no level" in avail.refusal_reason.lower()


def test_require_mcp_alive_when_level_loaded():
    import xxproject_maf.tools.scene as scene_mod
    scene_mod.is_mcp_server_alive = lambda *, base_url: True

    def fake_call(tool, args, *, base_url, timeout_sec=...):
        return _ok_payload({"loaded": True, "name": "First", "path": "Levels/First", "via": "x"})
    scene_mod.mcp_call = fake_call

    avail = require_mcp_alive()
    assert avail.alive is True
    assert avail.level_loaded is True
    assert avail.level_name == "First"
    assert avail.refusal_reason is None


def test_require_mcp_alive_skip_level_check_when_creating_a_level():
    """``require_level=False`` lets level_open / level_create_new tasks
    proceed even when no level is loaded yet."""
    import xxproject_maf.tools.scene as scene_mod
    scene_mod.is_mcp_server_alive = lambda *, base_url: True
    scene_mod.mcp_call = lambda tool, args, *, base_url, timeout_sec=...: _ok_payload(
        {"loaded": False, "name": "", "path": "", "via": "x"}
    )

    avail = require_mcp_alive(require_level=False)
    assert avail.alive is True
    assert avail.level_loaded is False
    assert avail.refusal_reason is None


# --- helpers ---


def _ok_payload(result_obj):
    """Wrap a tool result the way the MCP server does, in an McpCallResult."""
    from xxproject_maf.tools.mcp import McpCallResult
    return McpCallResult(
        ok=True, status_code=200, tool="(test)",
        payload={"ok": True, "result": result_obj},
        error=None, elapsed_sec=0.01, request_args={},
    )


@pytest.fixture(autouse=True)
def restore_scene_module(monkeypatch):
    """Each test that monkeypatches scene_mod.mcp_call / .is_mcp_server_alive
    should leave the originals intact for the next test."""
    import xxproject_maf.tools.scene as scene_mod
    from xxproject_maf.tools.mcp import is_mcp_server_alive as orig_alive
    from xxproject_maf.tools.mcp import mcp_call as orig_call
    yield
    scene_mod.mcp_call = orig_call
    scene_mod.is_mcp_server_alive = orig_alive
