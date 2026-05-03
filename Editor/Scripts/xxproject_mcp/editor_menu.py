"""Editor menu install — adds an ``XXProject`` menu to the Editor menubar
with five items (Start MCP Server / Stop MCP Server / MCP Status /
List MAF Scene Tasks / Process MAF Scene Tasks).

API used: ``ActionManagerPythonRequestBus`` + ``MenuManagerPythonRequestBus``
via ``azlmbr.bus.Broadcast``, with action / menu / menu-binding work split
across the three ``ActionManagerRegistrationNotifications`` hook phases —
the order required by ``ActionManagerRegistrationNotificationBus.h``:

    OnMenuRegistrationHook   → RegisterMenu(menu_id, MenuProperties)
    OnActionRegistrationHook → RegisterAction(context, action_id, ActionProperties, callback)
    OnMenuBindingHook        → AddActionToMenu / AddMenuToMenuBar

This is the model the engine itself uses — see
``Gems/AtomLyIntegration/TechnicalArt/DccScriptingInterface/Editor/Scripts/bootstrap.py``
``hook_on_menu_registration`` / ``hook_on_menu_binding`` for the canonical
template. Hooks fire once during Editor's action-manager init; for them to
run, ``register_menu()`` must be called **before** that init completes,
which is why the production entry point is ``Editor/Scripts/bootstrap.py``
(O3DE's auto-loaded project bootstrap, runs early enough).

The handler returned by ``ActionManagerRegistrationNotificationBusHandler()``
is kept alive in a module-level variable — if it's GC'd, the bus
disconnects and our callbacks never fire.
"""
from __future__ import annotations

# Editor-side predefined slugs — these are the identifiers the Editor itself
# already registered for its main window's action context and top menubar.
_EDITOR_CONTEXT = "o3de.context.editor.mainwindow"
_EDITOR_MENUBAR = "o3de.menubar.editor.mainwindow"

# Our action / menu identifiers. Path-style ``o3de.action.<owner>.<name>``
# is the convention every stock gem follows.
_MENU_ID          = "o3de.menu.xxproject"
_ACTION_START     = "o3de.action.xxproject.mcp_start"
_ACTION_STOP      = "o3de.action.xxproject.mcp_stop"
_ACTION_STATUS    = "o3de.action.xxproject.mcp_status"
_ACTION_PUMP_LIST = "o3de.action.xxproject.maf_pump_list"
_ACTION_PUMP      = "o3de.action.xxproject.maf_pump"
_ACTION_RELOAD    = "o3de.action.xxproject.reload_tools"

# Module-level so the handler outlives register_menu() — if it were a local
# the bus would disconnect on GC and the hook callbacks would never run.
_handler = None


def _print(msg: str) -> None:
    print(f"[xxproject_mcp] {msg}")


# --- click handlers (run on the Editor main thread when user clicks) ---


def _do_start() -> None:
    from . import bootstrap
    _print(bootstrap.start_server())


def _do_stop() -> None:
    from . import bootstrap
    _print(bootstrap.stop_server())


def _do_status() -> None:
    from . import bootstrap
    _print(bootstrap.server_status())


def _do_pump() -> None:
    from . import maf_pump
    summary = maf_pump.pump()
    _print(
        f"pump: {summary['succeeded']} OK, {summary['failed']} FAIL "
        f"out of {summary['found']} pending"
    )


def _do_pump_list() -> None:
    from . import maf_pump
    items = maf_pump.list_pending()
    if not items:
        _print("no pending MAF scene tasks")
        return
    _print(f"{len(items)} pending MAF scene task(s):")
    for it in items:
        _print(f"  [{it['task_id']} attempt {it['attempt']}] {it['summary']}")


def _do_reload() -> None:
    """V9.3 dev-loop helper — reloads every tool module so edits to
    Editor-side mcp tool source pick up without restarting Editor."""
    from . import reload_tools
    out = reload_tools()
    _print(f"reload_tools: {out['reloaded']} modules reloaded, {out['tool_count']} tools registered")


# --- hook callbacks (called by the Editor's action manager during its
# registration cycle, in the order declared in
# ActionManagerRegistrationNotificationBus.h) ---


def _on_menu_registration(parameters) -> None:    # noqa: ARG001 — engine signature
    import azlmbr.action
    import azlmbr.bus
    props = azlmbr.action.MenuProperties()
    props.name = "XXProject"
    azlmbr.action.MenuManagerPythonRequestBus(
        azlmbr.bus.Broadcast, "RegisterMenu", _MENU_ID, props
    )


def _on_action_registration(parameters) -> None:    # noqa: ARG001
    import azlmbr.action
    import azlmbr.bus
    actions = (
        (_ACTION_START,     "Start MCP Server",        _do_start),
        (_ACTION_STOP,      "Stop MCP Server",         _do_stop),
        (_ACTION_STATUS,    "MCP Status",              _do_status),
        (_ACTION_PUMP_LIST, "List MAF Scene Tasks",    _do_pump_list),
        (_ACTION_PUMP,      "Process MAF Scene Tasks", _do_pump),
        (_ACTION_RELOAD,    "Reload Tool Modules",     _do_reload),
    )
    for action_id, label, handler in actions:
        props = azlmbr.action.ActionProperties()
        props.name = label
        props.description = f"xxproject_mcp: {label}"
        props.category = "XXProject"
        azlmbr.action.ActionManagerPythonRequestBus(
            azlmbr.bus.Broadcast,
            "RegisterAction",
            _EDITOR_CONTEXT,
            action_id,
            props,
            handler,
        )


def _on_menu_binding(parameters) -> None:    # noqa: ARG001
    import azlmbr.action
    import azlmbr.bus
    # Group server-control actions, separator, then MAF actions.
    items_with_sort = (
        (_ACTION_START,      100),
        (_ACTION_STOP,       200),
        (_ACTION_STATUS,     300),
        (_ACTION_PUMP_LIST,  500),
        (_ACTION_PUMP,       600),
        (_ACTION_RELOAD,     800),    # V9.3 dev-loop helper, after MAF group
    )
    for action_id, sort_index in items_with_sort:
        azlmbr.action.MenuManagerPythonRequestBus(
            azlmbr.bus.Broadcast,
            "AddActionToMenu",
            _MENU_ID,
            action_id,
            sort_index,
        )
    # Separator between server-control group and MAF group.
    azlmbr.action.MenuManagerPythonRequestBus(
        azlmbr.bus.Broadcast, "AddSeparatorToMenu", _MENU_ID, 400
    )
    # Separator before the dev helper (Reload Tool Modules).
    azlmbr.action.MenuManagerPythonRequestBus(
        azlmbr.bus.Broadcast, "AddSeparatorToMenu", _MENU_ID, 700
    )
    # Hang the XXProject menu off the editor's main menubar.
    azlmbr.action.MenuManagerPythonRequestBus(
        azlmbr.bus.Broadcast,
        "AddMenuToMenuBar",
        _EDITOR_MENUBAR,
        _MENU_ID,
        1000,
    )


def register_menu() -> None:
    """Idempotent install. Connects an ActionManager registration handler
    and routes our menu/action wiring through the engine's three hook
    phases. Safe to call multiple times — second call is a no-op since
    we keep the handler alive in ``_handler``."""
    global _handler
    if _handler is not None:
        _print("register_menu: handler already connected, skipping")
        return

    try:
        import azlmbr.action
    except ImportError as exc:
        _print(f"register_menu: azlmbr.action import failed ({exc}); menu cannot install")
        return

    handler_cls = getattr(
        azlmbr.action, "ActionManagerRegistrationNotificationBusHandler", None
    )
    if handler_cls is None:
        _print(
            "register_menu: ActionManagerRegistrationNotificationBusHandler "
            "not exposed by this Editor build; menu cannot install"
        )
        return

    h = handler_cls()
    h.connect()
    h.add_callback("OnMenuRegistrationHook", _on_menu_registration)
    h.add_callback("OnActionRegistrationHook", _on_action_registration)
    h.add_callback("OnMenuBindingHook", _on_menu_binding)
    _handler = h    # KEEP ALIVE — losing this ref disconnects the bus
    _print("register_menu: hooks connected for XXProject menu")
