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
