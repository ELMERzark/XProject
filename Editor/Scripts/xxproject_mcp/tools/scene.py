"""Scene snapshot — single tool that returns the current level state in
one shape suitable for LLM context injection.

Why a separate tool rather than composing the existing entity_list +
component_get_properties + entity_set_transform readers: those return
each fact in a different JSON shape, the LLM would have to stitch
them. ``scene_query`` produces one canonical record per entity (id +
name + transform + component class names) so the prompt template is
deterministic and the LLM can do "find entity 'M6c_Spawn', position
+ (5,0,0), build wall at that position" type reasoning.

Performance:
  - We walk the level hierarchy ONCE (existing ``_walk_hierarchy``)
  - Component check uses ``HasComponentOfType`` against a curated list
    of "interesting" types by default (~20 types). With 50 entities
    that's ~1000 bus calls — sub-second on warm cache. Pass
    ``component_types_filter=None`` (or omit ``include_components``)
    to include all registered types — slower but complete.
  - ``max_entities`` defaults to 500 so a runaway hierarchy can't
    block the pump for minutes.

API verified against
``Code/Framework/AzToolsFramework/.../EditorComponentAPIBus.h:60-76``
(HasComponentOfType / GetComponentsOfType) and
``Code/Framework/AzFramework/AzFramework/Components/TransformComponent.cpp:798-853``
(GetWorldTranslation / GetWorldRotation / GetWorldUniformScale).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from .. import _azlmbr_shim
from ..registry import mcp_tool
from .component import _entity_type_game
from .entity import _eid_to_str, _walk_hierarchy


# Curated default — common gameplay / rendering / physics / audio
# components plus the always-present TransformComponent. Anything not
# on this list gets ignored unless the caller passes a custom filter.
# Keep moderate (~20) so per-entity cost stays bounded.
INTERESTING_COMPONENT_TYPES: tuple[str, ...] = (
    "TransformComponent",
    "MeshComponent",
    "ActorComponent",
    "AnimGraphComponent",
    "LightComponent",
    "CameraComponent",
    "PhysicsRigidBodyComponent",
    "RigidBodyComponent",
    "StaticRigidBodyComponent",
    "BoxColliderComponent",
    "SphereColliderComponent",
    "CapsuleColliderComponent",
    "MeshColliderComponent",
    "PhysicsCharacterControllerComponent",
    "ScriptComponent",
    "LuaScriptComponent",
    "SpawnerComponent",
    "TagComponent",
    "AudioListenerComponent",
    "AudioTriggerComponent",
)


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _safe_get_transform(
    az: Any,
    eid: Any,
    transform_type_id: Optional[Any] = None,
) -> Optional[dict]:
    """Pull (position, rotation, scale) for one entity. Returns None when:
    - the bus call throws (binding shifted)
    - all reads come back None (entity gone / probe failed)
    - ``transform_type_id`` is provided and the entity has no
      TransformComponent (verified live: bus.Event.GetWorldUniformScale
      against an entity without TransformComponent returns wildly
      uninitialized values like 3.26e+34, which would poison the LLM
      prompt with bogus precision).
    """
    if transform_type_id is not None:
        try:
            has_tx = az.editor.EditorComponentAPIBus(
                az.bus.Broadcast, "HasComponentOfType", eid, transform_type_id,
            )
        except Exception:    # noqa: BLE001
            has_tx = True    # binding hiccup — fall through to read attempt
        if not has_tx:
            return None

    try:
        pos = az.components.TransformBus(az.bus.Event, "GetWorldTranslation", eid)
        rot = az.components.TransformBus(az.bus.Event, "GetWorldRotation", eid)
        scale = az.components.TransformBus(az.bus.Event, "GetWorldUniformScale", eid)
    except Exception:    # noqa: BLE001
        return None
    if pos is None and rot is None and scale is None:
        return None

    def _v3(v: Any) -> list[float]:
        if v is None:
            return [0.0, 0.0, 0.0]
        return [float(getattr(v, "x", 0.0)), float(getattr(v, "y", 0.0)), float(getattr(v, "z", 0.0))]

    try:
        scale_f = float(scale) if scale is not None else 1.0
    except (TypeError, ValueError):
        scale_f = 1.0
    # Defensive sanity clamp: if the scale read came back outside any
    # remotely sensible range, treat the entire transform as untrusted.
    # Live snapshot showed 3.26e+34 from entities lacking TransformComponent
    # when HasComponentOfType wasn't gating; this catches the case even if
    # the gate above returns a false positive.
    if not (-1e9 < scale_f < 1e9):
        return None

    return {
        "position": _v3(pos),
        "rotation_euler": _v3(rot),    # radians, Z-Y-X order per O3DE convention
        "scale": scale_f,
    }


def _resolve_type_id_map(az: Any, type_names: tuple[str, ...]) -> dict[str, Any]:
    """Bulk-resolve a list of class names → type IDs in one bus call.
    Returns ``{name: type_id}`` for every name whose ID is valid; unknown
    names silently dropped (saves caller from feature-detecting which
    types ship in this build)."""
    if not type_names:
        return {}
    try:
        type_ids = az.editor.EditorComponentAPIBus(
            az.bus.Broadcast,
            "FindComponentTypeIdsByEntityType",
            list(type_names),
            _entity_type_game(az),
        ) or []
    except Exception:    # noqa: BLE001
        return {}
    out: dict[str, Any] = {}
    for name, tid in zip(type_names, type_ids):
        if tid is None:
            continue
        try:
            valid = bool(tid.IsValid())
        except Exception:    # noqa: BLE001
            valid = bool(tid)
        if valid:
            out[name] = tid
    return out


def _components_on_entity(az: Any, eid: Any, type_id_map: dict[str, Any]) -> list[str]:
    """Returns the subset of ``type_id_map`` keys whose component is
    attached to ``eid``. ``HasComponentOfType`` is sub-millisecond per
    call so iterating ~20 types per entity is cheap."""
    found: list[str] = []
    for name, tid in type_id_map.items():
        try:
            has = az.editor.EditorComponentAPIBus(
                az.bus.Broadcast, "HasComponentOfType", eid, tid,
            )
        except Exception:    # noqa: BLE001
            continue
        if has:
            found.append(name)
    return found


def _level_info(az: Any) -> dict[str, str]:
    """Best-effort level name + path. Empty strings when no level loaded
    or when ``azlmbr.legacy.general`` isn't reflected."""
    out = {"name": "", "path": ""}
    legacy = getattr(az, "legacy", None)
    general = getattr(legacy, "general", None) if legacy is not None else None
    if general is None:
        return out
    name_fn = getattr(general, "get_current_level_name", None)
    path_fn = getattr(general, "get_current_level_path", None)
    try:
        if name_fn:
            out["name"] = str(name_fn() or "")
        if path_fn:
            out["path"] = str(path_fn() or "")
    except Exception:    # noqa: BLE001
        pass
    return out


@mcp_tool(
    "scene_query",
    summary="Snapshot every entity in the level (id + name + transform + component class names).",
)
def scene_query(args: dict) -> dict:
    """args (all optional):

      - ``max_entities``       int   default 500. Cap so a runaway
        hierarchy can't block the pump for minutes.
      - ``include_transforms`` bool  default True. Populate
        ``transform.{position, rotation_euler, scale}``.
      - ``include_components`` bool  default True. Populate
        ``components: [class_name, ...]`` (filtered by
        ``component_types_filter``).
      - ``component_types_filter`` list[str] | None
        Default ``INTERESTING_COMPONENT_TYPES`` (~20 common types).
        Pass an explicit list to widen / narrow. Pass ``None``
        explicitly to enumerate ALL registered Game types (slower
        but complete).

    Returns:

      ``{snapshot_at, level: {name, path}, entity_count, truncated,
      entities: [{entity_id, name, transform: {...}|None, components:
      [name, ...]}]}``
    """
    az = _azlmbr_shim.get()

    max_entities = int(args.get("max_entities", 500))
    include_transforms = bool(args.get("include_transforms", True))
    include_components = bool(args.get("include_components", True))

    if "component_types_filter" in args:
        filter_arg = args["component_types_filter"]
        if filter_arg is None:
            try:
                all_names = az.editor.EditorComponentAPIBus(
                    az.bus.Broadcast,
                    "BuildComponentTypeNameListByEntityType",
                    _entity_type_game(az),
                ) or []
            except Exception:    # noqa: BLE001
                all_names = []
            type_filter = tuple(sorted(set(str(n) for n in all_names)))
        else:
            type_filter = tuple(str(n) for n in filter_arg)
    else:
        type_filter = INTERESTING_COMPONENT_TYPES

    type_id_map: dict[str, Any] = {}
    if include_components and type_filter:
        type_id_map = _resolve_type_id_map(az, type_filter)

    # Always resolve TransformComponent's id (even when components are
    # disabled in the output) so _safe_get_transform can gate transform
    # reads on its presence. Otherwise entities without TransformComponent
    # return uninitialized garbage (live: scale=3.26e+34).
    transform_type_id: Optional[Any] = type_id_map.get("TransformComponent")
    if include_transforms and transform_type_id is None:
        tx_only = _resolve_type_id_map(az, ("TransformComponent",))
        transform_type_id = tx_only.get("TransformComponent")

    root = az.editor.ToolsApplicationRequestBus(
        az.bus.Broadcast, "GetCurrentLevelEntityId",
    )
    all_eids = _walk_hierarchy(az, root)
    truncated = len(all_eids) > max_entities
    eids = all_eids[:max_entities]

    entities: list[dict] = []
    for eid in eids:
        entry: dict = {
            "entity_id": _eid_to_str(eid),
            "name": az.editor.EditorEntityInfoRequestBus(
                az.bus.Event, "GetName", eid,
            ),
        }
        if include_transforms:
            entry["transform"] = _safe_get_transform(az, eid, transform_type_id)
        if include_components:
            entry["components"] = _components_on_entity(az, eid, type_id_map)
        entities.append(entry)

    return {
        "snapshot_at": _utcnow_iso(),
        "level": _level_info(az),
        "entity_count": len(entities),
        "truncated": truncated,
        "entities": entities,
    }
