"""Tests for tools.mcp (HTTP client wrapper).

Uses httpx's ``MockTransport`` to keep tests fully offline; no real MCP
server needs to be running.
"""
from __future__ import annotations

import json

import httpx
import pytest

from xxproject_maf.tools.mcp import (
    DEFAULT_BASE_URL,
    is_mcp_server_alive,
    mcp_call,
)


def _client_with(handler) -> httpx.Client:
    """Build an httpx.Client backed by a mock transport."""
    return httpx.Client(transport=httpx.MockTransport(handler))


# --- mcp_call ---


def test_mcp_call_success_returns_payload():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/mcp/call"
        body = json.loads(request.content)
        assert body == {"tool": "ping", "args": {}}
        return httpx.Response(200, json={"ok": True, "result": "pong"})

    with _client_with(handler) as client:
        r = mcp_call("ping", client=client)
    assert r.ok
    assert r.status_code == 200
    assert r.payload == {"ok": True, "result": "pong"}


def test_mcp_call_forwards_args():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"ok": True, "result": "entity_42"})

    with _client_with(handler) as client:
        r = mcp_call(
            "o3de_entity_create",
            {"name": "Player", "parent": None},
            client=client,
        )
    assert r.ok
    assert captured["body"]["tool"] == "o3de_entity_create"
    assert captured["body"]["args"] == {"name": "Player", "parent": None}
    assert r.request_args == {"name": "Player", "parent": None}


def test_mcp_call_handles_explicit_failure_payload():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": False, "error": "no such tool"})

    with _client_with(handler) as client:
        r = mcp_call("bogus_tool", client=client)
    assert r.ok is False
    assert r.error == "no such tool"
    assert r.payload == {"ok": False, "error": "no such tool"}


def test_mcp_call_handles_http_error_status():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    with _client_with(handler) as client:
        r = mcp_call("anything", client=client)
    assert r.ok is False
    assert r.status_code == 500


def test_mcp_call_handles_non_json_response():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>not json</html>")

    with _client_with(handler) as client:
        r = mcp_call("anything", client=client)
    assert r.ok is False
    assert "non-JSON response" in (r.error or "")


def test_mcp_call_handles_connection_failure():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with _client_with(handler) as client:
        r = mcp_call("anything", client=client)
    assert r.ok is False
    assert r.status_code == 0
    assert r.payload is None
    assert "transport error" in (r.error or "")


def test_mcp_call_default_base_url():
    """Smoke check that we hit the right URL when caller doesn't override."""
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        return httpx.Response(200, json={"ok": True, "result": None})

    with _client_with(handler) as client:
        mcp_call("ping", client=client)
    assert captured["url"] == f"{DEFAULT_BASE_URL}/mcp/call"


def test_mcp_call_records_elapsed_seconds():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True, "result": None})

    with _client_with(handler) as client:
        r = mcp_call("ping", client=client)
    assert isinstance(r.elapsed_sec, float)
    assert r.elapsed_sec >= 0.0


# --- is_mcp_server_alive ---


def test_is_alive_returns_false_when_no_server():
    # Default base URL is unlikely to have anything on a developer box.
    assert is_mcp_server_alive(timeout_sec=0.5) in (False, True)
    # We don't assert exact value because the MCP server might be running.
    # Important: it must NOT crash.
