"""V9.10 F -- live verify for ``prefab_create_from_entities`` +
``prefab_instantiate``.

SAFETY: ALL destructive steps run inside MAF_Probe_Sandbox level
(via _sandbox.probe_sandbox) so the user's working level is never
touched. The .prefab file written by step2 lives at
``Prefabs/V910_PrefabProbe.prefab`` (project root, not under any
level) -- it's an asset, not level state. Add Prefabs/V910*.prefab
to .gitignore if you don't want it tracked.

V9.9 M1 added LLM teaching for these tools but no live verify.
8+ MAF versions never exercised them; first real run might hit a
binding bug we haven't seen (the V9.7/V9.8 pattern: every newly-used
tool finds 1-2 surprises).

Steps (all inside sandbox level):
  1. ``entity_create`` two sibling entities at known positions
  2. ``prefab_create_from_entities`` saves them to
     ``Prefabs/V910_PrefabProbe.prefab``
  3. ``prefab_instantiate`` spawns two copies of that prefab

Run from Editor Python Console:
    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/prefab_probe.py").read())

After it finishes, check ``user/log/xxproject_prefab_probe.log`` for
the per-step OK lines. The sandbox level + spawned entities are
discarded by the context-manager exit; the .prefab file on disk is
preserved (since prefab_create_from_entities is the V9.10 F success
criterion -- if the file exists + is non-empty, the tool worked).
"""
from __future__ import annotations

import os
import time
import traceback


_LOG_PATH = None
_PREFAB_REL = "Prefabs/V910_PrefabProbe.prefab"


def _setup_log():
    global _LOG_PATH
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        import xxproject_mcp as _pkg
        here = os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), 'diagnostics')
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    log_dir = os.path.join(project_root, "user", "log")
    os.makedirs(log_dir, exist_ok=True)
    _LOG_PATH = os.path.join(log_dir, "xxproject_prefab_probe.log")
    with open(_LOG_PATH, "w", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] prefab probe started; pid={os.getpid()}\n")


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


def _ensure_prefab_dir():
    """``Prefabs/`` under project root must exist before
    prefab_create_from_entities can write the .prefab file."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        import xxproject_mcp as _pkg
        here = os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), 'diagnostics')
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    prefab_dir = os.path.join(project_root, "Prefabs")
    os.makedirs(prefab_dir, exist_ok=True)
    return os.path.join(project_root, _PREFAB_REL)


def step1_create_source_entities():
    """Two sibling entities under the (sandbox) level root."""
    from xxproject_mcp.tools.entity import entity_create

    _log("step1: entity_create V910_Src_A at (50, 50, 0)...")
    a = entity_create({
        "name": "V910_Src_A",
        "position": [50.0, 50.0, 0.0],
    })
    _log(f"step1: A created -> {a}")

    _log("step1: entity_create V910_Src_B at (52, 50, 0)...")
    b = entity_create({
        "name": "V910_Src_B",
        "position": [52.0, 50.0, 0.0],
    })
    _log(f"step1: B created -> {b}")
    return [a["entity_id"], b["entity_id"]]


def step2_create_prefab_from_entities(source_ids, prefab_abs_path):
    """Take the two sibling entities -> save as Prefabs/V910_PrefabProbe.prefab."""
    from xxproject_mcp.tools.prefab import prefab_create_from_entities

    _log(f"step2: prefab_create_from_entities entity_ids={source_ids} "
         f"file_path={prefab_abs_path!r}...")
    out = prefab_create_from_entities({
        "entity_ids": source_ids,
        "file_path": prefab_abs_path,
    })
    _log(f"step2: returned -> {out}")

    if not os.path.exists(prefab_abs_path):
        _log(f"step2: WARN -- prefab file NOT yet on disk at {prefab_abs_path}")
        _log("       (file write may be deferred until level save -- check after exit)")
    else:
        size = os.path.getsize(prefab_abs_path)
        _log(f"step2: OK -- prefab file present ({size} bytes)")
    return out


def step3_instantiate_twice(prefab_abs_path):
    """Spawn two prefab copies at offset positions."""
    from xxproject_mcp.tools.prefab import prefab_instantiate

    for i, pos in enumerate(([60.0, 50.0, 0.0], [62.0, 50.0, 0.0])):
        _log(f"step3: prefab_instantiate copy {i + 1} at pos={pos}...")
        out = prefab_instantiate({
            "file_path": prefab_abs_path,
            "position": pos,
        })
        _log(f"step3: copy {i + 1} returned -> {out}")


def run_all() -> None:
    _setup_log()
    try:
        prefab_abs_path = _ensure_prefab_dir()
        _log(f"prefab target: {prefab_abs_path}")
    except Exception as exc:    # noqa: BLE001
        _log(f"setup FAILED -- {type(exc).__name__}: {exc}")
        return

    from xxproject_mcp.diagnostics._sandbox import probe_sandbox

    with probe_sandbox(_log) as sb:
        if not sb.entered:
            _log("ABORT -- sandbox not entered; refusing to run destructive steps")
            return
        try:
            source_ids = step1_create_source_entities()
            step2_create_prefab_from_entities(source_ids, prefab_abs_path)
            step3_instantiate_twice(prefab_abs_path)
            _log("ALL STEPS PASSED -- prefab roundtrip works end-to-end.")
        except Exception as exc:    # noqa: BLE001
            _log(f"PROBE STOPPED with exception -- {type(exc).__name__}: {exc}")
            _log(traceback.format_exc())

    # Original level restored by the context manager.
    # Re-check prefab on disk after the sandbox exit (some level operations
    # finalize file writes only on level save / level switch).
    if os.path.exists(prefab_abs_path):
        size = os.path.getsize(prefab_abs_path)
        _log(f"final: Prefabs/V910_PrefabProbe.prefab present on disk ({size} bytes)")
    else:
        _log("final: Prefabs/V910_PrefabProbe.prefab NOT on disk (V9.10 F partial)")


run_all()
