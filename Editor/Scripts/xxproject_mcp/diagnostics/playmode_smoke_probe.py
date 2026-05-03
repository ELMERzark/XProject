"""V10.3 M6 -- PlayMode smoke verifier.

Cheapest possible "the Lua script actually runs" check: grep the
Editor log for the V10.1 M1 sentinel string ``[V10_M1_HELLO_ACTIVATE]``.

OnActivate semantics in O3DE Lua Script Component:
  - The script's ``OnActivate`` fires when the **component is activated**
    on its entity. In Edit Mode this happens when the entity is loaded
    OR when the Script Asset reference is changed.
  - In PlayMode it fires when the runtime entity activates.

Both modes write the sentinel to Editor.log via ``Debug.Log``. So the
"smoke" check is just: has the sentinel ever appeared since this
probe last cleared its baseline?

Run from Editor Python Console:

    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/playmode_smoke_probe.py").read())

Pre-req:
  - V10.1 M2 ``lua_attach_probe.py`` ran successfully and the
    ``V10_M2_LuaAttach`` entity has a Lua Script component bound to
    ``Assets/Scripts/Hello.lua`` (or any equivalent setup).
  - Optional: user toggled Ctrl+G (PlayMode) and back recently.

If the marker is found -> V10 end-to-end is alive (engine loaded the
script, executed Lua, ran Debug.Log, log file received it). If NOT
found -> check the lua_attach probe log first; the attach itself may
have failed silently.

Logs to ``user/log/xxproject_playmode_smoke.log`` with summary +
the last 3 marker lines from Editor.log.
"""
from __future__ import annotations

import os
import time


_LOG_PATH = None
_MARKER_ACTIVATE = "[V10_M1_HELLO_ACTIVATE]"
_MARKER_DEACTIVATE = "[V10_M1_HELLO_DEACTIVATE]"


def _setup_log():
    global _LOG_PATH
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        # exec(open(...).read()) strips __file__ from globals; anchor off
        # the xxproject_mcp package instead (always imported by this point).
        import xxproject_mcp as _pkg
        here = os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), 'diagnostics')
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    log_dir = os.path.join(project_root, "user", "log")
    os.makedirs(log_dir, exist_ok=True)
    _LOG_PATH = os.path.join(log_dir, "xxproject_playmode_smoke.log")
    with open(_LOG_PATH, "w", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] playmode smoke started\n")
    return os.path.join(log_dir, "Editor.log")


def _log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}\n"
    print(line.rstrip())
    if _LOG_PATH is None:
        return
    with open(_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass


def grep_editor_log(editor_log_path):
    """Return ``(activate_lines, deactivate_lines)`` from Editor.log.
    Reads the file with ``errors='replace'`` so log encoding glitches
    don't crash the probe."""
    if not os.path.exists(editor_log_path):
        _log(f"FAIL -- Editor.log not found at {editor_log_path}")
        return [], []
    size = os.path.getsize(editor_log_path)
    _log(f"Editor.log: {size} bytes at {editor_log_path}")

    activate = []
    deactivate = []
    try:
        with open(editor_log_path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                if _MARKER_ACTIVATE in ln:
                    activate.append(ln.rstrip())
                elif _MARKER_DEACTIVATE in ln:
                    deactivate.append(ln.rstrip())
    except OSError as exc:
        _log(f"FAIL -- could not read Editor.log: {exc}")
        return [], []
    return activate, deactivate


def run_all():
    editor_log = _setup_log()
    activate, deactivate = grep_editor_log(editor_log)

    _log(f"sentinel {_MARKER_ACTIVATE} count: {len(activate)}")
    _log(f"sentinel {_MARKER_DEACTIVATE} count: {len(deactivate)}")

    if activate:
        _log("last 3 activate lines:")
        for ln in activate[-3:]:
            _log(f"  {ln}")
        _log("")
        _log("PASS -- V10 end-to-end alive: Lua script loaded, OnActivate")
        _log("       executed, Debug.Log reached Editor.log.")
    else:
        _log("FAIL -- no activate marker in Editor.log. Possible causes:")
        _log("       1. lua_attach_probe.py never ran successfully")
        _log("          (no entity has Hello.lua attached)")
        _log("       2. Lua Script component activated before this Editor")
        _log("          session started (try toggling PlayMode now: Ctrl+G,")
        _log("          wait 2s, Ctrl+G again, then re-run this probe)")
        _log("       3. Script has a syntax error AP refused (check")
        _log("          Editor.log for AP error lines mentioning Hello.lua)")


run_all()
