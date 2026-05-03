"""XXProject Editor bootstrap — auto-loaded by O3DE on Editor startup.

Discovery: ``EditorPythonBindings::PythonSystemComponent::ExecuteBootstrapScripts``
walks the python-path stack populated by ``DiscoverPythonPaths`` and
executes ``bootstrap.py`` in each. The project's ``Editor/Scripts/`` is on
that stack (engine source: ``Gems/EditorPythonBindings/Code/Source/PythonSystemComponent.cpp``
line 527), so this file runs once per Editor boot, before the action
manager's registration cycle — which is the window we need.

Sole job: call ``xxproject_mcp.editor_menu.register_menu()`` so the
``XXProject`` menu appears under the Editor menubar without the user
having to type anything in the Python Console.

Pattern follows O3DE's stock ``Templates/PythonToolGem/.../bootstrap.py``
+ the working ``DccScriptingInterface`` gem bootstrap: ``__main__`` guard
+ try/except so a transient API mismatch never aborts Python init.
"""
if __name__ == "__main__":
    try:
        from xxproject_mcp.editor_menu import register_menu
        register_menu()
    except Exception as exc:    # noqa: BLE001 — bootstrap must never abort Editor boot
        print(f"[xxproject_mcp.bootstrap] register_menu failed: {type(exc).__name__}: {exc}")
        print("[xxproject_mcp.bootstrap] fall back: open Python Console and run")
        print("[xxproject_mcp.bootstrap]   >>> import xxproject_mcp.editor_menu as m; m.register_menu()")
