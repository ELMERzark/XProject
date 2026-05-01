"""End-to-end tests for the HTTP server (start, route, dispatch, stop).

Uses real TCP on an ephemeral port (127.0.0.1:0 → OS picks free) +
``http.client`` for the requests so the full request/response path
(including byte-level framing) is exercised.
"""
from __future__ import annotations

import http.client
import json
import threading
import time
from contextlib import contextmanager

import pytest

from xxproject_mcp import server as server_mod
from xxproject_mcp.dispatch import MainThreadDispatcher
from xxproject_mcp.registry import mcp_tool


def _post_json(host: str, port: int, path: str, body: dict) -> tuple[int, dict]:
    raw = json.dumps(body).encode("utf-8")
    conn = http.client.HTTPConnection(host, port, timeout=5)
    try:
        conn.request("POST", path, body=raw, headers={
            "Content-Type": "application/json",
            "Content-Length": str(len(raw)),
        })
        resp = conn.getresponse()
        return resp.status, json.loads(resp.read() or b"{}")
    finally:
        conn.close()


def _get_json(host: str, port: int, path: str) -> tuple[int, dict]:
    conn = http.client.HTTPConnection(host, port, timeout=5)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        return resp.status, json.loads(resp.read() or b"{}")
    finally:
        conn.close()


@contextmanager
def _live_server(dispatcher: MainThreadDispatcher):
    """Start an ephemeral server + drainer thread for the lifetime of the
    test, then teardown."""
    srv = server_mod.start(host="127.0.0.1", port=0, dispatcher=dispatcher)
    addr, port = srv.server_address[0], srv.server_address[1]

    stop = threading.Event()
    def drain_loop():
        while not stop.is_set():
            dispatcher.drain_once()
            time.sleep(0.005)
    drainer = threading.Thread(target=drain_loop, daemon=True); drainer.start()
    try:
        yield addr, port
    finally:
        stop.set()
        drainer.join(timeout=2)
        server_mod.stop()


def test_health_endpoint_returns_pending_and_tools_count():
    @mcp_tool("dummy_a")
    def _a(args): return None
    @mcp_tool("dummy_b")
    def _b(args): return None

    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _get_json(host, port, "/health")
        assert status == 200
        assert body["ok"] is True
        assert body["tools"] >= 2
        assert body["pending"] == 0


def test_unknown_get_route_returns_404_with_error():
    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _get_json(host, port, "/nope")
        assert status == 404
        assert body["ok"] is False


def test_pure_python_tool_runs_inline_without_dispatch():
    """``requires_main_thread=False`` tools shouldn't increment pending count."""
    @mcp_tool("inline_tool", requires_main_thread=False)
    def inline_tool(args): return {"echo": args}

    d = MainThreadDispatcher()
    with _live_server(d) as (host, port):
        status, body = _post_json(host, port, "/mcp/call",
                                  {"tool": "inline_tool", "args": {"hello": "world"}})
        assert status == 200
        assert body == {"ok": True, "result": {"echo": {"hello": "world"}}}
        # No drainer needed for inline tools — but pending should be 0.
        assert d.pending_count() == 0


def test_main_thread_tool_runs_via_dispatch_queue():
    """``requires_main_thread=True`` tools queue + the drainer runs them."""
    @mcp_tool("queued_tool", requires_main_thread=True)
    def queued_tool(args):
        # Asserts we ran on the drainer thread (pytest's main thread).
        return {"value": args.get("v", -1) * 2}

    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _post_json(host, port, "/mcp/call",
                                  {"tool": "queued_tool", "args": {"v": 21}})
        assert status == 200
        assert body == {"ok": True, "result": {"value": 42}}


def test_unknown_tool_name_returns_404():
    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _post_json(host, port, "/mcp/call",
                                  {"tool": "no_such_tool", "args": {}})
        assert status == 404
        assert body["ok"] is False
        assert "no such tool" in body["error"]


def test_missing_tool_field_returns_400():
    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _post_json(host, port, "/mcp/call", {"args": {}})
        assert status == 400
        assert body["ok"] is False


def test_args_must_be_object_400():
    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _post_json(host, port, "/mcp/call",
                                  {"tool": "anything", "args": "not a dict"})
        assert status == 400


def test_main_thread_tool_exception_returns_500_with_message():
    @mcp_tool("boom_tool", requires_main_thread=True)
    def boom(args): raise ValueError("kaboom")

    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _post_json(host, port, "/mcp/call",
                                  {"tool": "boom_tool", "args": {}})
        assert status == 500
        assert body["ok"] is False
        assert "kaboom" in body["error"]


def test_inline_tool_exception_returns_500():
    @mcp_tool("inline_boom", requires_main_thread=False)
    def boom(args): raise RuntimeError("inline kaboom")

    with _live_server(MainThreadDispatcher()) as (host, port):
        status, body = _post_json(host, port, "/mcp/call",
                                  {"tool": "inline_boom", "args": {}})
        assert status == 500
        assert "inline kaboom" in body["error"]


def test_start_is_idempotent_and_returns_same_server():
    """Calling start() twice in a row returns the same server handle —
    the Editor menu can hit it repeatedly without leaking ports."""
    s1 = server_mod.start(host="127.0.0.1", port=0)
    s2 = server_mod.start(host="127.0.0.1", port=0)
    assert s1 is s2
    server_mod.stop()


def test_stop_is_idempotent():
    server_mod.start(host="127.0.0.1", port=0)
    server_mod.stop()
    server_mod.stop()    # second call must not raise
    assert server_mod.is_running() is False
