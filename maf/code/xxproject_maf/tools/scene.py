"""MAF-side helpers for talking to ``xxproject_mcp`` (the live Editor server).

Wraps ``tools/mcp.py``'s low-level ``mcp_call`` with three patterns the
rest of MAF actually needs:

  - :func:`mcp_batch`        — fire a list of mcp ops in one HTTP round
                                trip (the path for level construction)
  - :func:`mcp_entity_list`  — query current scene state (used by
                                SceneVerifier to confirm specs landed)
  - :func:`require_mcp_alive`— preflight gate: refuses cleanly when
                                Editor / MCP server isn't running so a
                                level_designer task fails loud instead
                                of timing out

All wrappers reuse :func:`is_mcp_server_alive` + :func:`mcp_call` from
``tools.mcp``. No new HTTP path is introduced — the only thing this
file adds is *call shape* and *error vocabulary* tuned for verifiers
and apply layers.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Optional

from .mcp import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT_SEC,
    McpCallResult,
    is_mcp_server_alive,
    mcp_call,
)


@dataclass(frozen=True)
class BatchResult:
    """Outcome of a ``batch_run`` call.

    ``ok`` is True only if the entire batch ran without any per-op
    failure. ``per_op`` mirrors the server's ``results`` array, one
    entry per submitted op (each: ``{"ok": bool, "result": ..., "error": ...}``).
    ``failed_at`` is the 0-based index of the first failure, or None.
    """

    ok: bool
    per_op: tuple[dict, ...]
    failed_at: Optional[int]
    error: Optional[str]    # populated on transport / refusal failure


def mcp_batch(
    ops: Iterable[dict],
    *,
    stop_on_error: bool = True,
    base_url: str = DEFAULT_BASE_URL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
) -> BatchResult:
    """Send a batch of operations to the live Editor.

    Each op is a ``{"tool": "<name>", "args": {...}}`` dict. The MCP
    server runs them sequentially on the Editor main thread (one drain
    cycle per chunk). Returns a :class:`BatchResult` with per-op results.

    ``stop_on_error=True`` (default) halts the batch at the first failed
    op — usually what you want for atomic level construction. Set
    False for "best-effort" cleanup batches.
    """
    op_list = list(ops)
    result: McpCallResult = mcp_call(
        "batch_run",
        {"ops": op_list, "stop_on_error": stop_on_error},
        base_url=base_url,
        timeout_sec=timeout_sec,
    )
    if not result.ok:
        return BatchResult(
            ok=False, per_op=(), failed_at=None,
            error=result.error or "mcp_call failed",
        )
    payload = result.payload or {}
    server_result = payload.get("result") or {}
    per_op = tuple(server_result.get("results", []))
    failed_at_raw = server_result.get("failed_at")
    # ``failed_at`` is None on success, or a 0-based index on failure.
    # Being explicit because ``0 or -1 == -1`` (Python treats 0 as falsy).
    failed_at = failed_at_raw if isinstance(failed_at_raw, int) and failed_at_raw >= 0 else None
    if failed_at is None:
        return BatchResult(ok=True, per_op=per_op, failed_at=None, error=None)
    if 0 <= failed_at < len(per_op):
        op_err = per_op[failed_at].get("error", "unknown") if isinstance(per_op[failed_at], dict) else "unknown"
    else:
        op_err = "unknown (index out of range)"
    return BatchResult(
        ok=False, per_op=per_op, failed_at=failed_at,
        error=f"op[{failed_at}] failed: {op_err}",
    )


def mcp_entity_list(
    *,
    base_url: str = DEFAULT_BASE_URL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
) -> list[dict]:
    """Fetch every entity in the current level (id + name).

    Returns the bare list ``[{"entity_id": "...", "name": "..."}]`` or
    an empty list on transport / server failure (caller decides how to
    react — usually "treat as unverified" rather than "crash"). Stays
    quiet on failure so a verifier loop can use this without each call
    having to handle exceptions.
    """
    result = mcp_call(
        "entity_list", {},
        base_url=base_url,
        timeout_sec=timeout_sec,
    )
    if not result.ok or not isinstance(result.payload, dict):
        return []
    server_result = result.payload.get("result") or {}
    entities = server_result.get("entities", [])
    return entities if isinstance(entities, list) else []


@dataclass(frozen=True)
class McpAvailability:
    """Result of a preflight liveness probe + level state check."""

    alive: bool
    level_loaded: bool
    level_name: str
    refusal_reason: Optional[str]


def require_mcp_alive(
    *,
    base_url: str = DEFAULT_BASE_URL,
    require_level: bool = True,
) -> McpAvailability:
    """Preflight check for level_designer / scene-mutating tasks.

    Returns an :class:`McpAvailability` describing the current state.
    Usage pattern in apply layer / specialist:

        avail = require_mcp_alive()
        if not avail.alive:
            return SpecialistResult(ok=False, refusal_reason=avail.refusal_reason)

    ``require_level=True`` (default) treats "MCP up but no level open"
    as a refusal — the only thing entity_create can do without a level
    is fail. Set False for tasks that only need MCP to be reachable
    (e.g. opening / creating a level).
    """
    if not is_mcp_server_alive(base_url=base_url):
        return McpAvailability(
            alive=False, level_loaded=False, level_name="",
            refusal_reason=(
                "MCP server is not running on " + base_url + ". "
                "Open the Editor + run `import xxproject_mcp; xxproject_mcp.start()` "
                "in its Python console."
            ),
        )

    info = mcp_call("level_info", {}, base_url=base_url)
    payload = info.payload if info.ok and isinstance(info.payload, dict) else {}
    server_result = payload.get("result") or {}
    level_loaded = bool(server_result.get("loaded"))
    level_name = str(server_result.get("name", ""))

    if require_level and not level_loaded:
        return McpAvailability(
            alive=True, level_loaded=False, level_name="",
            refusal_reason=(
                "MCP server is up but no level is loaded. "
                "Open / create a level in Editor first (File → New Level)."
            ),
        )

    return McpAvailability(
        alive=True, level_loaded=level_loaded, level_name=level_name,
        refusal_reason=None,
    )
