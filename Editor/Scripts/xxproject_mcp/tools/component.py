"""Component tools — add / remove / set property / list types / get props.

Component identity on the wire:
  - ``component_type`` is a string. We resolve it via
    ``EditorComponentAPIBus.FindComponentTypeIdsByEntityType`` against the
    component **class name** ("MeshComponent", "LightComponent",
    "CombatComponent" — i.e. the AZ_COMPONENT-registered name). Resolving
    from a friendly name keeps the wire JSON readable and lets MAF
    specialists request "CombatComponent" without juggling UUIDs.
  - The Component **handle** returned from ``AddComponentsOfType`` is
    what later property-set / get calls take. We render it as a
    decimal string for transport (uint64 inside).

Property paths use O3DE's ``EditorPropertyEditor`` dot-paths
(e.g. ``"Configuration.AttackDamage"``). Values use natural JSON.
"""
from __future__ import annotations

from typing import Any, Optional

from .. import _azlmbr_shim
from ..registry import mcp_tool
from .entity import _eid_from_str   # reuse the EntityId converter


def _entity_type_game(az: Any) -> Any:
    """Resolve the "Game" EntityType enum value across O3DE binding shapes.

    Some builds expose ``azlmbr.entity.EntityType.Game`` (enum-style).
    The flat-extension build the user is on lists ``EntityType`` as a
    top-level attr — we probe a couple of common locations and fall
    back to integer 0 (Game has been enum value 0 historically).
    """
    et_cls = getattr(az.entity, "EntityType", None)
    if et_cls is not None:
        for attr in ("Game", "GameEntity", "Editor"):
            v = getattr(et_cls, attr, None)
            if v is not None:
                return v
    legacy = getattr(az.entity, "EntityType_Game", None)
    if legacy is not None:
        return legacy
    return 0   # historical default — Game = 0


def _resolve_component_type_id(class_name: str) -> Any:
    """Class name string → uuid (TypeId). Raises on unknown.

    V9.7 hardening: defensive against bindings where the returned
    Uuid object's ``.IsValid()`` is missing / is None — falls back to
    ``bool(tid)``. Same pattern V9.5 ``_resolve_type_id_map`` already
    uses; this function predated that fix.
    """
    az = _azlmbr_shim.get()
    type_ids = az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "FindComponentTypeIdsByEntityType",
        [class_name],
        _entity_type_game(az),
    )
    if not type_ids:
        raise ValueError(f"unknown component type: {class_name!r}")
    tid = type_ids[0]
    if tid is None:
        raise ValueError(f"unknown component type: {class_name!r}")
    try:
        valid = tid.IsValid()
    except (AttributeError, TypeError):
        valid = bool(tid)
    if not valid:
        raise ValueError(f"unknown component type: {class_name!r}")
    return tid


def _comp_id_to_str(comp_id: Any) -> str:
    """Render a component handle (``EntityComponentIdPair`` in this build,
    or older single-id forms) as a string.

    V9.7 hardening: live ``component_add`` returned EntityComponentIdPair
    via ``AddComponentsOfType``. ``int(pair)`` raises TypeError; the
    pre-V9.7 fallback ``pair.ToString()`` then crashed with
    ``'NoneType' object is not callable`` because ``ToString`` either
    doesn't exist on the binding OR is None. Defensive cascade now:
    int → ToString (only if callable) → repr.
    """
    if comp_id is None:
        return ""
    try:
        return str(int(comp_id))
    except (TypeError, ValueError):
        pass
    fn = getattr(comp_id, "ToString", None)
    if callable(fn):
        try:
            return str(fn()).strip("[]")
        except Exception:    # noqa: BLE001
            pass
    return repr(comp_id)


@mcp_tool("component_add", summary="Add a component (by class name) to an entity.")
def component_add(args: dict) -> dict:
    """args: ``{"entity_id": str, "component_type": str, "properties"?: dict}``.

    Returns ``{"component_id": str, "type": str}``."""
    az = _azlmbr_shim.get()
    eid = _eid_from_str(str(args["entity_id"]))
    type_name = str(args["component_type"])
    type_id = _resolve_component_type_id(type_name)

    outcome = az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "AddComponentsOfType",
        eid,
        [type_id],
    )
    if outcome is None or not outcome.IsSuccess():
        msg = outcome.GetError() if outcome is not None else "(no outcome)"
        raise RuntimeError(f"AddComponentsOfType failed: {msg}")

    comp_handles = outcome.GetValue() or []
    if not comp_handles:
        raise RuntimeError("AddComponentsOfType returned no component handles")
    comp_id = comp_handles[0]

    # Optional initial properties — set them via the same path-style API
    # used by component_set_property.
    initial_props = args.get("properties") or {}
    if initial_props:
        for path, value in initial_props.items():
            _set_property(comp_id, str(path), value)

    return {"component_id": _comp_id_to_str(comp_id), "type": type_name}


@mcp_tool("component_remove", summary="Remove a component by its id (entity remains).")
def component_remove(args: dict) -> dict:
    az = _azlmbr_shim.get()
    # AZ side takes a list of EditorComponentIds.
    comp_id = args["component_id"]
    az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "RemoveComponents",
        [comp_id],
    )
    return {"component_id": str(comp_id), "removed": True}


@mcp_tool("component_set_property", summary="Set one property on a component (dot-path).")
def component_set_property(args: dict) -> dict:
    comp_id = args["component_id"]
    path = str(args["path"])
    value = args["value"]
    _set_property(comp_id, path, value)
    return {"component_id": str(comp_id), "path": path, "set": True}


def _set_property(comp_id: Any, path: str, value: Any) -> None:
    """Internal — used by both ``component_set_property`` and the
    ``properties`` shortcut on ``component_add``."""
    az = _azlmbr_shim.get()
    outcome = az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "SetComponentProperty",
        comp_id,
        path,
        value,
    )
    if outcome is None or not outcome.IsSuccess():
        msg = outcome.GetError() if outcome is not None else "(no outcome)"
        raise RuntimeError(f"SetComponentProperty failed for {path!r}: {msg}")


@mcp_tool("component_get_properties", summary="Read every visible property on a component.")
def component_get_properties(args: dict) -> dict:
    az = _azlmbr_shim.get()
    comp_id = args["component_id"]
    paths = az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "BuildComponentPropertyList",
        comp_id,
    ) or []
    out: dict[str, Any] = {}
    for p in paths:
        outcome = az.editor.EditorComponentAPIBus(
            az.bus.Broadcast,
            "GetComponentProperty",
            comp_id,
            p,
        )
        if outcome is not None and outcome.IsSuccess():
            out[p] = outcome.GetValue()
    return {"component_id": str(comp_id), "properties": out}


@mcp_tool("component_list_types", summary="Enumerate every Component class registered to Editor.")
def component_list_types(args: dict) -> dict:
    """No filtering yet — return all. Useful for letting MAF specialists
    discover what's available before composing entity blueprints."""
    az = _azlmbr_shim.get()
    names: list[str] = az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "FindComponentTypeNames",
        _entity_type_game(az),
    ) or []
    return {"count": len(names), "type_names": sorted(set(names))}
