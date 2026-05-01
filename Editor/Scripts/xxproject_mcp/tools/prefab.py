"""Prefab tools — verified against PrefabPublicRequestHandler.cpp:30.

The Python-bound prefab API is reflected onto its OWN module
(``azlmbr.prefab``, NOT ``azlmbr.editor``). Methods exposed:

  - ``InstantiatePrefab(filePath, parent_id, position)`` →
        ``Outcome<EntityId, string>`` — container entity id on success
  - ``CreatePrefabInMemory(entity_id_list, filePath)`` →
        ``Outcome<EntityId, string>`` — saves selected entities as a
        prefab template to ``filePath``, returns container entity id
  - ``DeleteEntitiesAndAllDescendantsInInstance(entity_id_list)`` →
        ``Outcome<void, string>`` — bulk delete with hierarchy

Wire format (consistent with entity tools):
  - file paths are project-relative strings (``"Prefabs/Wall.prefab"``)
  - entity ids opaque decimal strings
  - position [x, y, z] floats
"""
from __future__ import annotations

from typing import Any

from .. import _azlmbr_shim
from ..registry import mcp_tool
from .entity import _eid_from_str, _eid_is_valid, _eid_to_str, _vec3


def _outcome_value_or_raise(outcome: Any, op_name: str) -> Any:
    """AZ::Outcome → unwrapped value, or raise with engine error message."""
    if outcome is None:
        raise RuntimeError(f"{op_name} returned None (binding may not be available)")
    is_success = getattr(outcome, "IsSuccess", None)
    if is_success is None or not callable(is_success):
        # Some bindings return the value directly; pass it through.
        return outcome
    if not is_success():
        msg = "(no error message)"
        get_error = getattr(outcome, "GetError", None)
        if callable(get_error):
            try:
                msg = str(get_error())
            except Exception:    # noqa: BLE001
                pass
        raise RuntimeError(f"{op_name} failed: {msg}")
    get_value = getattr(outcome, "GetValue", None)
    return get_value() if callable(get_value) else outcome


@mcp_tool(
    "prefab_instantiate",
    summary="Spawn a prefab instance from a .prefab file at a position under a parent.",
)
def prefab_instantiate(args: dict) -> dict:
    """args: ``{"file_path": str, "parent_id"?: str, "position"?: [x,y,z]}``

    Returns ``{"container_entity_id": "<id>", "file_path": str}`` — the
    container entity is the prefab's root in the scene hierarchy."""
    az = _azlmbr_shim.get()
    file_path = str(args["file_path"])
    parent_id = _eid_from_str(str(args.get("parent_id", "")))
    position = _vec3(args.get("position"))

    outcome = az.prefab.PrefabPublicRequestBus(
        az.bus.Broadcast,
        "InstantiatePrefab",
        file_path,
        parent_id,
        position,
    )
    container_eid = _outcome_value_or_raise(outcome, "InstantiatePrefab")
    if not _eid_is_valid(container_eid):
        raise RuntimeError(f"InstantiatePrefab({file_path!r}) returned invalid container EntityId")
    return {"container_entity_id": _eid_to_str(container_eid), "file_path": file_path}


@mcp_tool(
    "prefab_create_from_entities",
    summary="Create a new prefab template (in-memory) from a set of entities; saves to file_path.",
)
def prefab_create_from_entities(args: dict) -> dict:
    """args: ``{"entity_ids": ["<id>", ...], "file_path": str}``

    Returns ``{"container_entity_id": "<id>", "file_path": str,
    "source_count": int}``."""
    az = _azlmbr_shim.get()
    file_path = str(args["file_path"])
    raw_ids = args.get("entity_ids") or []
    if not isinstance(raw_ids, list) or not raw_ids:
        raise ValueError("'entity_ids' must be a non-empty list of id strings")
    eid_list = [_eid_from_str(str(s)) for s in raw_ids]

    outcome = az.prefab.PrefabPublicRequestBus(
        az.bus.Broadcast,
        "CreatePrefabInMemory",
        eid_list,
        file_path,
    )
    container_eid = _outcome_value_or_raise(outcome, "CreatePrefabInMemory")
    if not _eid_is_valid(container_eid):
        raise RuntimeError(f"CreatePrefabInMemory({file_path!r}) returned invalid container EntityId")
    return {
        "container_entity_id": _eid_to_str(container_eid),
        "file_path": file_path,
        "source_count": len(eid_list),
    }


@mcp_tool(
    "prefab_delete_entities",
    summary="Bulk-delete entities + all descendants from their owning prefab instance.",
)
def prefab_delete_entities(args: dict) -> dict:
    """args: ``{"entity_ids": ["<id>", ...]}``

    All entities must belong to the same prefab instance — this tool
    rejects mixed-instance batches. For mixed deletes, fall back to
    repeated ``entity_destroy`` calls.

    Returns ``{"deleted_count": int}``."""
    az = _azlmbr_shim.get()
    raw_ids = args.get("entity_ids") or []
    if not isinstance(raw_ids, list) or not raw_ids:
        raise ValueError("'entity_ids' must be a non-empty list of id strings")
    eid_list = [_eid_from_str(str(s)) for s in raw_ids]

    outcome = az.prefab.PrefabPublicRequestBus(
        az.bus.Broadcast,
        "DeleteEntitiesAndAllDescendantsInInstance",
        eid_list,
    )
    _outcome_value_or_raise(outcome, "DeleteEntitiesAndAllDescendantsInInstance")
    return {"deleted_count": len(eid_list)}
