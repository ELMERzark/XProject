"""Entity tools — verified against O3DE source (NOT guessed).

The Python-bound entity API in O3DE Editor is split across THREE buses:

  - ``azlmbr.editor.ToolsApplicationRequestBus``  — lifecycle (create / destroy)
      Reflected at ToolsApplication.cpp:356. Methods exposed to Python:
        CreateNewEntity(parent_id) -> EntityId   (NO name param!)
        CreateNewEntityAtPosition(pos, parent_id) -> EntityId
        DeleteEntityById(entity_id)
        EntityExists(entity_id) -> bool
        GetCurrentLevelEntityId() -> EntityId   (root for hierarchy walks)

  - ``azlmbr.editor.EditorEntityAPIBus``  — properties (name / parent / lock / vis)
      Reflected at EditorEntityModelComponent.cpp:47. Methods:
        SetName(entity_id, name)
        SetParent(entity_id, parent_id)
        SetLockState / SetVisibilityState / SetStartStatus

  - ``azlmbr.editor.EditorEntityInfoRequestBus``  — read-only queries
      Reflected at EditorEntityModelComponent.cpp:31. Methods:
        GetParent / GetChildren / GetChild / GetChildCount / GetChildIndex
        GetName / IsLocked / IsVisible / IsHidden / GetStartStatus
      ⚠ NO ``GetAllEntities`` — that method does NOT exist on this bus.
        Calling it from Python CRASHES the Editor (verified by user 2026-05-01).

Entity listing therefore walks the hierarchy from
``GetCurrentLevelEntityId`` via repeated ``GetChildren`` calls — there's
no flat enumeration API exposed to Python.

Wire format (unchanged from v0):
  - entity ids → opaque decimal strings
  - vector3   → ``[x, y, z]`` floats
"""
from __future__ import annotations

from typing import Any, Optional

from .. import _azlmbr_shim
from ..registry import mcp_tool


def _eid_from_str(s: str) -> Any:
    """``"42" → az.entity.EntityId(42)``. Empty → invalid EntityId.

    Tolerant of the ``"[42]"`` form too — that's what ``EntityId.ToString()``
    returns in this O3DE binding; we strip the brackets so a value emitted
    by ``entity_create`` round-trips cleanly back through other tools.

    **V9.2 fix**: live diagnostic showed this build's
    ``EntityId(uint64)`` constructor silently truncates to uint32 →
    high-bit ids (the real Editor entities like 11637164011240732996)
    round to the invalid sentinel 4294967295 (= 0xFFFFFFFF). The
    truncated EntityId fails ``IsValid()`` and any bus call (SetParent
    / DeleteEntityById / SetWorldTranslation / ...) silently no-ops or
    detaches the target.

    Workaround: after constructing, verify the round-trip
    (``IsValid() and _eid_to_str(eid) == s``). If it fails, fall back
    to a hierarchy walk that compares string ids — slow (~one bus
    call per entity in scene) but the only way to recover a valid
    EntityId object pointing at a real entity given just its string id.
    Constructor wins for fits-in-32-bit ids (cheap path).
    """
    az = _azlmbr_shim.get()
    if not s:
        return az.entity.EntityId()
    target = s.strip("[]")
    try:
        constructed = az.entity.EntityId(int(target))
    except (TypeError, ValueError, OverflowError):
        constructed = az.entity.EntityId()
    if _eid_is_valid(constructed):
        try:
            roundtrip = _eid_to_str(constructed)
        except Exception:    # noqa: BLE001
            roundtrip = ""
        if roundtrip == target:
            return constructed
    return _find_eid_by_id_string(az, target)


def _find_eid_by_id_string(az: Any, target: str) -> Any:
    """Walk the level hierarchy from the current level root and return
    the EntityId whose ``ToString()`` matches ``target``. Returns an
    invalid EntityId when no match — caller treats that the same as
    a bad-input id.

    Sub-second on typical scenes (~100 entities = ~100 GetChildren +
    name compares + ToString compares). Heavier than constructing
    from int, but the only working path on this build for high-bit
    entity ids."""
    try:
        root = az.editor.ToolsApplicationRequestBus(
            az.bus.Broadcast, "GetCurrentLevelEntityId",
        )
    except Exception:    # noqa: BLE001
        return az.entity.EntityId()
    for eid in _walk_hierarchy(az, root):
        try:
            if _eid_to_str(eid) == target:
                return eid
        except Exception:    # noqa: BLE001
            continue
    return az.entity.EntityId()


def _eid_to_str(entity_id: Any) -> str:
    """``EntityId → decimal string``. Engine has shipped multiple forms:

      - ``int(eid)`` works in classic AzCore python binding → bare decimal
      - ``eid.ToString()`` works in newer / this build → returns ``"[N]"``
        with brackets that we strip for a consistent bare-decimal wire format

    Stripping the brackets means downstream ``entity_destroy`` /
    ``entity_set_parent`` / etc. don't need special handling — they
    just call ``_eid_from_str`` and parse it back.
    """
    try:
        return str(int(entity_id))
    except (TypeError, ValueError):
        return str(entity_id.ToString()).strip("[]")


def _eid_is_valid(eid: Any) -> bool:
    """Cross-binding-version validity probe.

    O3DE's Python EntityId has shipped at least three IsValid surfaces:
      - ``IsValid()`` (PascalCase, classic AzCore Python binding)
      - ``is_valid()`` (snake_case, newer auto-generated bindings)
      - no method at all → fall back to int() comparison
    """
    if eid is None:
        return False
    for fn_name in ("IsValid", "is_valid"):
        fn = getattr(eid, fn_name, None)
        if callable(fn):
            try:
                return bool(fn())
            except Exception:    # noqa: BLE001
                pass
    try:
        return int(eid) != 0
    except (TypeError, ValueError):
        return True


def _vec3(values: Optional[list[float]]) -> Any:
    """``[x,y,z] → az.math.Vector3``. None → zero vector."""
    az = _azlmbr_shim.get()
    if not values:
        return az.math.Vector3()
    if len(values) != 3:
        raise ValueError(f"vector3 must have exactly 3 floats, got {len(values)}")
    return az.math.Vector3(float(values[0]), float(values[1]), float(values[2]))


@mcp_tool("entity_create", summary="Create a new entity (optionally under a parent + at a position); returns id+name.")
def entity_create(args: dict) -> dict:
    """args: ``{"name": str, "parent_id"?: str, "position"?: [x,y,z]}``.

    Returns ``{"entity_id": "<id>", "name": str, "parent_id": str}``.

    Pipeline:
      1. ``ToolsApplicationRequestBus.CreateNewEntity(parent_id)`` OR
         ``CreateNewEntityAtPosition(pos, parent_id)`` if position given
         — returns a valid EntityId (initialized + in Outliner).
      2. ``EditorEntityAPIBus.SetName(eid, name)`` — apply user-given name.
      3. **V9.2 fix**: if ``parent_id`` was non-empty, also call
         ``EditorEntityAPIBus.SetParent(eid, parent_id)`` explicitly.
         Live observation: the parent_id arg to ``CreateNewEntityAtPosition``
         is silently ignored on this build — the new entity ends up
         under the level Container regardless. SetParent does honor it.
         Belt-and-suspenders: pass to both.
    """
    az = _azlmbr_shim.get()
    name = str(args.get("name", "Entity"))
    parent_arg_str = str(args.get("parent_id", ""))
    parent_id = _eid_from_str(parent_arg_str)

    if "position" in args:
        pos = _vec3(args["position"])
        new_id = az.editor.ToolsApplicationRequestBus(
            az.bus.Broadcast, "CreateNewEntityAtPosition", pos, parent_id,
        )
    else:
        new_id = az.editor.ToolsApplicationRequestBus(
            az.bus.Broadcast, "CreateNewEntity", parent_id,
        )

    if not _eid_is_valid(new_id):
        # Diagnostic hint — real failure is usually "no level loaded"
        # but if a level IS loaded the binding has shifted again.
        level_hint = ""
        try:
            legacy = getattr(az, "legacy", None)
            general = getattr(legacy, "general", None) if legacy is not None else None
            name_fn = getattr(general, "get_current_level_name", None) if general else None
            lvl = name_fn() if name_fn else None
            if lvl is None:
                level_hint = " (could not query level status)"
            elif not lvl:
                level_hint = " (no level is currently loaded — File → New Level / Open Level)"
            else:
                level_hint = f" (current level: {lvl!r}; binding may have shifted)"
        except Exception:    # noqa: BLE001
            level_hint = " (could not query level status)"
        raise RuntimeError(f"CreateNewEntity returned invalid id{level_hint}")

    az.editor.EditorEntityAPIBus(
        az.bus.Event, "SetName", new_id, name,
    )

    # V9.2 fix: explicit SetParent for the case where CreateNewEntity*'s
    # parent param was silently ignored (live: this build re-roots every
    # new entity under the Level container regardless of the bus arg).
    # Only fires when caller actually wanted a parent — empty string ""
    # → invalid EntityId → SetParent would clear the parent which is
    # exactly what CreateNewEntity already did, so it'd be a no-op.
    if parent_arg_str and _eid_is_valid(parent_id):
        az.editor.EditorEntityAPIBus(
            az.bus.Event, "SetParent", new_id, parent_id,
        )

    return {
        "entity_id": _eid_to_str(new_id),
        "name": name,
        "parent_id": parent_arg_str if parent_arg_str else "",
    }


@mcp_tool("entity_destroy", summary="Delete an entity by id (and its children).")
def entity_destroy(args: dict) -> dict:
    az = _azlmbr_shim.get()
    eid = _eid_from_str(str(args["entity_id"]))
    az.editor.ToolsApplicationRequestBus(
        az.bus.Broadcast, "DeleteEntityById", eid,
    )
    return {"entity_id": str(args["entity_id"]), "deleted": True}


@mcp_tool("entity_set_parent", summary="Re-parent an entity (or detach if parent_id empty).")
def entity_set_parent(args: dict) -> dict:
    az = _azlmbr_shim.get()
    eid = _eid_from_str(str(args["entity_id"]))
    parent = _eid_from_str(str(args.get("parent_id", "")))
    az.editor.EditorEntityAPIBus(
        az.bus.Event, "SetParent", eid, parent,
    )
    return {"entity_id": str(args["entity_id"]), "parent_id": str(args.get("parent_id", ""))}


@mcp_tool("entity_set_transform", summary="Set entity world translation (rotation/scale TBD).")
def entity_set_transform(args: dict) -> dict:
    az = _azlmbr_shim.get()
    eid = _eid_from_str(str(args["entity_id"]))
    if "position" in args:
        az.components.TransformBus(
            az.bus.Event, "SetWorldTranslation", eid, _vec3(args["position"]),
        )
    # Rotation / scale plumbing arrives once we have a real verifier asking for it.
    return {"entity_id": str(args["entity_id"]), "applied": True}


def _walk_hierarchy(az: Any, root: Any, max_depth: int = 64) -> list:
    """Depth-first hierarchy walk via ``EditorEntityInfoRequestBus.GetChildren``.

    There's no flat enumeration API exposed to Python (``GetAllEntities``
    DOES NOT exist — calling it crashes Editor). So we recurse from the
    level root.

    ``max_depth`` is a runaway-loop guard for malformed scene data;
    legitimate hierarchies are well under 64 deep.
    """
    out: list = []
    if not _eid_is_valid(root):
        return out
    stack: list[tuple[Any, int]] = [(root, 0)]
    seen: set[str] = set()
    while stack:
        eid, depth = stack.pop()
        key = _eid_to_str(eid)
        if key in seen or depth > max_depth:
            continue
        seen.add(key)
        out.append(eid)
        children = az.editor.EditorEntityInfoRequestBus(
            az.bus.Event, "GetChildren", eid,
        ) or []
        for child in children:
            if _eid_is_valid(child):
                stack.append((child, depth + 1))
    return out


@mcp_tool("entity_find_by_name", summary="Walk the level hierarchy and return entities matching name.")
def entity_find_by_name(args: dict) -> dict:
    az = _azlmbr_shim.get()
    target = str(args["name"])
    root = az.editor.ToolsApplicationRequestBus(
        az.bus.Broadcast, "GetCurrentLevelEntityId",
    )
    matches: list[str] = []
    for eid in _walk_hierarchy(az, root):
        got = az.editor.EditorEntityInfoRequestBus(az.bus.Event, "GetName", eid)
        if got == target:
            matches.append(_eid_to_str(eid))
    return {"name": target, "entity_ids": matches}


@mcp_tool("entity_list", summary="List every entity in the active level (id + name).")
def entity_list(args: dict) -> dict:
    az = _azlmbr_shim.get()
    root = az.editor.ToolsApplicationRequestBus(
        az.bus.Broadcast, "GetCurrentLevelEntityId",
    )
    out: list[dict[str, str]] = []
    for eid in _walk_hierarchy(az, root):
        out.append({
            "entity_id": _eid_to_str(eid),
            "name": az.editor.EditorEntityInfoRequestBus(az.bus.Event, "GetName", eid),
        })
    return {"count": len(out), "entities": out}
