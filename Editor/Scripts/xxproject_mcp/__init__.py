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


def selftest(*, timeout_sec: float = 3.0) -> str:
    """``print(xxproject_mcp.selftest())``

    Runs end-to-end HTTP probes against the local server FROM the same
    Editor process. Bypasses curl / firewall / shell quoting weirdness.
    Returns a multi-line report:
      - GET /health         (must always work)
      - POST /mcp/call ping (must always work — inline tool)
      - POST /mcp/call entity_create (probes the main-thread dispatcher
        + actual azlmbr binding; will time out if tick handler missing)

    Run after ``start()`` to confirm the server is actually serving."""
    import json
    import urllib.error
    import urllib.request

    lines: list[str] = []

    def _http(method: str, path: str, body: dict | None = None) -> str:
        url = f"http://{DEFAULT_HOST}:{DEFAULT_PORT}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as r:
                return f"  HTTP {r.status}: {r.read().decode('utf-8')}"
        except urllib.error.HTTPError as exc:
            return f"  HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')}"
        except Exception as exc:    # noqa: BLE001
            return f"  ERROR: {type(exc).__name__}: {exc}"

    lines.append("== GET /health ==")
    lines.append(_http("GET", "/health"))

    lines.append("== POST /mcp/call ping (inline) ==")
    lines.append(_http("POST", "/mcp/call", {"tool": "ping", "args": {"hello": "selftest"}}))

    lines.append("== POST /mcp/call entity_create (main-thread dispatch) ==")
    lines.append(_http("POST", "/mcp/call",
                       {"tool": "entity_create", "args": {"name": "MCP_selftest"}}))

    return "\n".join(lines)
