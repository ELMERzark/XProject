"""Asset catalog lookup — given an AssetId string, return path / type
name / size. Lets MAF specialists verify "is this UUID actually a Mesh
asset?" before referencing it in a component_add property dict (V9.5
snapshot reads can include the UUID, V9.8 coercion accepts it for
SetComponentProperty, but neither validates the type matches what the
property expects).

API verified against
``Code/Framework/AzCore/AzCore/Asset/AssetManagerComponent.cpp:192-200``:
``AssetCatalogRequestBus`` exposes ``GetAssetInfoById`` /
``GetAssetPathById`` / ``GetAssetIdByPath`` /
``GetAssetTypeByDisplayName`` to Python under module ``azlmbr.asset``.
``AssetInfo`` returned from ``GetAssetInfoById`` has read-only
properties ``assetId`` / ``assetType`` (UUID) / ``sizeBytes`` /
``relativePath``.

Limitation (per engine): there's NO Python-side
``assetType-UUID → display name`` mapping. We reverse-lookup by
trying common display names (``"Model"`` / ``"Material"`` / ...)
via ``GetAssetTypeByDisplayName`` and comparing UUIDs. Names not in
the curated list come back as ``"unknown"``.
"""
from __future__ import annotations

import re as _re
from typing import Any

from .. import _azlmbr_shim
from ..registry import mcp_tool


# Same UUID:sub_id pattern V9.8 component coercer uses, slightly looser
# (allows missing braces and whitespace) since LLM might paste either form.
_RE_ASSET_ID = _re.compile(r"^\{?([0-9A-Fa-f-]+)\}?:(\d+)$")


# Common asset type display names tried in reverse-lookup. Order doesn't
# matter (we compare UUIDs). Names absent from this list come back as
# ``"unknown"`` even though their assetType UUID is present in the info.
_COMMON_ASSET_TYPE_NAMES = (
    "Model",
    "Material",
    "Texture",
    "Image",
    "Mesh",
    "Audio",
    "Sound Bank",
    "Animation Graph",
    "Actor",
    "Motion",
    "Prefab",
    "Procedural Prefab",
    "Spawnable",
    "Script",
    "Lua Script",
    "Script Canvas",
    "Font",
    "Shader",
    "Render Pipeline",
    "MaterialType",
)


def _eid_is_valid_lc(obj: Any) -> bool:
    """AssetId / Uuid validity probe — like _eid_is_valid in entity.py
    but also tries the lowercase ``is_valid`` form the engine uses on
    these types (vs PascalCase ``IsValid`` for EntityId)."""
    if obj is None:
        return False
    for fn_name in ("is_valid", "IsValid"):
        fn = getattr(obj, fn_name, None)
        if callable(fn):
            try:
                return bool(fn())
            except Exception:    # noqa: BLE001
                pass
    try:
        return bool(obj)
    except Exception:    # noqa: BLE001
        return True


def _stringify_uuid(obj: Any) -> str:
    """AZ::Uuid → string. Tries ToString → str() → empty."""
    if obj is None:
        return ""
    for fn_name in ("ToString", "to_string"):
        fn = getattr(obj, fn_name, None)
        if callable(fn):
            try:
                return str(fn()).strip("{}")
            except Exception:    # noqa: BLE001
                continue
    try:
        return str(obj).strip("{}")
    except Exception:    # noqa: BLE001
        return ""


def _resolve_asset_type_name(az: Any, asset_type_obj: Any) -> str:
    """Reverse-lookup AssetType UUID → human display name by walking
    ``_COMMON_ASSET_TYPE_NAMES`` and comparing each via
    ``GetAssetTypeByDisplayName``. Returns ``"unknown"`` if no match."""
    if asset_type_obj is None:
        return "unknown"
    target_uuid = _stringify_uuid(asset_type_obj)
    if not target_uuid:
        return "unknown"

    for name in _COMMON_ASSET_TYPE_NAMES:
        try:
            type_for_name = az.asset.AssetCatalogRequestBus(
                az.bus.Broadcast, "GetAssetTypeByDisplayName", name,
            )
        except Exception:    # noqa: BLE001
            continue
        if type_for_name is None:
            continue
        candidate_uuid = _stringify_uuid(type_for_name)
        if candidate_uuid and candidate_uuid == target_uuid:
            return name
    return "unknown"


@mcp_tool(
    "asset_lookup",
    summary="Look up asset path / type / size by AssetId UUID:sub_id string.",
)
def asset_lookup(args: dict) -> dict:
    """args: ``{"asset_id": "{UUID}:N"}`` (V9.5 snapshot stringification
    or V9.8 component property write format both work).

    Returns:
      ``{"asset_id": str, "exists": bool, "relative_path": str,
        "asset_type_uuid": str, "asset_type_name": str, "size_bytes": int}``

    Use cases (V9.9 polish):
      - LLM grabs a UUID from snapshot.component_properties, wants to
        verify it's a Mesh asset before assigning to a Mesh component
      - Sanity-check an asset reference before forwarding to
        component_add (avoid silent type mismatches)
      - Diagnose "asset not found" cases from build artifacts
    """
    az = _azlmbr_shim.get()

    asset_id_str = str(args.get("asset_id", "")).strip()
    if not asset_id_str:
        raise ValueError("'asset_id' is required (e.g. '{UUID}:N')")

    m = _RE_ASSET_ID.match(asset_id_str)
    if m is None:
        raise ValueError(
            f"'asset_id' must be {{UUID}}:N or UUID:N format, got {asset_id_str!r}"
        )
    uuid_str = m.group(1)
    sub_id = int(m.group(2))

    # Construct AssetId via the same path V9.8 coercer used (known good).
    try:
        asset_id_obj = az.asset.AssetId(uuid_str, sub_id)
    except Exception as exc:    # noqa: BLE001
        raise RuntimeError(
            f"could not construct azlmbr.asset.AssetId({uuid_str!r}, {sub_id}): {exc}"
        )

    # Query the catalog.
    try:
        info = az.asset.AssetCatalogRequestBus(
            az.bus.Broadcast, "GetAssetInfoById", asset_id_obj,
        )
    except Exception as exc:    # noqa: BLE001
        raise RuntimeError(
            f"AssetCatalogRequestBus.GetAssetInfoById failed: {exc}"
        )

    # Engine returns AssetInfo() with empty fields on miss — check
    # asset_id validity to distinguish.
    info_id = getattr(info, "assetId", None) if info is not None else None
    if not _eid_is_valid_lc(info_id):
        return {
            "asset_id": asset_id_str,
            "exists": False,
            "relative_path": "",
            "asset_type_uuid": "",
            "asset_type_name": "unknown",
            "size_bytes": 0,
        }

    asset_type_obj = getattr(info, "assetType", None)
    asset_type_uuid = _stringify_uuid(asset_type_obj)
    asset_type_name = _resolve_asset_type_name(az, asset_type_obj)
    relative_path = ""
    rp_attr = getattr(info, "relativePath", None)
    if rp_attr is not None:
        try:
            relative_path = str(rp_attr)
        except Exception:    # noqa: BLE001
            pass
    size_bytes = 0
    sb_attr = getattr(info, "sizeBytes", None)
    if sb_attr is not None:
        try:
            size_bytes = int(sb_attr)
        except (TypeError, ValueError):
            pass

    return {
        "asset_id": asset_id_str,
        "exists": True,
        "relative_path": relative_path,
        "asset_type_uuid": asset_type_uuid,
        "asset_type_name": asset_type_name,
        "size_bytes": size_bytes,
    }
