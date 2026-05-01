"""Tool registry.

Each tool is a Python callable taking a single ``args: dict`` and
returning anything JSON-serializable. Tools self-register via the
``@mcp_tool("<name>")`` decorator at import time. ``server.py`` looks
the callable up by name in :func:`get_tool` when a request arrives.

Why a flat string-keyed dict (instead of importing module paths
dynamically): MAF specialists / verifiers compose their requests as
``{"tool": "entity_create", "args": {...}}``. Keeping the lookup table
explicit + flat means one print-out enumerates the entire surface; new
tools are visible in :func:`list_tool_names` immediately, no scanning
of azlmbr namespaces needed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional


ToolFn = Callable[[dict], Any]


@dataclass(frozen=True)
class ToolRecord:
    """Metadata for a registered tool (decorator-time)."""

    name: str
    fn: ToolFn
    summary: str             # one-line description for ``list_tools``
    requires_main_thread: bool   # True for any azlmbr-touching tool


_TOOLS: dict[str, ToolRecord] = {}


def mcp_tool(
    name: str,
    *,
    summary: str = "",
    requires_main_thread: bool = True,
) -> Callable[[ToolFn], ToolFn]:
    """Register ``fn`` under ``name``. Re-registration replaces silently
    (lets a tool module be re-imported during dev iteration).

    ``requires_main_thread=False`` is for pure-Python helpers (``ping``,
    ``list_tools``) that don't touch ``azlmbr`` and can run on the
    listener thread directly — saves a tick of latency.
    """
    if not name or not isinstance(name, str):
        raise ValueError(f"tool name must be a non-empty string, got {name!r}")

    def decorator(fn: ToolFn) -> ToolFn:
        _TOOLS[name] = ToolRecord(
            name=name,
            fn=fn,
            summary=summary or (fn.__doc__ or "").strip().splitlines()[0] if fn.__doc__ else summary,
            requires_main_thread=requires_main_thread,
        )
        return fn
    return decorator


def get_tool(name: str) -> Optional[ToolRecord]:
    """Lookup; returns ``None`` for unknown name. Server treats that as
    a 404-style refusal rather than throwing — callers see a clean
    ``{"ok": false, "error": "no such tool: <name>"}``."""
    return _TOOLS.get(name)


def list_tool_names() -> list[str]:
    """Sorted snapshot of registered tool names — used by the ``list_tools``
    meta-tool and by tests asserting full surface coverage."""
    return sorted(_TOOLS.keys())


def all_records() -> list[ToolRecord]:
    """Sorted by name — for audit / debug dumps."""
    return [_TOOLS[n] for n in list_tool_names()]


def _reset_for_tests() -> None:
    """Test helper. Production code never calls this."""
    _TOOLS.clear()
