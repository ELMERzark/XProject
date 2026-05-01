"""Editor menu hooks — adds ``XXProject → Start MCP Server`` /
``Stop MCP Server`` / ``MCP Status`` to the Editor menubar.

Loaded by Editor's Python startup if this module's filename matches
``Editor/Scripts/`` auto-loaded patterns (varies by O3DE version). If
auto-load doesn't pick it up, you can run it manually from the
**Tools → Other → Edit Python Console** panel:

    >>> import xxproject_mcp.editor_menu as m
    >>> m.register_menu()

Then click the menu items.

The actual menu API in O3DE has migrated across versions (PythonMenu,
ActionManager, EditorMainWindowAPI). We try the most stable path
(``azlmbr.editor.EditorMainWindowRequestBus`` actions registered via
the action manager) and fall back to a printed instruction set if the
bus isn't available — letting an early-version Editor still drive the
server through the Python console.
"""
from __future__ import annotations

from typing import Any

from . import bootstrap


_MENU_NAME = "XXProject"
_ACTION_START = "xxproject.mcp.start"
_ACTION_STOP = "xxproject.mcp.stop"
_ACTION_STATUS = "xxproject.mcp.status"


def _print(msg: str) -> None:
    """Echo to wherever Editor's python console listens. ``print`` is the
    common-denominator path; the engine routes it through to the log
    panel automatically."""
    print(f"[xxproject_mcp] {msg}")


def _register_via_action_manager() -> bool:
    """Newer O3DE: ``ActionManager``-based menu registration.

    Returns True on success, False if the API isn't available.
    """
    try:
        import azlmbr.action    # type: ignore
        import azlmbr.bus       # type: ignore
    except ImportError:
        return False

    am = azlmbr.action.ActionManagerInterface
    if am is None:
        return False

    bus = azlmbr.bus.Broadcast

    def _do_start() -> None:
        _print(bootstrap.start_server())

    def _do_stop() -> None:
        _print(bootstrap.stop_server())

    def _do_status() -> None:
        _print(bootstrap.server_status())

    # Register actions (idempotent via try/except — the API will yell
    # if you re-register the same id in the same session).
    for action_id, label, handler in [
        (_ACTION_START,  "Start MCP Server",  _do_start),
        (_ACTION_STOP,   "Stop MCP Server",   _do_stop),
        (_ACTION_STATUS, "MCP Status",        _do_status),
    ]:
        try:
            am.RegisterAction("o3de.context.editor.mainwindow", action_id, {
                "name": label,
                "description": f"xxproject_mcp: {label}",
                "category": _MENU_NAME,
            }, handler)
            am.AddActionToMenu(f"o3de.menu.editor.{_MENU_NAME.lower()}", action_id, 0)
        except Exception as exc:    # noqa: BLE001
            _print(f"action register skipped ({action_id}): {exc}")

    return True


def register_menu() -> None:
    """Best-effort menu install. On failure, prints a manual-call hint
    so the user can still drive the server from Editor's Python console."""
    if _register_via_action_manager():
        _print(f"menu installed: {_MENU_NAME} → Start/Stop MCP Server / MCP Status")
        return
    _print(
        "menu install skipped (ActionManager not available in this Editor build). "
        "Drive manually:\n"
        "  >>> import xxproject_mcp.bootstrap as b\n"
        "  >>> b.start_server()\n"
        "  >>> b.server_status()\n"
        "  >>> b.stop_server()"
    )


# If you want auto-install on Editor boot, uncomment the next line. Per
# user preference this is OFF by default — menu registration only runs
# when the user explicitly calls register_menu() from the Python console.
# register_menu()
