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

# V9.9: cache of "the snapshot we last fed the LLM" — used as the
# baseline for diff-render. Lives under maf/ (not user/log/) because
# it's MAF state, not engine state. Gitignored via maf/.gitignore.
SNAPSHOT_CACHE_RELATIVE_PATH: tuple[str, ...] = (
    "maf", ".cache", "scene_snapshot_prev.json"
)


def default_snapshot_path() -> Path:
    """``<project>/user/log/xxproject_scene_snapshot.json``."""
    return _paths.PROJECT_ROOT.joinpath(*SCENE_SNAPSHOT_RELATIVE_PATH)


def default_snapshot_cache_path() -> Path:
    """``<project>/maf/.cache/scene_snapshot_prev.json`` — V9.9 diff baseline."""
    return _paths.PROJECT_ROOT.joinpath(*SNAPSHOT_CACHE_RELATIVE_PATH)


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


# V9.10 B: cap per-component property render lines. Live snapshot of
# Ground had 48 properties, blowing one entity's prompt block past 50
# lines. Truncation keeps the first N (Mesh Asset, Material — the ones
# the LLM cross-references) and emits a single "... (M more truncated)"
# line. Cap chosen from the V9.5 live observation: most entities have
# < 12 properties; only Mesh / PhysX-rich entities exceed.
MAX_PROPS_PER_COMPONENT_DEFAULT = 12


def summarize_for_prompt(
    snapshot: dict,
    *,
    max_entities: int = 50,
    include_transform: bool = True,
    include_components: bool = True,
    indent_per_depth: str = "  ",
    max_props_per_component: int = MAX_PROPS_PER_COMPONENT_DEFAULT,
) -> str:
    """Render snapshot into compact text for LLM consumption — V9.2:
    indented tree (children indented under parents) so the LLM can see
    hierarchy at a glance.

    Output format (one node per line, ``indent_per_depth`` per nesting):

        EntityName (id=42): pos=(0, 0, 0) rot=(0, 0, 0) scale=1
          ChildName (id=43): pos=(0, 1, 0) rot=(0, 0, 0) scale=1 [Mesh]

    Order: depth-first walk from each top-level entity (parent_id="").
    Within siblings: insertion order from the snapshot. Nodes whose
    parent is missing from the snapshot (truncation case) are
    rendered as additional top-levels at the end with a marker.

    Caps at ``max_entities`` (counted across all depths) — bigger
    snapshots get a "+ N more" tail. Returns "" when ``snapshot``
    has no usable scene block.

    The pre-V9.2 flat-list format was equally valid for LLM reasoning
    on positions but lost hierarchy. Indented form costs ~5-10% more
    tokens (the indentation prefix per line) and lets the LLM say
    "this child is under that parent" without joining ids.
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

    rendered_count, body_lines = _render_tree(
        entities,
        max_entities=max_entities,
        include_transform=include_transform,
        include_components=include_components,
        indent_per_depth=indent_per_depth,
        max_props_per_component=max_props_per_component,
    )
    lines.extend(body_lines)
    if rendered_count < len(entities):
        lines.append(
            f"... + {len(entities) - rendered_count} more entities not shown"
        )

    return "\n".join(lines)


def _render_tree(
    entities: list,
    *,
    max_entities: int,
    include_transform: bool,
    include_components: bool,
    indent_per_depth: str,
    max_props_per_component: int = MAX_PROPS_PER_COMPONENT_DEFAULT,
) -> tuple[int, list[str]]:
    """Build the indented body. Returns ``(count_emitted, lines)``.

    Walk roots (parent_id == "" / missing parent) → DFS each subtree,
    indent by depth. Entity ids are unique; we visit each at most
    once. ``parent_id`` pointing at an id NOT in the snapshot (e.g.
    truncation cut the parent off) re-roots the orphan as if it were
    top-level, with a ``[orphan]`` marker so the LLM knows the
    relationship is incomplete."""
    by_id = {e.get("entity_id"): e for e in entities if e.get("entity_id")}
    children_of: dict[str, list[dict]] = {}
    roots: list[dict] = []
    orphans: list[dict] = []
    seen_as_root_or_child: set[str] = set()

    for ent in entities:
        pid = ent.get("parent_id") or ""
        if pid == "":
            roots.append(ent)
            seen_as_root_or_child.add(ent.get("entity_id", ""))
        elif pid in by_id:
            children_of.setdefault(pid, []).append(ent)
            seen_as_root_or_child.add(ent.get("entity_id", ""))
        else:
            # Parent referenced but not in snapshot — orphan.
            orphans.append(ent)
            seen_as_root_or_child.add(ent.get("entity_id", ""))

    out: list[str] = []
    count = 0

    def _walk(node: dict, depth: int) -> None:
        nonlocal count
        if count >= max_entities:
            return
        prefix = indent_per_depth * depth
        lines = _render_entity(
            node, include_transform, include_components,
            max_props_per_component=max_props_per_component,
        )
        for ln in lines:
            out.append(prefix + ln)
        count += 1
        for child in children_of.get(node.get("entity_id", ""), []):
            _walk(child, depth + 1)

    for root in roots:
        if count >= max_entities:
            break
        _walk(root, 0)
    for orphan in orphans:
        if count >= max_entities:
            break
        lines = _render_entity(
            orphan, include_transform, include_components,
            max_props_per_component=max_props_per_component,
        )
        # First line gets the [orphan] tag; continuation lines (property
        # detail) just get their normal prefix.
        out.append(lines[0] + "  [orphan]")
        for ln in lines[1:]:
            out.append(ln)
        count += 1

    return count, out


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
    *,
    max_props_per_component: int = MAX_PROPS_PER_COMPONENT_DEFAULT,
) -> list[str]:
    """Render an entity to a list of text lines.

    First line is the headline (``Name (id=...): pos=... [Mesh, Light]``).
    Subsequent lines (V9.5) are component property detail, indented
    relative to the headline so the depth-walker can re-indent for
    hierarchy without losing the property nesting:

        Ground (id=18...): pos=(0, 0, 0) rot=(0, 0, 0) scale=1 [Mesh, Material]
          Mesh.Mesh Asset = "Assets/.../groundplane.azmodel"
          Mesh.Material = "..."
          Material.Default Material = "..."

    Returns ``[headline]`` only when no properties present (V9.4 and
    older snapshots have no ``component_properties`` field, so render
    is unchanged for them — backwards compatible)."""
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

    headline = "".join(parts)
    lines = [headline]

    # V9.5 property continuation lines.
    # V9.10 B: cap per-component property lines at max_props_per_component.
    # Entities with 30+ properties (Mesh / PhysX-rich) drown the prompt
    # otherwise; most LLM tasks only need the first few asset paths.
    if include_components:
        comp_props = ent.get("component_properties")
        if isinstance(comp_props, dict):
            for comp_name in (ent.get("components") or []):
                props = comp_props.get(comp_name)
                if not isinstance(props, dict):
                    continue
                non_empty = [(p, v) for p, v in props.items() if v not in ("", None)]
                total = len(non_empty)
                if total > max_props_per_component:
                    keep = max_props_per_component - 1    # save 1 slot for ellipsis
                    visible = non_empty[:keep]
                    hidden = total - keep
                else:
                    visible = non_empty
                    hidden = 0
                for path, value in visible:
                    lines.append(f"  {comp_name}.{path} = {_fmt_prop_value(value)}")
                if hidden:
                    lines.append(
                        f"  {comp_name}.... ({hidden} more properties truncated; "
                        f"total {total})"
                    )

    return lines


def _fmt_prop_value(v: Any) -> str:
    """Quote strings (so they read like JSON values), pass-through ints /
    floats / bools. The Editor side already capped at 200 chars and
    stringified everything, so ``v`` is always a string here in
    practice — but we cope with the other types defensively."""
    if isinstance(v, bool):    # bool BEFORE int (bool is an int subtype)
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return f'"{v}"'
    return repr(v)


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


# ============================================================
# V9.9: snapshot diff render + cache
# ============================================================
#
# Motivation: V9.5 component_properties bloated per-entity prompt to ~50
# lines for richly-configured entities (Ground in First level had 48
# property paths after noise filter). Multi-task features re-send the
# same scene description on every LLM call. Diff-render replaces the
# repeat with a delta.


def read_cached_snapshot(path: Optional[Path] = None) -> Optional[dict]:
    """Load the snapshot we fed to the LLM on the previous call. Returns
    None on missing / corrupt / version-mismatch (same semantics as
    ``read_snapshot``). Caller decides whether to fall back to full
    render."""
    target = path if path is not None else default_snapshot_cache_path()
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
    return data


def write_cached_snapshot(snapshot: dict, path: Optional[Path] = None) -> None:
    """Persist ``snapshot`` so the NEXT LLM call can diff against it.
    Atomic via .tmp + rename. Errors swallowed (cache is nice-to-have;
    breaking the LLM call to log a cache failure would be the wrong
    trade-off)."""
    target = path if path is not None else default_snapshot_cache_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
        import os as _os
        _os.replace(tmp, target)
    except Exception:    # noqa: BLE001
        return


def _index_entities(snapshot: dict) -> dict[str, dict]:
    """``{entity_id: entity_dict}`` lookup over a snapshot's entities list."""
    out: dict[str, dict] = {}
    scene = snapshot.get("scene") if isinstance(snapshot, dict) else None
    if not isinstance(scene, dict):
        return out
    for ent in scene.get("entities") or []:
        eid = ent.get("entity_id")
        if isinstance(eid, str) and eid:
            out[eid] = ent
    return out


def _entity_changes(prev: dict, curr: dict) -> list[str]:
    """Compare two entity records (both with the same id) and return a
    list of human-readable change strings. Empty list = unchanged.

    Compares: name, parent_id, transform, components list, and
    component_properties dict. Property diffs report only the changed
    keys (not the full dict)."""
    changes: list[str] = []

    if prev.get("name") != curr.get("name"):
        changes.append(f"name {prev.get('name')!r} → {curr.get('name')!r}")

    p_par = prev.get("parent_id") or ""
    c_par = curr.get("parent_id") or ""
    if p_par != c_par:
        changes.append(f"parent {p_par!r} → {c_par!r}")

    p_tx = prev.get("transform") or {}
    c_tx = curr.get("transform") or {}
    if p_tx != c_tx:
        # Compact transform diff: only the dimension that changed.
        if (p_tx.get("position") or [0, 0, 0]) != (c_tx.get("position") or [0, 0, 0]):
            changes.append(
                f"pos {tuple(p_tx.get('position') or [0, 0, 0])} "
                f"→ {tuple(c_tx.get('position') or [0, 0, 0])}"
            )
        if (p_tx.get("rotation_euler") or [0, 0, 0]) != (c_tx.get("rotation_euler") or [0, 0, 0]):
            changes.append("rotation changed")
        if (p_tx.get("scale") or 1.0) != (c_tx.get("scale") or 1.0):
            changes.append(f"scale {p_tx.get('scale', 1)} → {c_tx.get('scale', 1)}")

    p_comps = set(prev.get("components") or [])
    c_comps = set(curr.get("components") or [])
    added_comps = sorted(c_comps - p_comps)
    removed_comps = sorted(p_comps - c_comps)
    if added_comps:
        changes.append(f"+ components: {added_comps}")
    if removed_comps:
        changes.append(f"- components: {removed_comps}")

    p_props = prev.get("component_properties") or {}
    c_props = curr.get("component_properties") or {}
    if isinstance(p_props, dict) and isinstance(c_props, dict):
        # Per-component diff: which property keys changed value
        for comp_name in (set(p_props.keys()) | set(c_props.keys())):
            p_pp = p_props.get(comp_name) or {}
            c_pp = c_props.get(comp_name) or {}
            if not isinstance(p_pp, dict) or not isinstance(c_pp, dict):
                continue
            changed_paths: list[str] = []
            for path in (set(p_pp.keys()) | set(c_pp.keys())):
                if p_pp.get(path) != c_pp.get(path):
                    changed_paths.append(path)
            if changed_paths:
                changes.append(
                    f"{comp_name}: {len(changed_paths)} property change(s)"
                )

    return changes


def summarize_for_prompt_diff(
    current: dict,
    previous: dict,
    *,
    max_full_render_threshold: float = 0.30,
) -> str:
    """Render only what's changed between ``previous`` and ``current``.

    Output format:

        # Scene snapshot DIFF (level=First, as of ..., 2 added / 1 removed / 3 changed)
        + V99_New (id=...): pos=(...) [Mesh]
            (full headline so the LLM can see the new entity properly)
        + V99_New2 (id=...): ...
        - OldFoo (id=42): removed
        ~ M6_Spawn (id=...): pos (0, 0, 0) → (5, 0, 0)
        ~ Ground (id=...): + components: ['Material']

    Falls back to the **full** ``summarize_for_prompt(current)`` render
    when the change ratio exceeds ``max_full_render_threshold`` (30% by
    default) — at that point the diff is bigger than the original and
    less readable. Returns "" when neither snapshot has a usable scene.
    """
    if not isinstance(current, dict):
        return ""
    curr_entities = _index_entities(current)
    prev_entities = _index_entities(previous) if isinstance(previous, dict) else {}

    if not curr_entities:
        return summarize_for_prompt(current)

    added_ids = set(curr_entities.keys()) - set(prev_entities.keys())
    removed_ids = set(prev_entities.keys()) - set(curr_entities.keys())
    common_ids = set(curr_entities.keys()) & set(prev_entities.keys())

    changed_records: list[tuple[str, list[str]]] = []
    for eid in common_ids:
        change_list = _entity_changes(prev_entities[eid], curr_entities[eid])
        if change_list:
            changed_records.append((eid, change_list))

    total_changes = len(added_ids) + len(removed_ids) + len(changed_records)
    total_curr = len(curr_entities)
    if total_curr > 0 and (total_changes / total_curr) > max_full_render_threshold:
        # Too much changed — full render is clearer.
        return summarize_for_prompt(current)

    if total_changes == 0:
        # Nothing changed since last render.
        scene = current.get("scene") or {}
        level_name = (scene.get("level") or {}).get("name") or "?"
        written_at = current.get("written_at", "?")
        return (
            f"# Scene snapshot DIFF (level={level_name}, as of {written_at}, "
            f"{total_curr} entities — NO CHANGE since previous render)"
        )

    scene = current.get("scene") or {}
    level_name = (scene.get("level") or {}).get("name") or "?"
    written_at = current.get("written_at", "?")
    lines: list[str] = []
    lines.append(
        f"# Scene snapshot DIFF (level={level_name}, as of {written_at}, "
        f"{len(added_ids)} added / {len(removed_ids)} removed / "
        f"{len(changed_records)} changed; {total_curr} entities total)"
    )

    # Added: full headline (LLM needs the new info)
    for eid in sorted(added_ids):
        ent = curr_entities[eid]
        for ln in _render_entity(ent, include_transform=True, include_components=True):
            lines.append("+ " + ln if ln == _render_entity(ent, True, True)[0] else "    " + ln)

    # Removed: just one line per
    for eid in sorted(removed_ids):
        ent = prev_entities[eid]
        lines.append(f"- {ent.get('name', '?') or '?'} (id={eid}): removed")

    # Changed: per-entity short bullet list
    for eid, change_list in sorted(changed_records, key=lambda x: x[0]):
        ent = curr_entities[eid]
        lines.append(f"~ {ent.get('name', '?') or '?'} (id={eid}):")
        for c in change_list:
            lines.append(f"    {c}")

    return "\n".join(lines)


def summarize_with_diff(
    snapshot: dict,
    *,
    cache_path: Optional[Path] = None,
    max_full_render_threshold: float = 0.30,
    update_cache: bool = True,
) -> str:
    """Convenience wrapper: load cached previous snapshot, render diff if
    cache exists, else full render. Update cache so the NEXT call diffs
    against this one.

    Set ``update_cache=False`` to render without persisting (useful for
    "preview what the LLM would see" diagnostics)."""
    previous = read_cached_snapshot(cache_path)
    if previous is None:
        text = summarize_for_prompt(snapshot)
    else:
        text = summarize_for_prompt_diff(
            snapshot, previous,
            max_full_render_threshold=max_full_render_threshold,
        )
    if update_cache:
        write_cached_snapshot(snapshot, cache_path)
    return text
