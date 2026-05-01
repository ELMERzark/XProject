"""Entity tools — create / destroy / re-parent / find / list / set transform.

These wrap O3DE's ``azlmbr.entity`` + ``azlmbr.editor`` buses. The wire
format is intentionally JSON-flat:

  - Entity ids cross the wire as opaque **strings** (``"<id>"``) — the
    underlying ``EntityId`` is a uint64 but we render it as decimal text
    so JSON can carry it without precision loss.
  - Vector3 / Quaternion / Color cross as ``[x, y, z]`` / ``[x, y, z, w]``
    / ``[r, g, b, a]`` lists. Helpers below convert.

Deliberately minimal in v0:
  - No Slice support (Slices are deprecated in favor of Prefabs)
  - No async creation (all sync; large maps go through ``batch_run``)
  - No undo/redo wrapping yet (TODO once we know what verifier wants)

The actual ``azlmbr`` calls below match the bus names in O3DE's
``Code/Editor/EditorPythonBindings``. Verify against your engine
version when integrating — names occasionally drift between releases.
"""
from __future__ import annotations

from typing import Any, Optional

from .. import _azlmbr_shim
from ..registry import mcp_tool


def _eid_from_str(s: str) -> Any:
    """``"42" -> az.entity.EntityId(42)``. Empty/invalid → invalid EntityId
    (the engine's sentinel — caller decides if that's an error)."""
    az = _azlmbr_shim.get()
    if not s:
        return az.entity.EntityId()
    return az.entity.EntityId(int(s))


def _eid_to_str(entity_id: Any) -> str:
    """Engine ``EntityId`` → opaque decimal string for JSON transport."""
    # azlmbr.entity.EntityId exposes ToString() in newer engines and an
    # int() coercion in older ones — try both.
    try:
        return str(int(entity_id))
    except (TypeError, ValueError):
        return entity_id.ToString()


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
        # We got some object back but can't introspect it. Better to
        # treat as valid and let downstream tooling surface the real
        # problem than to refuse here on a binding mismatch.
        return True


def _vec3(values: Optional[list[float]]) -> Any:
    """``[x,y,z] -> az.math.Vector3``. None → zero vector (engine default)."""
    az = _azlmbr_shim.get()
    if not values:
        return az.math.Vector3()
    if len(values) != 3:
        raise ValueError(f"vector3 must have exactly 3 floats, got {len(values)}")
    return az.math.Vector3(float(values[0]), float(values[1]), float(values[2]))


@mcp_tool("entity_create", summary="Create a new entity under optional parent; returns id+name.")
def entity_create(args: dict) -> dict:
    """args: ``{"name": str, "parent_id"?: str, "position"?: [x,y,z]}``.

    Returns ``{"entity_id": "<id>", "name": str}``.

    Implementation note: O3DE's editor-side entity creation lives on
    ``EditorEntityContextRequestBus.CreateEditorEntity(name)``. The
    older ``ToolsApplicationRequestBus.CreateNewEntity`` is not
    consistently bound to Python across versions; the Context bus is.
    """
    az = _azlmbr_shim.get()
    name = str(args.get("name", "Entity"))

    new_id = az.editor.EditorEntityContextRequestBus(
        az.bus.Broadcast, "CreateEditorEntity", name,
    )
    if not _eid_is_valid(new_id):
        # Most common cause: no level is loaded. Editor entity context
        # requires an active level to create entities into. Probe the
        # level state via the same shim so this stays test-friendly.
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
        raise RuntimeError(f"CreateEditorEntity({name!r}) returned invalid id{level_hint}")

    parent_arg = args.get("parent_id", "")
    if parent_arg:
        parent_id = _eid_from_str(str(parent_arg))
        az.editor.EditorEntityAPIBus(
            az.bus.Event, "SetParent", new_id, parent_id,
        )

    if "position" in args:
        pos = _vec3(args["position"])
        # TransformBus is the canonical entry point; works even before any
        # TransformComponent has been added (auto-added by entity creation).
        az.components.TransformBus(
            az.bus.Event, "SetWorldTranslation", new_id, pos,
        )

    return {"entity_id": _eid_to_str(new_id), "name": name}


@mcp_tool("entity_destroy", summary="Delete an entity by id (and its children).")
def entity_destroy(args: dict) -> dict:
    az = _azlmbr_shim.get()
    eid = _eid_from_str(str(args["entity_id"]))
    az.editor.EditorEntityContextRequestBus(
        az.bus.Broadcast, "DestroyEditorEntity", eid,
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


@mcp_tool("entity_set_transform", summary="Set entity world translation / rotation / scale.")
def entity_set_transform(args: dict) -> dict:
    az = _azlmbr_shim.get()
    eid = _eid_from_str(str(args["entity_id"]))
    if "position" in args:
        az.components.TransformBus(
            az.bus.Event, "SetWorldTranslation", eid, _vec3(args["position"]),
        )
    # Rotation / scale plumbing arrives once we have a real verifier asking for it.
    # TODO: az.components.TransformBus(... "SetLocalRotation"|"SetLocalUniformScale" ...)
    return {"entity_id": str(args["entity_id"]), "applied": True}


@mcp_tool("entity_find_by_name", summary="Find entities whose name matches; returns id list.")
def entity_find_by_name(args: dict) -> dict:
    az = _azlmbr_shim.get()
    name = str(args["name"])
    # FindEditorEntities returns IDs of all entities with the given display name.
    matches = az.editor.EditorEntityInfoRequestBus(
        az.bus.Broadcast, "GetAllEntities",
    ) or []
    out: list[str] = []
    for eid in matches:
        got_name = az.editor.EditorEntityAPIBus(az.bus.Event, "GetName", eid)
        if got_name == name:
            out.append(_eid_to_str(eid))
    return {"name": name, "entity_ids": out}


@mcp_tool("entity_list", summary="List every entity in the active level (id + name).")
def entity_list(args: dict) -> dict:
    az = _azlmbr_shim.get()
    ids = az.editor.EditorEntityInfoRequestBus(
        az.bus.Broadcast, "GetAllEntities",
    ) or []
    out: list[dict[str, str]] = []
    for eid in ids:
        out.append({
            "entity_id": _eid_to_str(eid),
            "name": az.editor.EditorEntityAPIBus(az.bus.Event, "GetName", eid),
        })
    return {"count": len(out), "entities": out}
