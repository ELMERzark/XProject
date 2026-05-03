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

import re as _re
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

    V9.10 A: live result JSON was rendering
    ``"<EntityComponentIdPair via PythonProxyObject at 2497457575616>"``
    when both int() and ToString fell through. Address noise breaks
    diff-render stability across runs. Try one more rung — pull
    ``GetEntityId``/``GetComponentId`` (or ``.entityId``/``.componentId``)
    off the pair and emit ``"eid=N:cid=M"``. Final fallback drops the
    address: ``<ClassName>``.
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
    eid = _try_extract_id(comp_id, ("GetEntityId", "entityId"))
    cid = _try_extract_id(comp_id, ("GetComponentId", "componentId"))
    if eid is not None and cid is not None:
        return f"eid={eid}:cid={cid}"
    cls = type(comp_id).__name__
    if cls and cls != "object":
        return f"<{cls}>"
    return repr(comp_id)


# V10.4 cont'd: component-id cache. EntityComponentIdPair on this build
# defeats every introspection path _comp_id_to_str tries (no int(), no
# ToString, no GetEntityId/GetComponentId), so it falls all the way back
# to "<PythonProxyObject>" which can't round-trip back to a valid handle.
# component_add stashes the original handle keyed by the string we hand
# the caller; component_set_property / component_remove / component_get_properties
# look it back up before falling back to using the string as-is on the bus.
_COMP_ID_CACHE: dict = {}


def _remember_comp_id(s: str, handle: Any) -> None:
    if s and handle is not None:
        _COMP_ID_CACHE[str(s)] = handle


def _resolve_comp_id(s_or_handle: Any) -> Any:
    """If ``s_or_handle`` is a string and the cache has a handle for it,
    return the handle. Otherwise return ``s_or_handle`` unchanged so
    callers can still pass real handles directly."""
    if isinstance(s_or_handle, str):
        cached = _COMP_ID_CACHE.get(s_or_handle)
        if cached is not None:
            return cached
    return s_or_handle


def _forget_comp_id(s: str) -> None:
    _COMP_ID_CACHE.pop(str(s), None)


def _try_extract_id(obj: Any, attr_names: tuple) -> Optional[int]:
    """Attempt to pull an integer-valued field from a binding object.
    Tries each name in order; for callables invokes with no args.
    Returns None if no name resolved to an int-coercible value."""
    for name in attr_names:
        v = getattr(obj, name, None)
        if v is None:
            continue
        if callable(v):
            try:
                v = v()
            except Exception:    # noqa: BLE001
                continue
        try:
            return int(v)
        except (TypeError, ValueError):
            continue
    return None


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

    comp_id_str = _comp_id_to_str(comp_id)
    # V10.4: stash the original handle so follow-up tool calls can
    # round-trip back through the string id even when _comp_id_to_str
    # produced the lossy "<PythonProxyObject>" fallback.
    _remember_comp_id(comp_id_str, comp_id)
    return {"component_id": comp_id_str, "type": type_name}


@mcp_tool("component_remove", summary="Remove a component by its id (entity remains).")
def component_remove(args: dict) -> dict:
    az = _azlmbr_shim.get()
    raw = args["component_id"]
    handle = _resolve_comp_id(raw)
    # AZ side takes a list of EditorComponentIds.
    az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "RemoveComponents",
        [handle],
    )
    _forget_comp_id(str(raw))
    return {"component_id": str(raw), "removed": True}


@mcp_tool("component_set_property", summary="Set one property on a component (dot-path).")
def component_set_property(args: dict) -> dict:
    raw = args["component_id"]
    handle = _resolve_comp_id(raw)
    path = str(args["path"])
    value = args["value"]
    _set_property(handle, path, value)
    return {"component_id": str(raw), "path": path, "set": True}


# V9.8 type-aware coercion patterns. C++-side SetComponentProperty
# only accepts marshalled azlmbr objects — passing a string for a
# Vector3 / AssetId / Color / Quaternion property fails with
# "value type cannot be converted". V9.7 documented this limitation;
# V9.8 closes it by parsing common shape strings (the same ones the
# snapshot reader emits, see V9.5 _stringify_property_value) and
# constructing the right azlmbr object before passing.

_RE_ASSET = _re.compile(r"^\{([0-9A-Fa-f-]+)\}:(\d+)$")
# V10.2 M4: asset path form (V9.5 snapshot stringification only emits
# UUID:N, but LLM produces path strings naturally for new asset
# references — e.g. script_writer creates Assets/Scripts/Hello.lua and
# level_designer wants to attach it to a Lua Script component without
# first looking up its UUID via asset_lookup). The path form is matched
# only when it points under ``Assets/`` (the project's authored asset
# tree) — arbitrary strings that happen to contain slashes shouldn't
# trigger a catalog lookup.
_RE_ASSET_PATH = _re.compile(r"^[Aa]ssets[/\\][^<>:\"|?*\r\n]+$")
# V10.2 M4.1: bare catalog-form path. After AP processes a source asset,
# the catalog indexes the COMPILED product (gem-relative, lowercased),
# e.g. Gem/Assets/Scripts/Hello.lua becomes "scripts/hello.luac" in
# the catalog. The LLM may know this product path (from V9.5 snapshot
# component_properties) and pass it directly. Detect by known asset
# extension at the end + lowercase + at least one path separator
# (no extension list = stays primitive string for SetComponentProperty).
_KNOWN_ASSET_EXTS = (
    "lua", "luac", "scriptevents", "scriptcanvas",
    "azmodel", "azmaterial", "fbx", "prefab",
    "png", "tif", "exr", "tga", "dds",
    "spawnable", "actor", "motion", "animgraph",
)
_RE_BARE_CATALOG_PATH = _re.compile(
    r"^[a-z0-9_][a-z0-9_/\\.\- ]*\.(?:" + "|".join(_KNOWN_ASSET_EXTS) + r")$"
)
_RE_VECTOR3 = _re.compile(
    r"^\(x=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"y=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"z=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)\)$"
)
_RE_QUATERNION = _re.compile(
    r"^\(x=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"y=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"z=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"w=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)\)$"
)
_RE_COLOR = _re.compile(
    r"^\(r=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"g=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"b=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?),"
    r"a=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)\)$"
)


def _coerce_value_for_set(az: Any, value: Any) -> Any:
    """V9.8: detect known string patterns and construct the matching
    azlmbr object so ``SetComponentProperty`` doesn't reject the value.

    Patterns (match exactly the V9.5 snapshot reader output):
      - ``{UUID}:N``       → ``azlmbr.asset.AssetId(uuid, sub_id)``
      - ``(x=..,y=..,z=..)``     → ``azlmbr.math.Vector3(x, y, z)``
      - ``(x=..,y=..,z=..,w=..)`` → ``azlmbr.math.Quaternion(x,y,z,w)``
      - ``(r=..,g=..,b=..,a=..)`` → ``azlmbr.math.Color(r, g, b, a)``

    Anything else (numeric, plain string, dict, list) passes through
    unchanged — those work today via direct AZStd::any marshalling.

    Defensive: any constructor failure (binding shape mismatch) falls
    back to the original value so the caller still gets the
    underlying SetComponentProperty error message instead of an opaque
    coercion failure here.
    """
    if not isinstance(value, str):
        return value

    m = _RE_ASSET.match(value)
    if m is not None:
        try:
            return _construct_asset_id(az, m.group(1), int(m.group(2)))
        except Exception:    # noqa: BLE001
            return value

    if _RE_ASSET_PATH.match(value) or _RE_BARE_CATALOG_PATH.match(value):
        try:
            return _resolve_asset_id_by_path(az, value)
        except Exception:    # noqa: BLE001
            return value

    m = _RE_QUATERNION.match(value)    # check before vec3 (has all of vec3's prefix)
    if m is not None:
        try:
            return _construct_quaternion(az, *(float(g) for g in m.groups()))
        except Exception:    # noqa: BLE001
            return value

    m = _RE_VECTOR3.match(value)
    if m is not None:
        try:
            return _construct_vector3(az, *(float(g) for g in m.groups()))
        except Exception:    # noqa: BLE001
            return value

    m = _RE_COLOR.match(value)
    if m is not None:
        try:
            return _construct_color(az, *(float(g) for g in m.groups()))
        except Exception:    # noqa: BLE001
            return value

    return value


def _construct_vector3(az: Any, x: float, y: float, z: float) -> Any:
    """V9.x already uses ``az.math.Vector3(x, y, z)`` for entity_create
    position, so this constructor is known good."""
    return az.math.Vector3(x, y, z)


def _construct_quaternion(az: Any, x: float, y: float, z: float, w: float) -> Any:
    """Constructor never live-tested before V9.8 M2 — may need binding
    fix. Fall back to identity-quaternion if Quaternion isn't exposed."""
    qcls = getattr(az.math, "Quaternion", None)
    if qcls is None:
        raise RuntimeError("azlmbr.math.Quaternion not exposed in this build")
    return qcls(x, y, z, w)


def _construct_color(az: Any, r: float, g: float, b: float, a: float) -> Any:
    """Constructor never live-tested before V9.8 M2."""
    ccls = getattr(az.math, "Color", None)
    if ccls is None:
        raise RuntimeError("azlmbr.math.Color not exposed in this build")
    return ccls(r, g, b, a)


def _resolve_asset_id_by_path(az: Any, asset_path: str) -> Any:
    """V10.2 M4: ``Assets/Scripts/Hello.lua`` → live AssetId via
    ``AssetCatalogRequestBus.GetAssetIdByPath``.

    Returns the AssetId object when the catalog has the path; raises
    on miss so the coercer's outer try/except falls back to the raw
    string (engine will then surface its own "asset not found" error
    instead of a silent NULL/invalid AssetId getting passed through).

    Path is normalized to forward-slash + lowercase (AP indexes that
    way). The default-uuid + autoRegister=False args mirror the V9.10
    E asset_lookup_probe step 2 form — known good shape.
    """
    asset_mod = getattr(az, "asset", None)
    if asset_mod is None:
        raise RuntimeError("azlmbr.asset module not exposed in this build")
    bus_cls = getattr(asset_mod, "AssetCatalogRequestBus", None)
    if bus_cls is None:
        raise RuntimeError(
            "azlmbr.asset.AssetCatalogRequestBus not exposed in this build"
        )

    normalized = asset_path.replace("\\", "/").lower()
    default_uuid = az.math.Uuid()

    # V10.2 M4.1: try the path as given, then a list of LLM-friendly
    # source->product extension swaps. AP compiles Lua sources to
    # bytecode (.lua -> .luac); the catalog only knows the product
    # path. Letting the LLM write the natural source form keeps the
    # prompt simple.
    candidates = [normalized]
    ext_swaps = (
        (".lua", ".luac"),
    )
    for src_ext, product_ext in ext_swaps:
        if normalized.endswith(src_ext):
            candidates.append(normalized[: -len(src_ext)] + product_ext)
            break

    last_aid = None
    for cand in candidates:
        aid = bus_cls(az.bus.Broadcast, "GetAssetIdByPath", cand, default_uuid, False)
        if aid is None:
            continue
        is_valid = False
        for fn_name in ("is_valid", "IsValid"):
            fn = getattr(aid, fn_name, None)
            if callable(fn):
                try:
                    is_valid = bool(fn())
                    break
                except Exception:    # noqa: BLE001
                    pass
        if is_valid:
            return aid
        last_aid = aid

    raise RuntimeError(
        f"asset path {normalized!r} not in catalog (tried: {candidates!r}; "
        f"AP scan pending? wrong scan-folder? syntax error in source file?)"
    )


def _construct_asset_id(az: Any, uuid_str: str, sub_id: int) -> Any:
    """Constructor never live-tested before V9.8 M2 — V9.7 prompt
    explicitly told the LLM not to try this. Likely needs binding
    discovery: signature could be ``AssetId(uuid_str, sub_id)`` OR
    ``AssetId.create_string(...)`` OR something else entirely."""
    asset_mod = getattr(az, "asset", None)
    if asset_mod is None:
        raise RuntimeError("azlmbr.asset module not exposed in this build")
    aid_cls = getattr(asset_mod, "AssetId", None)
    if aid_cls is None:
        raise RuntimeError("azlmbr.asset.AssetId not exposed in this build")
    # Try a few common constructor shapes — discovered empirically.
    try:
        return aid_cls(uuid_str, sub_id)
    except Exception:    # noqa: BLE001
        pass
    # Some bindings: from_string / create_string class method
    for fn_name in ("from_string", "create_string", "CreateString"):
        fn = getattr(aid_cls, fn_name, None)
        if callable(fn):
            try:
                return fn(f"{{{uuid_str}}}:{sub_id}")
            except Exception:    # noqa: BLE001
                continue
    raise RuntimeError(
        f"could not construct azlmbr.asset.AssetId from {uuid_str!r}:{sub_id} — "
        f"binding doesn't expose a known constructor (tried (uuid, sub_id) "
        f"+ from_string/create_string/CreateString)"
    )


def _set_property(comp_id: Any, path: str, value: Any) -> None:
    """Internal — used by both ``component_set_property`` and the
    ``properties`` shortcut on ``component_add``.

    V9.8: value goes through ``_coerce_value_for_set`` first so common
    complex-type shapes (Vector3 / Quaternion / Color / AssetId) get
    constructed into the right azlmbr object before C++ side rejects
    a raw string."""
    az = _azlmbr_shim.get()
    coerced = _coerce_value_for_set(az, value)
    outcome = az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "SetComponentProperty",
        comp_id,
        path,
        coerced,
    )
    if outcome is None or not outcome.IsSuccess():
        msg = outcome.GetError() if outcome is not None else "(no outcome)"
        # If we coerced something, mention it in the error so debugging
        # tells "what we constructed" + "what engine said".
        coercion_hint = (
            f" (coerced from string {value!r} to {type(coerced).__name__})"
            if coerced is not value else ""
        )
        raise RuntimeError(f"SetComponentProperty failed for {path!r}: {msg}{coercion_hint}")


@mcp_tool("component_get_properties", summary="Read every visible property on a component.")
def component_get_properties(args: dict) -> dict:
    az = _azlmbr_shim.get()
    raw = args["component_id"]
    handle = _resolve_comp_id(raw)
    paths = az.editor.EditorComponentAPIBus(
        az.bus.Broadcast,
        "BuildComponentPropertyList",
        handle,
    ) or []
    out: dict[str, Any] = {}
    for p in paths:
        outcome = az.editor.EditorComponentAPIBus(
            az.bus.Broadcast,
            "GetComponentProperty",
            handle,
            p,
        )
        if outcome is not None and outcome.IsSuccess():
            out[p] = outcome.GetValue()
    return {"component_id": str(raw), "properties": out}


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
