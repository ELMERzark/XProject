"""MAF-side reader for the scene snapshot file written by Editor's pump
(V9.1 LLM-context).

Produced by ``Editor/Scripts/xxproject_mcp/maf_pump.py::write_scene_snapshot``
at end of every pump call + at Editor startup via bootstrap.py. We
read it before invoking the LLM for level_designer-class tasks so the
prompt contains current scene state instead of asking the LLM to plan
"in the dark".

Path / schema sync: the relative path + version constants here MUST
match the Editor-side counterparts. Cross-process import isn't possible
(Editor's embedded Python and MAF's venv are separate interpreters).
A drift-detection test lives in ``tests/test_scene_snapshot.py``.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from .. import paths as _paths


SCENE_SNAPSHOT_VERSION = 1
SCENE_SNAPSHOT_FORMAT = "scene_snapshot/v1"
SCENE_SNAPSHOT_RELATIVE_PATH: tuple[str, ...] = (
    "user", "log", "xxproject_scene_snapshot.json"
)


def default_snapshot_path() -> Path:
    """``<project>/user/log/xxproject_scene_snapshot.json``."""
    return _paths.PROJECT_ROOT.joinpath(*SCENE_SNAPSHOT_RELATIVE_PATH)


def read_snapshot(path: Optional[Path] = None) -> Optional[dict]:
    """Load + validate the snapshot file. Returns ``None`` for any of:

      - file missing
      - JSON parse failure
      - root not a dict
      - schema version mismatch (we ONLY consume v1; future bumps must
        gate via a migration)
      - ``ok=false`` (snapshot was written but scene_query itself failed
        on Editor side — treat as no snapshot rather than partial data)

    None means "no scene context available; fall back to blind LLM
    call". Callers must NOT raise on this — it's the expected state
    before the user has pumped at least once.
    """
    target = path if path is not None else default_snapshot_path()
    if not target.exists():
        return None
    try:
        text = target.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    if data.get("version") != SCENE_SNAPSHOT_VERSION:
        return None
    if not data.get("ok"):
        return None
    return data


def summarize_for_prompt(
    snapshot: dict,
    *,
    max_entities: int = 50,
    include_transform: bool = True,
    include_components: bool = True,
) -> str:
    """Render snapshot into compact text for LLM consumption.

    Output format (one line per entity):

      ``EntityName (id=42): pos=(0.0, 0.0, 0.0) rot=(0,0,0)
      scale=1.0 [TransformComponent, MeshComponent]``

    Compact-but-parseable so the LLM can do "find M6c_Spawn, add 5 to
    y" reasoning without blowing out context. Caps at ``max_entities``
    (default 50) — bigger snapshots get a "+ N more" tail. Returns ""
    when ``snapshot`` has no usable scene block.
    """
    scene = snapshot.get("scene")
    if not isinstance(scene, dict):
        return ""

    entities = scene.get("entities") or []
    if not entities:
        return _header(snapshot, scene) + "(no entities)"

    truncated = bool(scene.get("truncated"))
    written_at = snapshot.get("written_at", "?")
    level = scene.get("level") or {}

    lines: list[str] = []
    lines.append(
        f"# Scene snapshot (level={level.get('name', '?') or '?'}, "
        f"as of {written_at}, {len(entities)} entities"
        + (" — TRUNCATED" if truncated else "") + ")"
    )

    head_count = min(len(entities), max_entities)
    for ent in entities[:head_count]:
        lines.append(_render_entity(ent, include_transform, include_components))
    if len(entities) > head_count:
        lines.append(f"... + {len(entities) - head_count} more entities not shown")

    return "\n".join(lines)


def _header(snapshot: dict, scene: dict) -> str:
    written_at = snapshot.get("written_at", "?")
    level = scene.get("level") or {}
    return (
        f"# Scene snapshot (level={level.get('name', '?') or '?'}, "
        f"as of {written_at}, 0 entities)\n"
    )


def _render_entity(
    ent: dict,
    include_transform: bool,
    include_components: bool,
) -> str:
    name = ent.get("name", "?") or "?"
    eid = ent.get("entity_id", "?")
    parts = [f"{name} (id={eid})"]

    if include_transform:
        tx = ent.get("transform")
        if isinstance(tx, dict):
            pos = tx.get("position") or [0.0, 0.0, 0.0]
            rot = tx.get("rotation_euler") or [0.0, 0.0, 0.0]
            scale = tx.get("scale", 1.0)
            parts.append(
                f": pos=({_fmt(pos[0])}, {_fmt(pos[1])}, {_fmt(pos[2])}) "
                f"rot=({_fmt(rot[0])}, {_fmt(rot[1])}, {_fmt(rot[2])}) "
                f"scale={_fmt(scale)}"
            )

    if include_components:
        comps = ent.get("components")
        if isinstance(comps, list) and comps:
            parts.append(f" [{', '.join(comps)}]")

    return "".join(parts)


def _fmt(v: Any) -> str:
    """Compact float format. ``0.0`` → ``"0"``; non-trivial → 3 decimals."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if f == 0.0:
        return "0"
    if abs(f - round(f)) < 1e-6:
        return f"{int(round(f))}"
    return f"{f:.3f}".rstrip("0").rstrip(".")


def is_snapshot_stale(snapshot: dict, *, max_age_sec: float = 3600.0) -> bool:
    """True if the snapshot is older than ``max_age_sec``. Caller decides
    whether to use it anyway (with a warning to the LLM) or skip
    injection. Used by LLMSpecialist to add a freshness note."""
    written_at = snapshot.get("written_at")
    if not isinstance(written_at, str):
        return True
    try:
        # Tolerate both "...Z" and "+00:00" forms; strip 'Z' then parse.
        ts = written_at.rstrip("Z")
        when = datetime.fromisoformat(ts).replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    age = (datetime.now(timezone.utc) - when).total_seconds()
    return age > max_age_sec
