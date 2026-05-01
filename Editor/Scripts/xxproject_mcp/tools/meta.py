"""Meta tools — no Editor needed, run on the listener thread directly.

These are the building blocks for client-side liveness checks and tool
discovery. They never touch ``azlmbr`` so :func:`mcp_tool` flags them
``requires_main_thread=False`` to skip the dispatch queue.
"""
from __future__ import annotations

from typing import Any

from .. import __version__
from ..registry import all_records, mcp_tool


@mcp_tool("ping", summary="Liveness check — returns server version.", requires_main_thread=False)
def ping(args: dict) -> dict:
    """Cheap end-to-end probe: client sees a 200 + version, server proves
    request parsing + JSON encode work end-to-end. Doesn't touch Editor."""
    return {"version": __version__, "echo": args}


@mcp_tool("list_tools", summary="Enumerate registered tools (name + summary).", requires_main_thread=False)
def list_tools(args: dict) -> list[dict[str, Any]]:
    """Surface inventory for client-side tool discovery and audit
    dumps. No filtering yet — return all; ~30 tools fits easily."""
    return [
        {
            "name": r.name,
            "summary": r.summary,
            "requires_main_thread": r.requires_main_thread,
        }
        for r in all_records()
    ]
