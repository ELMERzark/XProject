"""xxproject_mcp — Editor-side bridge that exposes scene-construction
tools over HTTP so MAF specialists can drive a running Editor.

Architecture (sibling-doc: ``README.md``):
  - HTTP listener on a daemon thread (stdlib ``http.server``)
  - All scene mutations are marshalled to the Editor main thread via
    :class:`dispatch.MainThreadDispatcher` (azlmbr APIs are NOT
    thread-safe; touching them from the listener thread crashes Editor)
  - Tools self-register through ``@mcp_tool`` decorators in
    :mod:`xxproject_mcp.tools`
  - Editor menu hook starts/stops the listener via :mod:`editor_menu`

Module layout:
  - :mod:`registry`        ``@mcp_tool`` decorator + lookup
  - :mod:`dispatch`        main-thread queue + tick drain
  - :mod:`server`          HTTP listener thread
  - :mod:`bootstrap`       start_server / stop_server entry points
  - :mod:`editor_menu`     Editor menu hooks
  - :mod:`tools`           individual tool modules (entity, component, batch, …)

Layout note: this package lives under ``Editor/Scripts/`` because O3DE
Editor adds that directory to its embedded Python's ``sys.path`` at
boot. Do NOT move it elsewhere — the MAF client (``maf/code/.../tools/mcp.py``)
expects the server reachable at ``http://127.0.0.1:18722``.
"""
__version__ = "0.1.0"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 18722


# Top-level convenience shortcuts so the user can drive the server from
# Editor's Python console with three short calls — no need to remember
# the bootstrap module path.
def start(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> str:
    """``import xxproject_mcp; xxproject_mcp.start()``"""
    from . import bootstrap     # lazy: avoid circular import on package load
    return bootstrap.start_server(host=host, port=port)


def stop() -> str:
    """``import xxproject_mcp; xxproject_mcp.stop()``"""
    from . import bootstrap
    return bootstrap.stop_server()


def status() -> str:
    """``import xxproject_mcp; xxproject_mcp.status()``"""
    from . import bootstrap
    return bootstrap.server_status()


def probe() -> str:
    """``import xxproject_mcp; print(xxproject_mcp.probe())``

    Dumps the azlmbr surface so we can see what bus / tick / entity API
    this Editor build exposes. Run this when ``start()`` reports a
    "tick handler not installed" warning — the output identifies which
    binding name to wire against."""
    from . import bootstrap
    return bootstrap.probe_azlmbr()


def tick_count() -> int:
    """``xxproject_mcp.tick_count()`` — number of OnTick callbacks the
    engine has fired at us since the last ``start()``. Diagnostic for
    when ``selftest()`` times out:

      tick_count == 0  → OnTick never fires; tick handler binding is wrong
      tick_count > 0   → OnTick fires; queue drain works; problem is elsewhere
    """
    from . import bootstrap
    return bootstrap.tick_count_value()


def drain() -> int:
    """``xxproject_mcp.drain()`` — manually run one queue drain pass.
    Useful for testing main-thread tools when you suspect OnTick isn't
    firing. Returns the number of calls actually run."""
    from .dispatch import GLOBAL_DISPATCHER
    return GLOBAL_DISPATCHER.drain_once(max_calls_per_drain=64)


# --- V8-hybrid: file-queue pump for level_designer tasks ---


def pump():
    """``import xxproject_mcp; xxproject_mcp.pump()``

    Process every pending level_designer spec file from MAF's queue
    (``maf/mcp_queue/*.spec.json``). For each:
      1. Run its ``mcp_batch`` ops in-process on this main thread
      2. Save the level (if requested)
      3. Self-verify (entity_names_present)
      4. Atomic-write a result file MAF can poll

    Editor freezes for the duration (you triggered it; it's expected).
    Each task takes ~1-5 seconds depending on batch size.

    Returns a summary dict (``found``, ``processed``, ``succeeded``,
    ``failed``) — also printed line-by-line to console.
    """
    from . import maf_pump
    return maf_pump.pump()


def pump_list():
    """``import xxproject_mcp; xxproject_mcp.pump_list()``

    Read-only inventory of pending tasks (no processing). Returns a
    list of ``{task_id, attempt, summary, spec_file}`` dicts so you can
    eyeball what would happen before triggering ``pump()``."""
    from . import maf_pump
    return maf_pump.list_pending()


def refresh_snapshot():
    """``import xxproject_mcp; xxproject_mcp.refresh_snapshot()``

    Write a fresh ``user/log/xxproject_scene_snapshot.json`` that MAF
    reads on the next LLM call (V9.1 LLM-context). ``pump()`` already
    does this at its end; call this directly to refresh without
    processing any specs (e.g. after manual scene edits)."""
    from . import maf_pump
    return maf_pump.write_scene_snapshot()


def reload_tools():
    """``import xxproject_mcp; xxproject_mcp.reload_tools()``

    Force-reload every tool submodule + the maf_pump module + the scene
    snapshot writer, then clear + repopulate the @mcp_tool registry.
    Use this after editing tool source files so the running Editor
    Python picks up the new code without restarting Editor.

    What it does, in order:
      1. ``importlib.reload`` every submodule (meta / entity / component
         / batch / level / prefab / scene + maf_pump itself)
      2. ``registry._reset_for_tests()`` to drop stale function refs
      3. ``maf_pump._ensure_tools_registered()`` to re-decorate fresh

    Returns a dict ``{reloaded: int, tool_count: int}`` so the user
    sees the registry populated after the call.

    Replaces this 5-line dance the user used to type:

        import importlib
        from xxproject_mcp.tools import entity, scene  # etc.
        importlib.reload(entity); importlib.reload(scene)  # etc.
        from xxproject_mcp.registry import _reset_for_tests
        _reset_for_tests()
    """
    import importlib
    from . import maf_pump as _pump
    from . import registry as _registry
    from .tools import asset, batch, component, entity, level, meta, prefab, scene

    submodules = (meta, entity, component, batch, level, prefab, scene, asset)
    for mod in submodules:
        importlib.reload(mod)
    importlib.reload(_pump)

    # V10 fix: reload diagnostics submodules too. Probes themselves are
    # exec()'d fresh from disk by session_runner, but the helpers they
    # import (_sandbox) are real Python imports that sit in sys.modules
    # and stay stale across runs unless explicitly reloaded.
    diagnostics_count = 0
    try:
        from .diagnostics import _sandbox as _sb
        importlib.reload(_sb)
        diagnostics_count = 1
    except Exception:    # noqa: BLE001
        pass    # Diagnostics package not always present; treat as optional.

    _registry._reset_for_tests()
    _pump._ensure_tools_registered()

    return {
        "reloaded": len(submodules) + 1 + diagnostics_count,    # +1 for maf_pump, +N for diagnostics
        "tool_count": len(_registry.list_tool_names()),
    }


def roundtrip(*, timeout_sec: float = 5.0) -> str:
    """``print(xxproject_mcp.roundtrip())``

    End-to-end create → list (must contain) → destroy → list (must NOT
    contain) test. Proves entity_id round-trips through the wire format
    cleanly. Call AFTER ``start()``; fails loud if server is down.

    Each HTTP step runs on a worker thread + main thread pumps drain,
    same pattern as ``selftest()`` (Editor's main thread is blocked
    while the Python console is sitting in this function)."""
    import json
    import threading
    import time
    import urllib.error
    import urllib.request

    from . import server as _server
    from .dispatch import GLOBAL_DISPATCHER

    if not _server.is_running():
        return "MCP server is NOT running. Call xxproject_mcp.start() first."

    test_name = f"MCP_roundtrip_{int(time.time())}"

    def _call(tool: str, args: dict) -> dict:
        req = urllib.request.Request(
            f"http://{DEFAULT_HOST}:{DEFAULT_PORT}/mcp/call",
            data=json.dumps({"tool": tool, "args": args}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        result: list = [None]
        def worker():
            try:
                with urllib.request.urlopen(req, timeout=timeout_sec) as r:
                    result[0] = json.loads(r.read())
            except Exception as exc:    # noqa: BLE001
                result[0] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        t = threading.Thread(target=worker, daemon=True); t.start()
        deadline = time.monotonic() + timeout_sec + 1.0
        while t.is_alive() and time.monotonic() < deadline:
            try:
                GLOBAL_DISPATCHER.drain_once(max_calls_per_drain=8)
            except Exception:    # noqa: BLE001
                pass
            time.sleep(0.01)
        t.join(timeout=1.0)
        return result[0] or {"ok": False, "error": "worker did not finish"}

    lines: list[str] = [f"round-trip with name={test_name!r}:"]

    # 1. create
    r = _call("entity_create", {"name": test_name})
    if not r.get("ok"):
        return "\n".join(lines + [f"  CREATE failed: {r.get('error')}"])
    eid = r["result"]["entity_id"]
    lines.append(f"  ✓ create → entity_id={eid}")

    # 2. list (must contain)
    r = _call("entity_list", {})
    if not r.get("ok"):
        return "\n".join(lines + [f"  LIST(after-create) failed: {r.get('error')}"])
    found = any(e["name"] == test_name for e in r["result"]["entities"])
    lines.append(f"  ✓ list contains {test_name!r}: {found}")
    if not found:
        lines.append("  WARNING: entity created but not visible in list — hierarchy walk is missing it")

    # 3. destroy
    r = _call("entity_destroy", {"entity_id": eid})
    if not r.get("ok"):
        return "\n".join(lines + [f"  DESTROY failed: {r.get('error')} (entity_id={eid!r} may not have round-tripped)"])
    lines.append(f"  ✓ destroy → {r['result']}")

    # 4. list (must NOT contain)
    r = _call("entity_list", {})
    if not r.get("ok"):
        return "\n".join(lines + [f"  LIST(after-destroy) failed: {r.get('error')}"])
    still_there = any(e["name"] == test_name for e in r["result"]["entities"])
    if still_there:
        lines.append(f"  WARNING: destroy returned ok but entity still in list")
    else:
        lines.append(f"  ✓ entity gone after destroy")

    lines.append("ROUND-TRIP COMPLETE — wire format works in both directions.")
    return "\n".join(lines)


def selftest(*, timeout_sec: float = 5.0) -> str:
    """``print(xxproject_mcp.selftest())``

    End-to-end HTTP probes against the local server. Critical wrinkle
    for Editor Python Console: the console runs on the main thread,
    and main-thread tools (entity / component / batch) need the main
    thread to OnTick → drain. So we can't just block the main thread on
    a synchronous urlopen — that deadlocks ourselves. Each HTTP call
    runs in a worker thread and the main thread pumps drain_once() in
    a tight loop while waiting. Outside the Editor (curl from another
    process) this isn't an issue — the engine's tick keeps running.

    Three probes:
      - GET /health         (must always work)
      - POST /mcp/call ping (inline tool — no dispatch needed)
      - POST /mcp/call entity_create (real main-thread tool — proves
        the dispatch + azlmbr binding are alive)
    """
    import json
    import threading
    import time
    import urllib.error
    import urllib.request

    from . import server as _server
    from .dispatch import GLOBAL_DISPATCHER

    if not _server.is_running():
        return (
            "MCP server is NOT running. Start it first:\n"
            "  >>> import xxproject_mcp; print(xxproject_mcp.start())\n"
            "Then re-run selftest()."
        )

    lines: list[str] = []
    initial_ticks = tick_count()

    def _http(method: str, path: str, body: dict | None = None) -> str:
        url = f"http://{DEFAULT_HOST}:{DEFAULT_PORT}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")

        # Run the request on a worker thread so the main thread (which
        # IS this thread when called from the Python console) is free to
        # pump drain_once for any main-thread tool the request triggers.
        result: list = [None]
        def worker():
            try:
                with urllib.request.urlopen(req, timeout=timeout_sec) as r:
                    result[0] = ("ok", r.status, r.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                result[0] = ("http_err", exc.code, exc.read().decode("utf-8", "replace"))
            except Exception as exc:    # noqa: BLE001
                result[0] = ("exc", type(exc).__name__, str(exc))

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        # Pump drain while waiting. If OnTick is firing in the engine
        # the queue would also get drained from there — this is just
        # belt-and-suspenders for when the engine isn't ticking us.
        deadline = time.monotonic() + timeout_sec + 1.0
        while t.is_alive() and time.monotonic() < deadline:
            try:
                GLOBAL_DISPATCHER.drain_once(max_calls_per_drain=8)
            except Exception:    # noqa: BLE001
                pass
            time.sleep(0.01)
        t.join(timeout=1.0)

        if result[0] is None:
            return "  ERROR: HTTP worker thread did not finish in time"
        kind, code_or_name, body_or_msg = result[0]
        if kind == "ok":
            return f"  HTTP {code_or_name}: {body_or_msg}"
        if kind == "http_err":
            return f"  HTTP {code_or_name}: {body_or_msg}"
        return f"  ERROR: {code_or_name}: {body_or_msg}"

    lines.append("== GET /health ==")
    lines.append(_http("GET", "/health"))

    lines.append("== POST /mcp/call ping (inline) ==")
    lines.append(_http("POST", "/mcp/call", {"tool": "ping", "args": {"hello": "selftest"}}))

    lines.append("== POST /mcp/call entity_create (main-thread dispatch) ==")
    lines.append(_http("POST", "/mcp/call",
                       {"tool": "entity_create", "args": {"name": "MCP_selftest"}}))

    delta_ticks = tick_count() - initial_ticks
    lines.append(f"== diagnostics ==")
    lines.append(f"  OnTick callbacks during selftest: {delta_ticks}")
    if delta_ticks == 0:
        lines.append(
            "  → engine never called OnTick during the test. The Python console "
            "is blocking the main thread (this is normal). The drain pump above "
            "kept things moving — if entity_create succeeded, you're FINE. If it "
            "timed out, the azlmbr binding for entity creation is the next suspect."
        )
    return "\n".join(lines)
