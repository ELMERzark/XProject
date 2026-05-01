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


# Counts every OnTick callback the engine fires AT us. Use
# ``tick_count_value()`` to read; ``selftest()`` reads it to distinguish
# "OnTick never fires" (binding wrong) vs "OnTick fires but drain stuck".
_tick_count = [0]   # list-wrapped so closure can mutate from any thread


def tick_count_value() -> int:
    return _tick_count[0]


def _install_tick_handler() -> Any:
    """Register a tick callback so ``GLOBAL_DISPATCHER.drain_once`` runs
    each frame. Editor's TickBus dispatches at frame rate (~60Hz typical).

    Returns an opaque handle the caller stores; passing it back to
    :func:`_uninstall_tick_handler` releases the bus connection.
    Raises ``RuntimeError`` if no tick API surface can be discovered —
    caller is expected to start the server anyway with a degraded-mode
    warning so the user can at least probe ``/health`` and pure-Python
    tools while we figure out the right binding.

    O3DE ships azlmbr's submodules differently across builds (sometimes
    flat module with ``tick`` as an attribute already loaded, sometimes
    as a real package). We try the most-common shapes and fall back
    politely.
    """
    # Probe several known azlmbr shapes — TickBusHandler has migrated:
    #   - This O3DE build: ``azlmbr.components.TickBusHandler``  ← prefer
    #   - Some builds:     ``azlmbr.tick.TickBusHandler``
    # Confirmed by ``xxproject_mcp.probe()`` against the user's Editor
    # (``azlmbr.tick`` MISSING; ``azlmbr.components`` has TickBus + TickBusHandler).
    import azlmbr   # type: ignore

    handler_cls = None
    probe_chain = (
        ("azlmbr.components.TickBusHandler", lambda: getattr(getattr(azlmbr, "components", None), "TickBusHandler", None)),
        ("azlmbr.tick.TickBusHandler",       lambda: getattr(getattr(azlmbr, "tick", None),       "TickBusHandler", None)),
    )
    for label, probe in probe_chain:
        try:
            cand = probe()
        except Exception:    # noqa: BLE001
            cand = None
        if cand is not None:
            handler_cls = cand
            break

    if handler_cls is None:
        raise RuntimeError(
            "no TickBusHandler found on azlmbr.components or azlmbr.tick. "
            "Run `xxproject_mcp.probe()` and report — binding has shifted again."
        )

    # O3DE's BehaviorEBusHandler-style: handler is a *factory* (TypeError if
    # you try to subclass it), instantiate then register OnTick via
    # add_callback. The callback receives a tuple of the underlying args
    # (delta_time, time_point); we don't actually use them — just bump
    # the diagnostic counter and trigger the queue drain.
    def _on_tick(args=None):
        _tick_count[0] += 1
        try:
            GLOBAL_DISPATCHER.drain_once()
        except Exception:    # noqa: BLE001 — never let an exception escape into Editor tick
            pass

    try:
        # Subclass pattern (older / some builds expose a real Python class)
        class _SubclassTick(handler_cls):    # type: ignore[misc, valid-type]
            def __init__(self) -> None:
                super().__init__()
                self.connect()
            def OnTick(self, delta_time, time_point) -> None:   # noqa: N802
                _on_tick()
        return _SubclassTick()
    except TypeError:
        # Factory + add_callback pattern (this O3DE build).
        handler = handler_cls()
        # add_callback name is consistent across builds; if not, surface as RuntimeError.
        if not hasattr(handler, "add_callback"):
            raise RuntimeError(
                f"TickBusHandler instance has no add_callback method. "
                f"dir: {sorted(x for x in dir(handler) if not x.startswith('_'))}"
            )
        handler.add_callback("OnTick", _on_tick)
        # Connect AFTER registering callback to avoid losing the first tick.
        if hasattr(handler, "connect"):
            handler.connect()
        return handler


def _uninstall_tick_handler(handle: Any) -> None:
    if handle is None:
        return
    try:
        handle.disconnect()
    except Exception:   # noqa: BLE001 — engine may already have torn the bus down at shutdown
        pass


def start_server(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> str:
    """Idempotent. Returns a one-line human-readable status string for
    the Editor menu to surface in the log panel.

    Two-stage failure tolerance: if the tick handler can't be installed
    (azlmbr API surface mismatch), we STILL start the HTTP listener so
    the user can verify ``/health`` and call inline tools (``ping``,
    ``list_tools``). Main-thread tools will time out — clearly labeled
    in the returned status string.
    """
    global _tick_handler

    # Tools self-register at import — must happen before listener accepts.
    from . import tools    # noqa: F401

    tick_msg = ""
    if _tick_handler is None:
        try:
            _tick_handler = _install_tick_handler()
        except Exception as exc:    # noqa: BLE001 — never block server boot on tick wiring
            tick_msg = (
                f" [WARNING: tick handler not installed ({type(exc).__name__}: {exc}); "
                "main-thread tools (entity/component/batch) will TIME OUT, "
                "but /health and inline tools (ping, list_tools) work]"
            )

    srv = _server.start(host=host, port=port)
    return (
        f"MCP server listening on http://{srv.server_address[0]}:{srv.server_address[1]}"
        + tick_msg
    )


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


def probe_azlmbr() -> str:
    """Dump the shape of ``azlmbr`` and its expected sub-surfaces. Run
    this when bootstrap can't find the bus / tick / entity APIs — the
    output tells us what to wire against on this build.

        >>> import xxproject_mcp.bootstrap as b
        >>> print(b.probe_azlmbr())

    Returns a multi-line string suitable for pasting into a chat /
    issue. Doesn't touch any bus — pure introspection."""
    lines: list[str] = []
    try:
        import azlmbr   # type: ignore
    except ImportError as exc:
        return f"azlmbr not importable: {exc}"

    lines.append(f"azlmbr.__file__: {getattr(azlmbr, '__file__', '(none — built-in)')}")
    top = sorted(x for x in dir(azlmbr) if not x.startswith("_"))
    lines.append(f"top-level attrs ({len(top)}): {top}")

    for name in ("bus", "tick", "entity", "editor", "components", "math"):
        attr = getattr(azlmbr, name, None)
        if attr is None:
            lines.append(f"  azlmbr.{name}: MISSING (try `import azlmbr.{name}` separately)")
            continue
        sub = sorted(x for x in dir(attr) if not x.startswith("_"))
        lines.append(f"  azlmbr.{name}: present, {len(sub)} attrs — {sub[:20]}{'...' if len(sub) > 20 else ''}")
    return "\n".join(lines)
