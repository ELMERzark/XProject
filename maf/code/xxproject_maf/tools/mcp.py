"""HTTP client for the xxproject_mcp Editor bridge.

The MCP bridge exposes Editor-side tools (entity_create, component_add,
prefab_instantiate, batch_run, etc) over HTTP so a verifier or
supervisor agent can drive the live Editor without writing per-task
Python script files. This module is the *client*; the *server* lives
under ``Editor/Scripts/xxproject_mcp/`` and runs inside the Editor's
embedded Python interpreter (started via the ``XXProject → Start MCP
Server`` menu).

We use ``httpx`` (already in the venv via agent-framework). Every call
goes through :func:`mcp_call` so error shape is uniform.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Optional

import httpx


DEFAULT_BASE_URL = "http://127.0.0.1:18722"
DEFAULT_TIMEOUT_SEC = 30.0


@dataclass(frozen=True)
class McpCallResult:
    """Outcome of one MCP HTTP call."""

    ok: bool
    status_code: int
    tool: str
    payload: Any              # parsed JSON response (any shape) or None on connection failure
    error: Optional[str]
    elapsed_sec: float
    request_args: dict[str, Any] = field(default_factory=dict)


def mcp_call(
    tool: str,
    args: Optional[dict[str, Any]] = None,
    *,
    base_url: str = DEFAULT_BASE_URL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    client: Optional[httpx.Client] = None,
) -> McpCallResult:
    """Call ``POST <base_url>/mcp/call`` with ``{"tool": tool, "args": args}``.

    The MCP server is expected to return JSON of shape::

        {"ok": true, "result": ...}
        {"ok": false, "error": "..."}

    Connection / timeout errors are surfaced as ``McpCallResult(ok=False,
    status_code=0, error=...)`` so the caller doesn't need a try/except.

    ``client`` lets tests inject a transport-mock.
    """
    import time
    request_body = {"tool": tool, "args": args or {}}
    started = time.monotonic()

    owns_client = client is None
    if owns_client:
        client = httpx.Client(timeout=timeout_sec)
    try:
        try:
            response = client.post(f"{base_url}/mcp/call", json=request_body)
        except httpx.RequestError as exc:
            return McpCallResult(
                ok=False,
                status_code=0,
                tool=tool,
                payload=None,
                error=f"transport error: {exc}",
                elapsed_sec=time.monotonic() - started,
                request_args=request_body["args"],
            )

        elapsed = time.monotonic() - started
        try:
            payload = response.json()
        except json.JSONDecodeError:
            return McpCallResult(
                ok=False,
                status_code=response.status_code,
                tool=tool,
                payload=None,
                error=f"non-JSON response: {response.text[:200]!r}",
                elapsed_sec=elapsed,
                request_args=request_body["args"],
            )

        if response.status_code >= 400:
            return McpCallResult(
                ok=False,
                status_code=response.status_code,
                tool=tool,
                payload=payload,
                error=str(payload.get("error", "")) if isinstance(payload, dict) else f"HTTP {response.status_code}",
                elapsed_sec=elapsed,
                request_args=request_body["args"],
            )

        if isinstance(payload, dict) and payload.get("ok") is False:
            return McpCallResult(
                ok=False,
                status_code=response.status_code,
                tool=tool,
                payload=payload,
                error=str(payload.get("error", "unknown error")),
                elapsed_sec=elapsed,
                request_args=request_body["args"],
            )

        return McpCallResult(
            ok=True,
            status_code=response.status_code,
            tool=tool,
            payload=payload,
            error=None,
            elapsed_sec=elapsed,
            request_args=request_body["args"],
        )
    finally:
        if owns_client and client is not None:
            client.close()


def is_mcp_server_alive(*, base_url: str = DEFAULT_BASE_URL, timeout_sec: float = 2.0) -> bool:
    """Quick liveness probe. Calls ``GET <base_url>/health`` (or HEAD)."""
    try:
        with httpx.Client(timeout=timeout_sec) as c:
            r = c.get(f"{base_url}/health")
            return r.status_code < 400
    except httpx.RequestError:
        return False
