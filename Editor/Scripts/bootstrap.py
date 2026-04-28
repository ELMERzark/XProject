"""XXProject Editor Python bootstrap.

O3DE EditorPythonBindings automatically executes this file when Editor starts,
because it lives under <project>/Editor/Scripts/bootstrap.py.

This script runs inside O3DE Editor Python 3.10. Do not import maf_venv or any
Python 3.13-only packages here.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path


def _log(message):
    line = "[XXProject:MCP] {}".format(message)
    print(line)
    try:
        script_dir = Path(__file__).resolve().parent
        project_root = script_dir.parents[1]
        log_path = project_root / "maf" / "mcp" / "editor_mcp_runtime.log"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with log_path.open("a", encoding="utf-8", newline="\r\n") as handle:
            handle.write("[{}] {}\n".format(timestamp, line))
    except Exception:
        pass


def _main():
    script_dir = Path(__file__).resolve().parent
    if str(script_dir) not in sys.path:
        sys.path.insert(0, str(script_dir))

    try:
        from xxproject_mcp.server import start_from_project
    except Exception as exc:  # pragma: no cover - Editor startup guard
        _log("failed to import server: {}".format(exc))
        return

    try:
        project_root = script_dir.parents[1]
        state = start_from_project(project_root)
        _log("HTTP MCP server {} at {}".format(state["status"], state["url"]))
    except Exception as exc:  # pragma: no cover - Editor startup guard
        _log("failed to start server: {}".format(exc))


_main()
