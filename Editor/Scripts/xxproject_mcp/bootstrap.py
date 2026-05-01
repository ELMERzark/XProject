"""Entry point — call ``start_server()`` to bring the listener up.

Lifecycle:
  1. ``start_server()`` — installs an Editor tick handler that drains
     :data:`xxproject_mcp.dispatch.GLOBAL_DISPATCHER` once per frame,
     imports tool modules so they self-register, then starts the HTTP
     listener thread on 127.0.0.1:18722.
  2. Listener thread accepts ``POST /mcp/call`` and ``GET /health``;
     main-thread tools queue onto GLOBAL_DISPATCHER and the next
     tick processes them.
  3. ``stop_server()`` — removes the tick handler, shuts the listener
     thread down cleanly. Editor exit also kills the daemon thread.

Per the user's choice (no auto-boot), this is invoked exclusively
from the Editor menu (see ``editor_menu.py``) — never on Editor start.
"""
from __future__ import annotations

from typing import Any, Optional

from . import DEFAULT_HOST, DEFAULT_PORT
from . import server as _server
from .dispatch import GLOBAL_DISPATCHER


# Holds the tick-handler ``BusConnect`` handle so ``stop_server`` can
# disconnect cleanly. None when not running.
_tick_handler: Optional[Any] = None


def _install_tick_handler() -> Any:
    """Register a tick callback so ``GLOBAL_DISPATCHER.drain_once`` runs
    each frame. Editor's TickBus dispatches at frame rate (~60Hz typical)
    which is plenty of throughput for map building.

    Returns an opaque handle the caller stores; passing it back to
    :func:`_uninstall_tick_handler` releases the bus connection.
    """
    import azlmbr.bus    # type: ignore
    import azlmbr.tick   # type: ignore

    class _Tick(azlmbr.tick.TickBusHandler):
        def __init__(self) -> None:
            super().__init__()
            self.connect()

        def OnTick(self, delta_time, time_point) -> None:   # noqa: N802 — engine signature
            GLOBAL_DISPATCHER.drain_once()

    return _Tick()


def _uninstall_tick_handler(handle: Any) -> None:
    if handle is None:
        return
    try:
        handle.disconnect()
    except Exception:   # noqa: BLE001 — engine may already have torn the bus down at shutdown
        pass


def start_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> str:
    """Idempotent. Returns a one-line human-readable status string for
    the Editor menu to surface in the log panel."""
    global _tick_handler

    # Tools self-register at import — must happen before listener accepts.
    from . import tools    # noqa: F401

    if _tick_handler is None:
        try:
            _tick_handler = _install_tick_handler()
        except RuntimeError as exc:
            # Almost always: ``azlmbr`` not importable → not running in Editor.
            return f"MCP start FAILED: {exc}"

    srv = _server.start(host=host, port=port)
    return f"MCP server listening on http://{srv.server_address[0]}:{srv.server_address[1]}"


def stop_server() -> str:
    """Idempotent. Returns a one-line status for the Editor menu."""
    global _tick_handler

    _server.stop()

    handle, _tick_handler = _tick_handler, None
    _uninstall_tick_handler(handle)

    return "MCP server stopped"


def server_status() -> str:
    """One-line status for the menu. Doesn't touch the listener."""
    if _server.is_running():
        return f"MCP RUNNING (pending={GLOBAL_DISPATCHER.pending_count()})"
    return "MCP not running"
