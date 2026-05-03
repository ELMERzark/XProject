"""HTTP listener.

Wire format matches what ``maf/code/.../tools/mcp.py::mcp_call`` already
sends:

  POST /mcp/call
    body: {"tool": "<name>", "args": {...}}
    200:  {"ok": true,  "result": <any>}
    200:  {"ok": false, "error": "<msg>"}     ← tool ran but refused
    400:  {"ok": false, "error": "..."}       ← bad request shape
    404:  {"ok": false, "error": "no such tool: <name>"}
    500:  {"ok": false, "error": "..."}       ← uncaught exception

  GET /health
    200:  {"ok": true, "pending": <int>, "tools": <int>}

Server runs on a daemon thread so Editor exit kills it cleanly. Single-
threaded ``HTTPServer`` is fine: requests are short, contention is the
main-thread dispatch (one drain queue), not the listener.

Editor-agnostic: tests instantiate ``McpHttpServer`` directly with a
mock dispatcher + registry. No azlmbr import here.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional

from . import DEFAULT_HOST, DEFAULT_PORT
from .dispatch import GLOBAL_DISPATCHER, MainThreadDispatcher
from .registry import get_tool, list_tool_names


class _Handler(BaseHTTPRequestHandler):
    # The HTTPServer instance stuffs these in ``server`` — see McpHttpServer below.
    server: "McpHttpServer"

    # Force HTTP/1.0 to disable keep-alive. With keep-alive (HTTP/1.1
    # default), a handler whose client disconnects mid-stream will sit
    # in recv() waiting for the next request on that socket, blocking
    # the listener even with ThreadingHTTPServer when many sockets
    # accumulate. MAF clients make one request per logical call anyway
    # — keep-alive provides no win.
    protocol_version = "HTTP/1.0"

    # Silence the per-request stderr line. Editor users see nothing
    # useful from it; debug should go through Editor's log facility.
    def log_message(self, format, *args) -> None:   # noqa: A002, N802
        pass

    def handle_one_request(self) -> None:
        """Wrap the base impl to swallow client-side disconnects so the
        Editor console doesn't get spammed with WinError 10053 etc.
        when stop() races an in-flight request."""
        try:
            super().handle_one_request()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            # Client gone — see _send_json comment.
            self.close_connection = True

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            # Client disconnected before we finished writing (curl ^C,
            # browser tab closed, server.stop() racing in-flight reqs).
            # Nothing to do — swallowing keeps the Editor console clean.
            pass

    def do_GET(self) -> None:    # noqa: N802 (BaseHTTPRequestHandler convention)
        if self.path == "/health":
            self._send_json(200, {
                "ok": True,
                "pending": self.server.dispatcher.pending_count(),
                "tools": len(list_tool_names()),
            })
            return
        self._send_json(404, {"ok": False, "error": f"no GET route: {self.path}"})

    def do_POST(self) -> None:    # noqa: N802
        if self.path != "/mcp/call":
            self._send_json(404, {"ok": False, "error": f"no POST route: {self.path}"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b""
            body = json.loads(raw or b"{}")
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"ok": False, "error": f"bad request body: {exc}"})
            return

        if not isinstance(body, dict):
            self._send_json(400, {"ok": False, "error": "body must be a JSON object"})
            return

        tool_name = body.get("tool")
        args = body.get("args") or {}
        if not isinstance(tool_name, str) or not tool_name:
            self._send_json(400, {"ok": False, "error": "missing 'tool' field (must be a string)"})
            return
        if not isinstance(args, dict):
            self._send_json(400, {"ok": False, "error": "'args' must be an object"})
            return

        record = get_tool(tool_name)
        if record is None:
            self._send_json(404, {"ok": False, "error": f"no such tool: {tool_name}"})
            return

        # Pure-Python tools run inline — no main-thread dispatch needed,
        # saves a tick of latency on ``ping`` / ``list_tools``.
        if not record.requires_main_thread:
            try:
                result = record.fn(args)
            except BaseException as exc:    # noqa: BLE001
                self._send_json(500, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})
                return
            self._send_json(200, {"ok": True, "result": result})
            return

        # Main-thread tools go through the dispatch queue.
        pending = self.server.dispatcher.submit(
            lambda: record.fn(args),
            timeout_sec=self.server.tool_timeout_sec,
        )
        if pending.error is not None:
            self._send_json(500, {"ok": False, "error": pending.error})
            return
        self._send_json(200, {"ok": True, "result": pending.result})


class McpHttpServer(ThreadingHTTPServer):
    """ThreadingHTTPServer subclass carrying the dispatcher + tool timeout
    so the handler can read them off ``self.server``.

    Threading (rather than plain HTTPServer) lets a slow main-thread tool
    call not block subsequent /health probes. ``daemon_threads = True``
    ensures Editor exit doesn't hang on lingering handlers.
    """

    daemon_threads = True

    def __init__(
        self,
        host: str,
        port: int,
        *,
        dispatcher: MainThreadDispatcher,
        tool_timeout_sec: float = 10.0,
    ) -> None:
        super().__init__((host, port), _Handler)
        self.dispatcher = dispatcher
        self.tool_timeout_sec = tool_timeout_sec


# --- top-level start/stop helpers used by bootstrap.py ---


_server_thread: Optional[threading.Thread] = None
_server: Optional[McpHttpServer] = None
_state_lock = threading.Lock()


def start(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    *,
    dispatcher: Optional[MainThreadDispatcher] = None,
    tool_timeout_sec: float = 10.0,
) -> McpHttpServer:
    """Idempotent start. Returns the live server. ``stop()`` to release the port."""
    global _server, _server_thread
    with _state_lock:
        if _server is not None:
            return _server
        srv = McpHttpServer(
            host=host, port=port,
            dispatcher=dispatcher or GLOBAL_DISPATCHER,
            tool_timeout_sec=tool_timeout_sec,
        )
        thread = threading.Thread(target=srv.serve_forever, name="mcp-http", daemon=True)
        thread.start()
        _server, _server_thread = srv, thread
        return srv


def stop(*, timeout_sec: float = 5.0) -> None:
    """Idempotent stop. Safe to call from Editor menu repeatedly."""
    global _server, _server_thread
    with _state_lock:
        if _server is None:
            return
        srv, thread = _server, _server_thread
        _server, _server_thread = None, None
    srv.shutdown()
    srv.server_close()
    if thread is not None:
        thread.join(timeout=timeout_sec)


def is_running() -> bool:
    """For Editor menu state + tests."""
    return _server is not None
