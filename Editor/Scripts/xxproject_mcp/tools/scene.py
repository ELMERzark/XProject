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
from .entity import _eid_is_valid, _eid_to_str, _walk_hierarchy


# Curated default — common gameplay / rendering / physics / audio
# components, addressed by the **friendly display name** the
# EditorComponentAPI exposes (NOT the C++ class name). Live diagnostic
# 2026-05-03 confirmed this build returns names like ``"Mesh"`` /
# ``"PhysX Mesh Collider"``, not ``"MeshComponent"``. Names that don't
# resolve in this build silently drop out — the snapshot still lists
# any that do.
#
# TransformComponent is intentionally absent: it's added implicitly by
# Editor and does NOT appear in BuildComponentTypeNameListByEntityType
# (Game). Transform info reaches the snapshot via TransformBus reads,
# not via the component-class enumeration.
INTERESTING_COMPONENT_TYPES: tuple[str, ...] = (
    "Mesh",
    "Material",
    "Light",
    "Camera",
    "Decal",
    "PhysX Static Rigid Body",
    "PhysX Dynamic Rigid Body",
    "PhysX Character Controller",
    "PhysX Mesh Collider",
    "PhysX Primitive Collider",
    "PhysX Shape Collider",
    "Box Shape",
    "Sphere Shape",
    "Capsule Shape",
    "Cylinder Shape",
    "Lua Script",
    "Spawner",
    "Tag",
    "Audio Listener",
    "Audio Trigger",
    "Actor",
    "AnimGraph",
)


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _safe_get_transform(
    az: Any,
    eid: Any,
    transform_type_id: Optional[Any] = None,    # kept for API stability; no longer used
) -> Optional[dict]:
    """Pull (position, rotation, scale) for one entity. Returns None when:
    - the bus call throws (binding shifted)
    - all reads come back None (entity gone / probe failed)
    - ``scale`` lands outside any sensible range (sentinel for entities
      with no transform — live: scale=3.26e+34 on the level root)

    Earlier revisions tried to gate on ``HasComponentOfType("TransformComponent")``
    via the EditorComponentAPI, but live diagnostic showed ``TransformComponent``
    is NOT in ``BuildComponentTypeNameListByEntityType(EntityType().Game)`` —
    Editor adds it implicitly outside the regular component-descriptor
    surface. So we read the transform directly + rely on the scale
    clamp to catch the few entities (level root) where the read is
    meaningless.
    """
    _ = transform_type_id    # intentionally unused — see docstring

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
    # Sanity clamp: scale outside [-1e9, 1e9] is the level-root sentinel
    # (live: 3.26e+34). Treat the whole transform as untrusted.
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


# V9.5 M3 live-fix: noise patterns to filter out from property values.
# Live snapshot of Ground revealed three classes of useless data:
#   1. PythonProxyObject placeholders (sub-dicts the binding can't unwrap)
#   2. uint32 / uint64 max sentinels = "unset" markers (4294967295,
#      18446744073709551615)
#   3. NaN floats (occasional)
# Filtering at stringify time means snapshot file is smaller AND MAF
# render is unchanged.
_SENTINEL_VALUES_AS_STR: frozenset[str] = frozenset({
    "4294967295",            # uint32 max
    "18446744073709551615",  # uint64 max
})


def _stringify_property_value(v: Any) -> Optional[str]:
    """Coerce a GetComponentProperty AZStd::any value to a short string
    suitable for prompt rendering. Engine values come back as native
    Python (str / int / float / bool) when the C++ type is plain, OR as
    PythonProxyObject / Asset / etc. when complex. Defensive — we never
    raise; worst case caller gets ``"<unrenderable: ...>"``.

    Returns ``None`` for noise patterns (PythonProxyObject placeholder,
    uint sentinels, empty string) so the caller can skip the path
    entirely instead of cluttering the prompt with useless lines.

    Cap at 200 chars so a single huge property (asset hint dumps,
    multi-line strings) can't blow up the prompt by itself."""
    try:
        if v is None or v == "":
            return None
        if isinstance(v, (str, int, float, bool)):
            s = str(v)
        elif isinstance(v, (list, tuple)):
            inner = []
            for x in v:
                rendered = _stringify_property_value(x)
                inner.append(rendered if rendered is not None else "")
            s = "[" + ", ".join(inner) + "]"
        else:
            # Probable PythonProxyObject. Try ToString / repr.
            for attr in ("ToString", "to_string"):
                fn = getattr(v, attr, None)
                if callable(fn):
                    try:
                        s = str(fn())
                        break
                    except Exception:    # noqa: BLE001
                        continue
            else:
                s = repr(v)
    except Exception as exc:    # noqa: BLE001
        return f"<unrenderable: {type(v).__name__}: {exc}>"

    # Noise filters:
    if s in _SENTINEL_VALUES_AS_STR:
        return None
    if "PythonProxyObject" in s:
        # Live: most "<AZStd::any via PythonProxyObject at 0x...>" are
        # opaque sub-dicts the binding couldn't unwrap. Useless to LLM.
        return None
    # NaN check (some properties can come back NaN)
    try:
        if isinstance(v, float) and v != v:    # NaN compares unequal to itself
            return None
    except Exception:    # noqa: BLE001
        pass

    if len(s) > 200:
        s = s[:197] + "..."
    return s


def _read_component_properties(az: Any, eid: Any, comp_name: str, type_id: Any) -> dict:
    """For one entity-component combo, return ``{path: value_str}`` for
    every readable property. Defensive at every step — a single bad
    property doesn't drop the rest. Empty dict on any catastrophic
    failure (no such component, bus exception)."""
    out: dict = {}
    try:
        outcome = az.editor.EditorComponentAPIBus(
            az.bus.Broadcast, "GetComponentsOfType", eid, type_id,
        )
    except Exception:    # noqa: BLE001
        return out
    if outcome is None:
        return out
    try:
        if not outcome.IsSuccess():
            return out
        pairs = outcome.GetValue() or []
    except Exception:    # noqa: BLE001
        return out
    if not pairs:
        return out
    pair = pairs[0]    # typically only one component per type per entity

    # List the property paths this component exposes.
    try:
        paths = az.editor.EditorComponentAPIBus(
            az.bus.Broadcast, "BuildComponentPropertyList", pair,
        ) or []
    except Exception:    # noqa: BLE001
        return out

    for path in paths:
        path_s = str(path)
        # V9.5 M3 live-fix: ``Stats|`` prefix paths are read-only diagnostics
        # (Tri Count / Vert Count / Mesh Count). Useful for debugging but
        # NOT for "use the same X as Y" tasks the LLM should be writing.
        # Filter at source so they don't bloat the snapshot file or prompt.
        if "Stats|" in path_s or "Stats" == path_s:
            continue
        try:
            prop_outcome = az.editor.EditorComponentAPIBus(
                az.bus.Broadcast, "GetComponentProperty", pair, path_s,
            )
        except Exception:    # noqa: BLE001
            continue
        if prop_outcome is None:
            continue
        try:
            if not prop_outcome.IsSuccess():
                continue
            value = prop_outcome.GetValue()
        except Exception:    # noqa: BLE001
            continue
        s = _stringify_property_value(value)
        if s is None:
            # Stringify rejected as noise (PythonProxyObject / sentinel /
            # empty). Skip entirely — the path doesn't even appear.
            continue
        out[path_s] = s

    return out


def _safe_get_parent(az: Any, eid: Any) -> str:
    """Returns parent entity id as a decimal string, or empty string when
    the entity is the level root / has no parent / the bus call throws.

    Top-level detection uses ``_eid_is_valid`` rather than string
    comparison: O3DE's EntityId "invalid" sentinel is built-engine-
    dependent — live observation shows the level root reports parent
    id ``4294967295`` (= ``0xFFFFFFFF``, uint32 max) on this build,
    not ``0``. ``IsValid()`` is the only reliable gate. Falls back to
    string-comparison for the historical ``"0"`` form.
    """
    try:
        parent = az.editor.EditorEntityInfoRequestBus(
            az.bus.Event, "GetParent", eid,
        )
    except Exception:    # noqa: BLE001
        return ""
    if parent is None:
        return ""
    # IsValid() is the authoritative check — handles both 0 and
    # 0xFFFFFFFF sentinels regardless of binding form.
    try:
        if not _eid_is_valid(parent):
            return ""
    except Exception:    # noqa: BLE001
        pass    # fall through to string check
    s = _eid_to_str(parent)
    if s in ("", "0", "4294967295"):
        return ""
    return s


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
      - ``include_component_properties`` bool default False (V9.5).
        When True AND ``include_components`` is True, populates
        ``component_properties: {component_name: {path: value_str}}``
        per entity. Adds ~10 bus calls per entity-component pair
        (GetComponentsOfType + BuildComponentPropertyList +
        GetComponentProperty per path), so on a 22-entity scene
        with avg 1 component/entity this is ~200 extra bus calls.
        Default OFF — opt in by passing True (or by calling
        ``write_scene_snapshot`` which now defaults to True).

    Returns:

      ``{snapshot_at, level: {name, path}, entity_count, truncated,
      entities: [{entity_id, parent_id, name, transform: {...}|None,
      components: [name, ...], component_properties?: {name: {path: value}}}]}``

    ``parent_id`` is a decimal-string entity id, or empty string for
    top-level nodes (level root + entities directly under it).
    """
    az = _azlmbr_shim.get()

    max_entities = int(args.get("max_entities", 500))
    include_transforms = bool(args.get("include_transforms", True))
    include_components = bool(args.get("include_components", True))
    include_component_properties = bool(
        args.get("include_component_properties", False)
    )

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
            "parent_id": _safe_get_parent(az, eid),
            "name": az.editor.EditorEntityInfoRequestBus(
                az.bus.Event, "GetName", eid,
            ),
        }
        if include_transforms:
            entry["transform"] = _safe_get_transform(az, eid)
        if include_components:
            comps = _components_on_entity(az, eid, type_id_map)
            entry["components"] = comps
            if include_component_properties and comps:
                props_by_comp: dict = {}
                for comp_name in comps:
                    tid = type_id_map.get(comp_name)
                    if tid is None:
                        continue
                    props_by_comp[comp_name] = _read_component_properties(
                        az, eid, comp_name, tid,
                    )
                entry["component_properties"] = props_by_comp
        entities.append(entry)

    return {
        "snapshot_at": _utcnow_iso(),
        "level": _level_info(az),
        "entity_count": len(entities),
        "truncated": truncated,
        "entities": entities,
    }
