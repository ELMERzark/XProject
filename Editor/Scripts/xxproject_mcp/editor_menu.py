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

    The ActionManager surface has shifted multiple times across O3DE
    releases (some builds have ``ActionManagerInterface``, some only
    ``ActionManagerPythonRequestBus``, some neither). We probe defensively
    via ``hasattr`` and bail to the manual-driver hint at the slightest
    sign of mismatch — getting a confusing AttributeError in the Python
    console is worse than just telling the user "drive it from here".

    Returns True on success, False if any part of the wiring isn't
    available — caller falls back to printing the manual-call hint.
    """
    try:
        import azlmbr.action    # type: ignore
        import azlmbr.bus       # type: ignore  # noqa: F401
    except ImportError as exc:
        _print(f"action manager not available (import: {exc})")
        return False

    am = getattr(azlmbr.action, "ActionManagerInterface", None)
    if am is None:
        # Older / different builds may expose it via a bus instead.
        _print("ActionManagerInterface not in azlmbr.action — menu install skipped")
        return False

    # Probe for the methods we'd actually call. If any are missing, bail
    # rather than crashing partway through.
    if not (hasattr(am, "RegisterAction") and hasattr(am, "AddActionToMenu")):
        _print("ActionManagerInterface is missing RegisterAction/AddActionToMenu")
        return False

    def _do_start() -> None:
        _print(bootstrap.start_server())

    def _do_stop() -> None:
        _print(bootstrap.stop_server())

    def _do_status() -> None:
        _print(bootstrap.server_status())

    any_registered = False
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
            any_registered = True
        except Exception as exc:    # noqa: BLE001
            _print(f"action register skipped ({action_id}): {exc}")

    return any_registered


def register_menu() -> None:
    """Best-effort menu install. ALWAYS prints the manual-driver hint at
    the end so even on success the user has a fallback path; on failure
    nothing crashes the Python console."""
    installed = False
    try:
        installed = _register_via_action_manager()
    except Exception as exc:    # noqa: BLE001 — never let menu install crash the console
        _print(f"menu install raised; falling back to manual driver. ({type(exc).__name__}: {exc})")

    if installed:
        _print(f"menu installed: {_MENU_NAME} → Start/Stop MCP Server / MCP Status")
    else:
        _print("menu install skipped — Action Manager API not exposed in this Editor build.")

    # ALWAYS show the manual path. The console history persists, so the
    # user can re-find these commands without re-running register_menu.
    _print(
        "Manual driver (always works):\n"
        "  >>> import xxproject_mcp; xxproject_mcp.start()\n"
        "  >>> xxproject_mcp.status()\n"
        "  >>> xxproject_mcp.stop()"
    )


# If you want auto-install on Editor boot, uncomment the next line. Per
# user preference this is OFF by default — menu registration only runs
# when the user explicitly calls register_menu() from the Python console.
# register_menu()
