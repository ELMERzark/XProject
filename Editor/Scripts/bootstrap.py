"""XXProject Editor bootstrap — auto-loaded by O3DE on Editor startup.

Discovery: ``EditorPythonBindings::PythonSystemComponent::ExecuteBootstrapScripts``
walks the python-path stack, runs ``bootstrap.py`` from each entry. The
project's ``Editor/Scripts/`` is on that stack (engine source:
``Gems/EditorPythonBindings/Code/Source/PythonSystemComponent.cpp``,
``DiscoverPythonPaths`` line 527), so this file is invoked once per Editor
boot, after Python initialization but as part of the early Editor lifecycle.

Sole job: install the ``XXProject`` menu (Start/Stop MCP Server, MCP Status,
Process MAF Scene Tasks, List MAF Scene Tasks) so the user does not have to
type ``xxproject_mcp.editor_menu.register_menu()`` in the Python Console
after every Editor restart.

Pattern follows O3DE's stock ``Templates/PythonToolGem/.../bootstrap.py``:
``if __name__ == '__main__'`` guard + try/except — if the Editor's Action
Manager API is not yet ready or anything else raises, we log to console and
keep going rather than aborting Python init.
"""
if __name__ == "__main__":
    try:
        from xxproject_mcp.editor_menu import register_menu
        register_menu()
    except Exception as exc:    # noqa: BLE001 — bootstrap must never abort Editor boot
        print(f"[xxproject_mcp.bootstrap] menu install failed: {type(exc).__name__}: {exc}")
        print("[xxproject_mcp.bootstrap] fall back: open the Python Console and run")
        print("[xxproject_mcp.bootstrap]   >>> import xxproject_mcp.editor_menu as m; m.register_menu()")
