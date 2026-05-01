"""``batch_run`` — execute N tool calls in one HTTP round-trip.

Critical for large-scale map construction. Building a 1000-entity scene
via 1000 separate POSTs would burn ~30s on HTTP overhead alone (even
loopback). One ``batch_run`` POST stays under a second of HTTP cost,
and the main-thread dispatch can run all 1000 calls back-to-back.

Semantics:
  - ``ops`` is a list of ``{"tool": "<name>", "args": {...}}`` items
  - Each op runs sequentially on the main thread (within one drain
    cycle, batched so map building doesn't stutter Editor over many
    frames). The next op sees side effects of the previous.
  - ``stop_on_error`` (default True) — first failed op halts the batch.
    Set False to keep going (useful for "best-effort" cleanup batches).
  - Result is a per-op list ``[{"ok": ..., "result": ..., "error": ...}, ...]``
    so the caller can correlate index → outcome.

Why batch is itself a main-thread tool: each inner op MAY be a main-
thread tool (entity_create, component_add). Doing the dispatch ONCE
per batch (rather than per-op) keeps the listener thread out of the
inner loop and avoids 1000 ``threading.Event`` waits for one batch.
"""
from __future__ import annotations

from typing import Any

from ..registry import get_tool, mcp_tool


@mcp_tool(
    "batch_run",
    summary="Run N tool calls sequentially on the Editor main thread.",
    requires_main_thread=True,
)
def batch_run(args: dict) -> dict:
    ops = args.get("ops")
    stop_on_error = bool(args.get("stop_on_error", True))

    if not isinstance(ops, list):
        raise ValueError("'ops' must be a list of {tool, args} items")

    results: list[dict[str, Any]] = []
    failed_at: int | None = None

    for i, op in enumerate(ops):
        if not isinstance(op, dict):
            results.append({"ok": False, "error": f"op[{i}] not an object"})
            failed_at = i
            if stop_on_error:
                break
            continue

        tool_name = op.get("tool")
        op_args = op.get("args") or {}
        if not isinstance(tool_name, str) or not tool_name:
            results.append({"ok": False, "error": f"op[{i}] missing 'tool' string"})
            failed_at = i
            if stop_on_error:
                break
            continue
        if not isinstance(op_args, dict):
            results.append({"ok": False, "error": f"op[{i}] 'args' not an object"})
            failed_at = i
            if stop_on_error:
                break
            continue

        record = get_tool(tool_name)
        if record is None:
            results.append({"ok": False, "error": f"op[{i}] no such tool: {tool_name}"})
            failed_at = i
            if stop_on_error:
                break
            continue

        # Refuse nested batch — keeps semantics + error attribution simple.
        # If the user really needs nested batching, they can flatten on the
        # client side; complicates 0 things to forbid here.
        if tool_name == "batch_run":
            results.append({"ok": False, "error": f"op[{i}] nested batch_run is not allowed"})
            failed_at = i
            if stop_on_error:
                break
            continue

        try:
            value = record.fn(op_args)
            results.append({"ok": True, "result": value})
        except BaseException as exc:    # noqa: BLE001
            results.append({"ok": False, "error": f"{type(exc).__name__}: {exc}"})
            if failed_at is None:
                failed_at = i
            if stop_on_error:
                break

    return {
        "count": len(results),
        "failed_at": failed_at,
        "results": results,
    }
