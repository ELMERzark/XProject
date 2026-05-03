"""Editor-side processor for level_designer task spec files.

Triggered manually from Editor's Python Console:

    >>> import xxproject_mcp; xxproject_mcp.pump()

All work runs on the Editor main thread (the console IS main thread)
so ``azlmbr`` calls are safe. No HTTP, no daemon threads, no dispatcher
queue — direct in-process Python calls to the registered ``@mcp_tool``
implementations. This is the workaround for the GIL-starvation issue
that blocked V8's HTTP-from-MAF approach (see MCP_v0_postmortem doc).

Spec / result schema MUST stay in sync with
``maf/code/xxproject_maf/tools/scene_spec.py`` (the MAF-side authoring
half). A cross-sync test in ``tests/test_pump.py`` enforces version
match. We hand-roll the JSON shape here rather than import scene_spec
because Editor's embedded Python lacks ``xxproject_maf``'s pydantic /
openai deps.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from . import __version__
from .registry import get_tool


def _ensure_tools_registered() -> None:
    """Make sure @mcp_tool implementations are in the registry before
    pump() dispatches. Defends against M6's smoke bug: user calls
    ``xxproject_mcp.pump()`` without ever calling ``start()`` → tool
    side-effect imports never fired → every batch op gets
    'no such tool: entity_create'.

    Probe: registry empty? Then reload every tool submodule.
    Tests that register their own fakes (via @mcp_tool in test setup)
    leave the registry non-empty after their setup, so this short-
    circuits — fakes are preserved.
    """
    from .registry import list_tool_names
    if list_tool_names():
        return    # already populated (real or test-fake — caller's choice)
    import importlib
    from .tools import asset, batch, component, entity, level, meta, prefab, scene
    for mod in (meta, entity, component, batch, level, prefab, scene, asset):
        importlib.reload(mod)


# Bump in lockstep with xxproject_maf.tools.scene_spec.SCHEMA_VERSION.
# Mismatched spec → pump writes a failure result with a clear error.
SCHEMA_VERSION = 1

# Scene snapshot version + filename. MAF reads the file at this exact
# path before invoking the LLM (V9.1 LLM-context). MUST match
# ``xxproject_maf.tools.scene_snapshot.SCENE_SNAPSHOT_RELATIVE_PATH``.
SCENE_SNAPSHOT_VERSION = 1
SCENE_SNAPSHOT_FORMAT = "scene_snapshot/v1"
SCENE_SNAPSHOT_RELATIVE_PATH = ("user", "log", "xxproject_scene_snapshot.json")


def default_scene_snapshot_path() -> Path:
    """``<project>/user/log/xxproject_scene_snapshot.json`` — same project
    root resolution as ``_default_queue_dir`` (4 parents up from this
    file). MAF side derives the same path from its own project root."""
    return (
        Path(__file__).resolve().parent.parent.parent.parent
        .joinpath(*SCENE_SNAPSHOT_RELATIVE_PATH)
    )


def write_scene_snapshot(*, path: Optional[Path] = None) -> dict:
    """Run ``scene_query`` and atomic-write the snapshot to disk.

    Returns a small report dict:
      ``{"ok": bool, "path": str, "entity_count": int|None, "error": str|None}``

    Defensive: never raises. If the underlying tool throws (no level
    loaded, azlmbr binding missing, etc.), still write a marker file
    with ``ok=false`` + the exception so MAF sees something rather than
    a stale snapshot from minutes ago.
    """
    target = path or default_scene_snapshot_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    written_at = _now_iso()

    error: Optional[str] = None
    scene: Optional[dict] = None
    try:
        _ensure_tools_registered()
        from .registry import get_tool
        rec = get_tool("scene_query")
        if rec is None:
            error = "scene_query tool not registered"
        else:
            # V9.5: pull component properties by default — adds ~1-3s to
            # snapshot but gives the LLM the data needed for "use the
            # same mesh as Ground" / "switch the light to red" tasks.
            scene = rec.fn({"include_component_properties": True})
    except Exception as exc:    # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"

    payload = {
        "version": SCENE_SNAPSHOT_VERSION,
        "snapshot_format": SCENE_SNAPSHOT_FORMAT,
        "written_at": written_at,
        "writer_pid": os.getpid(),
        "ok": error is None,
        "error": error,
        "scene": scene,
    }
    try:
        _atomic_write_json(target, payload)
    except Exception as exc:    # noqa: BLE001 — snapshot must never crash caller
        return {
            "ok": False,
            "path": str(target),
            "entity_count": None,
            "error": f"snapshot write failed: {type(exc).__name__}: {exc}",
        }

    return {
        "ok": error is None,
        "path": str(target),
        "entity_count": (scene or {}).get("entity_count"),
        "error": error,
    }


def _safe_write_snapshot() -> None:
    """Wrap ``write_scene_snapshot`` in a never-raises shell so a snapshot
    bug or bus failure can't bubble out of ``pump()`` and lose all the
    actual per-spec result info we just produced. Logs outcome."""
    try:
        snap = write_scene_snapshot()
    except Exception as exc:    # noqa: BLE001
        print(f"[pump] scene snapshot CRASHED: {type(exc).__name__}: {exc}")
        return
    if snap.get("ok"):
        print(f"[pump] scene snapshot written: {snap.get('entity_count')} entities → {snap.get('path')}")
    else:
        print(f"[pump] scene snapshot FAILED: {snap.get('error')} (kept previous snapshot at {snap.get('path')})")


def _default_queue_dir() -> Path:
    """Resolve maf/mcp_queue/ relative to this file.

    Layout:
        Editor/Scripts/xxproject_mcp/maf_pump.py  ← __file__
            .parent                                = xxproject_mcp/
            .parent.parent                         = Scripts/
            .parent.parent.parent                  = Editor/
            .parent.parent.parent.parent           = XXProject/  (project root)
    """
    return Path(__file__).resolve().parent.parent.parent.parent / "maf" / "mcp_queue"


# --- public entry points ---


def pump(*, queue_dir: Optional[Path] = None) -> dict:
    """Process every pending spec file. Returns a summary dict (also for tests).

    Pending = a ``*.spec.json`` file whose matching ``*.result.json``
    doesn't exist yet. Specs are processed in ``created_at`` order;
    a failed task does NOT block the next.

    Each task's pipeline:
      1. Parse spec
      2. Run ``mcp_batch`` ops sequentially via the @mcp_tool registry
      3. Call ``level_save`` if requested (skipped on batch failure)
      4. Run self_verify (entity_names_present)
      5. Atomic-write result JSON
    """
    _ensure_tools_registered()

    qdir = queue_dir or _default_queue_dir()
    if not qdir.exists():
        print(f"[pump] no queue dir at {qdir}, nothing to do")
        return _summary(qdir, 0, 0, 0)

    pending = _find_pending(qdir)
    if not pending:
        print(f"[pump] no pending tasks in {qdir}")
        # Even with nothing to process, refresh the scene snapshot —
        # the user may have hit pump just to do that, and writing it
        # only on non-empty queues would force them to queue a fake
        # task to get a refresh.
        _safe_write_snapshot()
        return _summary(qdir, 0, 0, 0)

    print(f"[pump] found {len(pending)} pending task(s):")
    for p in pending:
        print(f"  {p.name}")

    succeeded = 0
    failed = 0
    for spec_path in pending:
        try:
            ok = _process_one(spec_path)
        except BaseException as exc:    # noqa: BLE001 — never let one task crash the whole pump
            print(f"  [{spec_path.name}] PUMP CRASHED: {type(exc).__name__}: {exc}")
            _try_write_crash_result(spec_path, exc)
            ok = False
        if ok:
            succeeded += 1
        else:
            failed += 1

    print(f"[pump] done. {succeeded} succeeded, {failed} failed.")

    # Write a fresh scene snapshot regardless of per-task success — MAF
    # uses this on the next LLM call to give the level_designer
    # context about current scene state. We're already on the main
    # thread + already paid the Editor-bus latency, so the extra
    # cost is negligible. _safe_write_snapshot guarantees a snapshot
    # exception cannot bubble out of pump and lose all result info.
    _safe_write_snapshot()

    return _summary(qdir, len(pending), succeeded, failed)


def list_pending(*, queue_dir: Optional[Path] = None) -> list[dict]:
    """Read-only inventory of pending tasks. Doesn't process anything.

    Returns ``[{"task_id": ..., "attempt": ..., "summary": ...,
    "spec_file": ...}]`` so the user can see what's queued before
    triggering ``pump()``.
    """
    qdir = queue_dir or _default_queue_dir()
    if not qdir.exists():
        return []
    out: list[dict] = []
    for sp in _find_pending(qdir):
        data: dict = {}
        try:
            data = json.loads(sp.read_text(encoding="utf-8"))
        except Exception:    # noqa: BLE001
            pass
        out.append({
            "task_id": data.get("task_id", ""),
            "attempt": data.get("attempt", 1),
            "summary": data.get("summary", ""),
            "spec_file": sp.name,
        })
    return out


# --- core processing ---


def _find_pending(qdir: Path) -> list[Path]:
    """Spec files without matching result files, sorted by created_at."""
    pending: list[Path] = []
    for sp in qdir.glob("*.spec.json"):
        if sp.name.endswith(".tmp"):
            continue
        rp = qdir / sp.name.replace(".spec.json", ".result.json")
        if rp.exists():
            continue
        pending.append(sp)

    def sort_key(p: Path) -> tuple[str, str]:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return (str(data.get("created_at") or ""), p.name)
        except Exception:    # noqa: BLE001
            return ("", p.name)

    pending.sort(key=sort_key)
    return pending


def _process_one(spec_path: Path) -> bool:
    """Process a single spec file end-to-end. Returns overall ok."""
    started_at = _now_iso()

    # 1. Parse spec defensively
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as exc:    # noqa: BLE001
        return _write_failure_result(
            spec_path, started_at,
            error=f"spec file unparseable: {type(exc).__name__}: {exc}",
        )
    if not isinstance(spec, dict):
        return _write_failure_result(
            spec_path, started_at,
            error=f"spec must be JSON object, got {type(spec).__name__}",
        )
    if spec.get("version") != SCHEMA_VERSION:
        return _write_failure_result(
            spec_path, started_at,
            error=f"spec.version {spec.get('version')!r} != {SCHEMA_VERSION} (rebuild MAF / Editor)",
        )

    task_id = str(spec.get("task_id") or "")
    attempt = int(spec.get("attempt") or 1)
    summary = str(spec.get("summary") or "")
    print(f"[pump] processing {spec_path.name}: {task_id} attempt={attempt}")
    if summary:
        print(f"  → {summary}")

    mcp_batch = spec.get("mcp_batch") or []
    if not isinstance(mcp_batch, list):
        return _write_failure_result(
            spec_path, started_at,
            error="spec.mcp_batch must be a list",
        )
    post_apply = spec.get("post_apply") or {}
    if not isinstance(post_apply, dict):
        return _write_failure_result(
            spec_path, started_at,
            error="spec.post_apply must be an object",
        )
    level_save_requested = bool(post_apply.get("level_save"))
    sv = post_apply.get("self_verify") or {}
    if not isinstance(sv, dict):
        return _write_failure_result(
            spec_path, started_at,
            error="spec.post_apply.self_verify must be an object",
        )
    sv_kind = str(sv.get("kind") or "entity_names_present")
    expected_names = sv.get("expected_entity_names") or []
    if not isinstance(expected_names, list):
        return _write_failure_result(
            spec_path, started_at,
            error="spec.post_apply.self_verify.expected_entity_names must be a list",
        )

    # 2. Run mcp_batch
    batch_count, failed_at, batch_results = _run_batch(mcp_batch)
    batch_ok = failed_at is None
    if batch_ok:
        print(f"  batch: {batch_count}/{batch_count} ops OK")
    else:
        print(f"  batch: FAIL at op[{failed_at}]")

    # 3. level_save (only when requested AND batch succeeded)
    ls_attempted = level_save_requested and batch_ok
    ls_ok = False
    ls_error: Optional[str] = None
    ls_name: Optional[str] = None
    if ls_attempted:
        ls_ok, ls_name, ls_error = _do_level_save()
        print(f"  level_save: {'OK' if ls_ok else f'FAIL ({ls_error})'}")
    elif level_save_requested and not batch_ok:
        ls_error = "skipped due to batch failure"

    # 4. self_verify (always run if expected_names present, even if batch failed —
    #    so the result tells the truth about scene state, useful for debugging)
    sv_ok, sv_expected_count, sv_found_count, sv_missing, snapshot = _self_verify(
        sv_kind, expected_names,
    )
    if expected_names:
        if sv_ok:
            print(f"  self_verify: {sv_found_count}/{sv_expected_count} entities present")
        else:
            print(f"  self_verify: {sv_found_count}/{sv_expected_count} present "
                  f"({len(sv_missing)} missing: {', '.join(sv_missing[:5])})")

    # 5. Compose top-level result + write
    overall_ok = batch_ok and (not ls_attempted or ls_ok) and sv_ok
    error_msg = _compose_top_level_error(
        batch_ok, batch_results, failed_at,
        ls_attempted, ls_ok, ls_error,
        sv_ok, sv_missing, sv_expected_count,
    )

    result = {
        "version": SCHEMA_VERSION,
        "task_id": task_id,
        "attempt": attempt,
        "spec_file": spec_path.name,
        "started_at": started_at,
        "completed_at": _now_iso(),
        "ok": overall_ok,
        "error": error_msg,
        "batch": {
            "count": batch_count,
            "failed_at": failed_at,
            "results": batch_results,
        },
        "level_save": {
            "attempted": ls_attempted,
            "ok": ls_ok,
            "level_name": ls_name,
            "error": ls_error,
        },
        "self_verify": {
            "kind": sv_kind,
            "ok": sv_ok,
            "expected_count": sv_expected_count,
            "found_count": sv_found_count,
            "missing": sv_missing,
            "scene_snapshot": snapshot,
        },
        "editor_pid": os.getpid(),
        "xxproject_mcp_version": __version__,
    }
    result_path = spec_path.with_name(spec_path.name.replace(".spec.json", ".result.json"))
    _atomic_write_json(result_path, result)
    print(f"  → wrote {result_path.name} (ok={overall_ok})")
    return overall_ok


# V9.4 forward-ref syntax: ``{{op[N].field}}`` substitutes with the
# value of ``results_so_far[N]["result"][field]`` (or raises if N is
# out of range / field missing / op[N] failed). Full-string match
# preserves the value's native type (str / int / dict / ...);
# embedded match stringifies and concats. ``\s*`` lets the LLM emit
# spaces for readability.
import re as _re
_REF_PATTERN = _re.compile(
    r"\{\{\s*op\[(\d+)\]\.([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}"
)


class RefResolutionError(ValueError):
    """Forward-ref couldn't be resolved (out-of-range / missing field /
    referenced op failed). The caller (``_run_batch``) catches this and
    treats it as a per-op failure with stop_on_error semantics."""


def _resolve_one_ref(match_obj, results_by_index: dict, current_op_index: int):
    """Resolve a single ``{{op[N].field}}`` match. Returns the value
    pulled from results, or raises RefResolutionError. Self-ref
    (op_index == current) raises — never makes sense."""
    op_idx = int(match_obj.group(1))
    field = match_obj.group(2)
    if op_idx == current_op_index:
        raise RefResolutionError(
            f"op[{current_op_index}] references itself via {match_obj.group(0)!r}"
        )
    if op_idx < 0 or op_idx >= current_op_index:
        raise RefResolutionError(
            f"{match_obj.group(0)!r} references op[{op_idx}] which has not run yet "
            f"(current is op[{current_op_index}], only op[0..{current_op_index - 1}] available)"
        )
    record = results_by_index.get(op_idx)
    if record is None or not record.get("ok"):
        raise RefResolutionError(
            f"{match_obj.group(0)!r} references op[{op_idx}] which did not return a successful result"
        )
    result_value = record.get("result")
    if not isinstance(result_value, dict):
        raise RefResolutionError(
            f"{match_obj.group(0)!r} references op[{op_idx}].{field} but op[{op_idx}].result "
            f"is not a dict (got {type(result_value).__name__})"
        )
    if field not in result_value:
        keys = sorted(result_value.keys())
        raise RefResolutionError(
            f"{match_obj.group(0)!r} references op[{op_idx}].{field} but that field is not "
            f"in the result. Available: {keys}"
        )
    return result_value[field]


def _resolve_refs(value, results_by_index: dict, current_op_index: int):
    """Recursively walk ``value`` substituting ``{{op[N].field}}`` refs.

    - dict → recurse into each value
    - list → recurse into each element
    - str whose ENTIRE content is one ref → return the raw substituted
      value (preserves type — useful for ``parent_id="{{op[0].entity_id}}"``
      when entity_id is a string but for, say, a future numeric ref it
      would preserve int)
    - str with embedded refs → substitute each ref as ``str(value)`` and
      concatenate (same shape as Python f-string)
    - other (int / float / bool / None) → unchanged
    """
    if isinstance(value, dict):
        return {k: _resolve_refs(v, results_by_index, current_op_index) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_refs(v, results_by_index, current_op_index) for v in value]
    if not isinstance(value, str):
        return value

    # Full-string match? Preserve native type.
    full = _REF_PATTERN.fullmatch(value)
    if full is not None:
        return _resolve_one_ref(full, results_by_index, current_op_index)

    # Embedded — substitute each occurrence, concat as string.
    def _sub(m):
        return str(_resolve_one_ref(m, results_by_index, current_op_index))
    return _REF_PATTERN.sub(_sub, value)


def _run_batch(ops: list) -> tuple[int, Optional[int], list[dict]]:
    """Run each op via the @mcp_tool registry. Stop at first failure
    (we don't expose stop_on_error=False — partial scene state is worse
    than 'apply rejected, retry').

    V9.4: each op's ``args`` is run through ``_resolve_refs`` before
    dispatch so ``{{op[N].field}}`` substitutions are applied. The
    resolved args (if any substitution happened) are recorded in the
    result entry as ``resolved_args`` for audit.

    Returns ``(count, failed_at_or_None, results_list)``. Each results
    entry: ``{"op_index": i, "ok": bool, "result"|"error": ...,
    "resolved_args"?: dict}``.
    """
    results: list[dict] = []
    results_by_index: dict[int, dict] = {}
    failed_at: Optional[int] = None

    for i, op in enumerate(ops):
        if not isinstance(op, dict):
            results.append({"op_index": i, "ok": False, "error": "op not an object"})
            failed_at = i
            break
        tool_name = op.get("tool")
        raw_args = op.get("args") or {}
        if not isinstance(tool_name, str) or not tool_name:
            results.append({"op_index": i, "ok": False, "error": "missing 'tool' string"})
            failed_at = i
            break
        if not isinstance(raw_args, dict):
            results.append({"op_index": i, "ok": False, "error": "args not an object"})
            failed_at = i
            break
        record = get_tool(tool_name)
        if record is None:
            results.append({"op_index": i, "ok": False, "error": f"no such tool: {tool_name}"})
            failed_at = i
            break

        # V9.4: resolve forward-refs against prior op results.
        try:
            args = _resolve_refs(raw_args, results_by_index, i)
        except RefResolutionError as exc:
            results.append({
                "op_index": i, "ok": False,
                "error": f"forward-ref resolution failed: {exc}",
            })
            failed_at = i
            break

        try:
            value = record.fn(args)
            entry: dict = {"op_index": i, "ok": True, "result": value}
            if args != raw_args:
                entry["resolved_args"] = args
            results.append(entry)
            results_by_index[i] = entry
        except BaseException as exc:    # noqa: BLE001
            entry = {
                "op_index": i, "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
            }
            if args != raw_args:
                entry["resolved_args"] = args
            results.append(entry)
            failed_at = i
            break

    return len(results), failed_at, results


def _do_level_save() -> tuple[bool, Optional[str], Optional[str]]:
    """Call level_save + capture current level name. Returns (ok, name, error)."""
    save_tool = get_tool("level_save")
    if save_tool is None:
        return False, None, "level_save tool not registered"
    try:
        save_tool.fn({})
    except BaseException as exc:    # noqa: BLE001
        return False, None, f"{type(exc).__name__}: {exc}"

    # Best-effort: capture the level name for audit. Failure here doesn't
    # invalidate the save itself.
    name: Optional[str] = None
    info_tool = get_tool("level_info")
    if info_tool is not None:
        try:
            info = info_tool.fn({})
            if isinstance(info, dict):
                raw = info.get("name")
                name = raw if isinstance(raw, str) and raw else None
        except BaseException:    # noqa: BLE001
            pass
    return True, name, None


def _self_verify(
    kind: str, expected: list,
) -> tuple[bool, int, int, list[str], list[dict]]:
    """v0 only supports kind=entity_names_present.

    Returns ``(ok, expected_count, found_count, missing_list, snapshot)``.
    ``missing`` repeats names by deficit (3 expected, 1 found → ["X","X"]).
    """
    if kind != "entity_names_present":
        return True, 0, 0, [], []

    expected_clean = [e for e in expected if isinstance(e, str) and e]
    expected_count = len(expected_clean)
    if expected_count == 0:
        return True, 0, 0, [], []

    list_tool = get_tool("entity_list")
    if list_tool is None:
        return False, expected_count, 0, list(expected_clean), []
    try:
        out = list_tool.fn({})
    except BaseException as exc:    # noqa: BLE001
        # Editor could be in a weird state; treat as fail with empty snapshot.
        print(f"  self_verify: entity_list raised {type(exc).__name__}: {exc}")
        return False, expected_count, 0, list(expected_clean), []
    snapshot = out.get("entities", []) if isinstance(out, dict) else []
    if not isinstance(snapshot, list):
        snapshot = []

    scene_counts: Counter = Counter(
        e.get("name", "") for e in snapshot if isinstance(e, dict)
    )
    expected_counts: Counter = Counter(expected_clean)

    missing: list[str] = []
    found_count = 0
    for name, want in expected_counts.items():
        have = scene_counts.get(name, 0)
        if have < want:
            for _ in range(want - have):
                missing.append(name)
            found_count += have
        else:
            found_count += want

    return len(missing) == 0, expected_count, found_count, missing, snapshot


def _compose_top_level_error(
    batch_ok: bool, batch_results: list[dict], failed_at: Optional[int],
    ls_attempted: bool, ls_ok: bool, ls_error: Optional[str],
    sv_ok: bool, sv_missing: list[str], sv_expected: int,
) -> Optional[str]:
    """One human-readable sentence pointing at the EARLIEST failure."""
    if not batch_ok:
        idx = failed_at if failed_at is not None else -1
        op_err = "(unknown)"
        if 0 <= idx < len(batch_results):
            entry = batch_results[idx]
            if isinstance(entry, dict):
                op_err = str(entry.get("error", op_err))
        return f"batch op[{idx}] failed: {op_err}"
    if ls_attempted and not ls_ok:
        return f"level_save failed: {ls_error}"
    if not sv_ok:
        head = ", ".join(sv_missing[:5])
        if len(sv_missing) > 5:
            head += f", ... ({len(sv_missing)} total)"
        return f"self_verify: {len(sv_missing)} of {sv_expected} expected entities missing: {head}"
    return None


# --- failure shortcut + crash guard ---


def _write_failure_result(spec_path: Path, started_at: str, *, error: str) -> bool:
    """Minimal-shape failure result for specs that couldn't even be parsed."""
    task_id, attempt = _decode_filename(spec_path.name)
    print(f"  → {error}")
    result = {
        "version": SCHEMA_VERSION,
        "task_id": task_id,
        "attempt": attempt,
        "spec_file": spec_path.name,
        "started_at": started_at,
        "completed_at": _now_iso(),
        "ok": False,
        "error": error,
        "batch": {"count": 0, "failed_at": None, "results": []},
        "level_save": {"attempted": False, "ok": False, "level_name": None, "error": None},
        "self_verify": {
            "kind": "entity_names_present",
            "ok": False,
            "expected_count": 0,
            "found_count": 0,
            "missing": [],
            "scene_snapshot": [],
        },
        "editor_pid": os.getpid(),
        "xxproject_mcp_version": __version__,
    }
    result_path = spec_path.with_name(spec_path.name.replace(".spec.json", ".result.json"))
    _atomic_write_json(result_path, result)
    print(f"  → wrote {result_path.name} (ok=False)")
    return False


def _try_write_crash_result(spec_path: Path, exc: BaseException) -> None:
    """Last-ditch when ``_process_one`` itself raised. We swallow any
    secondary error so the pump loop continues to the next task."""
    try:
        _write_failure_result(
            spec_path, _now_iso(),
            error=f"pump crashed: {type(exc).__name__}: {exc}",
        )
    except Exception:    # noqa: BLE001
        pass


def _decode_filename(spec_name: str) -> tuple[str, int]:
    """``"TaO0YBn.attempt2.spec.json"`` → ``("TaO0YBn", 2)``. Forgiving fallback."""
    parts = spec_name.split(".")
    task_id = parts[0] if parts and parts[0] else ""
    attempt = 1
    if len(parts) >= 2 and parts[1].startswith("attempt"):
        try:
            attempt = int(parts[1][len("attempt"):])
        except ValueError:
            pass
    return task_id, attempt


# --- I/O helpers ---


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _now_iso() -> str:
    """ISO 8601 UTC with trailing Z (matches MAF-side scene_spec)."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _summary(qdir: Path, found: int, succeeded: int, failed: int) -> dict:
    return {
        "queue_dir": str(qdir),
        "found": found,
        "processed": succeeded + failed,
        "succeeded": succeeded,
        "failed": failed,
    }
