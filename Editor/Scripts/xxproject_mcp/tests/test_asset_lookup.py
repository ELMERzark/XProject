"""Tests for the V9.9 ``asset_lookup`` mcp tool."""
from __future__ import annotations

import pytest

from xxproject_mcp.tools.asset import (
    _COMMON_ASSET_TYPE_NAMES,
    _resolve_asset_type_name,
    asset_lookup,
)


def _override_method(stub, method_name, handler):
    """Replace what the recorder returns for one ``method``."""
    original = stub.recorder._record

    def patched(self, bus, dispatch, method, *args):
        if method == method_name:
            return handler(bus, dispatch, method, *args)
        return original(bus, dispatch, method, *args)

    stub.recorder._record = patched.__get__(stub.recorder, type(stub.recorder))


# --- input parsing ---


def test_asset_lookup_requires_asset_id_arg(fake_azlmbr):
    with pytest.raises(ValueError, match="'asset_id' is required"):
        asset_lookup({})


def test_asset_lookup_rejects_unparseable_asset_id(fake_azlmbr):
    with pytest.raises(ValueError, match="must be"):
        asset_lookup({"asset_id": "not-a-valid-format"})


def test_asset_lookup_accepts_braces_form(fake_azlmbr):
    out = asset_lookup({"asset_id": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:42"})
    assert out["asset_id"] == "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:42"


def test_asset_lookup_accepts_no_braces_form(fake_azlmbr):
    out = asset_lookup({"asset_id": "0CD745C0-6AA8-569A-A68A-73A3270986C4:42"})
    assert out["asset_id"] == "0CD745C0-6AA8-569A-A68A-73A3270986C4:42"


# --- happy path ---


def test_asset_lookup_default_returns_full_info(fake_azlmbr):
    """Default fake stub returns AssetInfo claiming this is a Model
    asset at fake/path/to/asset.azmodel with 12345 bytes."""
    out = asset_lookup({"asset_id": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:42"})
    assert out["exists"] is True
    assert out["relative_path"] == "fake/path/to/asset.azmodel"
    assert out["size_bytes"] == 12345
    # Default fake's assetType uuid matches "Model" via reverse lookup.
    assert out["asset_type_name"] == "Model"
    assert out["asset_type_uuid"] == "11111111-2222-3333-4444-555555555555"


def test_asset_lookup_calls_GetAssetInfoById(fake_azlmbr):
    asset_lookup({"asset_id": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:42"})
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert "GetAssetInfoById" in methods


# --- not-found path ---


def test_asset_lookup_returns_exists_false_when_invalid_id(fake_azlmbr):
    """When the catalog returns AssetInfo with invalid assetId, our
    tool reports ``exists=False`` + empty fields."""
    fake_eid_invalid = type("_FakeInvalidAssetId", (), {
        "is_valid": lambda self: False,
        "IsValid": lambda self: False,
        "ToString": lambda self: "{}:0",
    })()
    fake_info_miss = type("_FakeMissInfo", (), {})()
    fake_info_miss.assetId = fake_eid_invalid
    fake_info_miss.assetType = None
    fake_info_miss.relativePath = ""
    fake_info_miss.sizeBytes = 0
    _override_method(fake_azlmbr, "GetAssetInfoById",
                     lambda bus, dispatch, method, *args: fake_info_miss)
    out = asset_lookup({"asset_id": "{ffffffff-0000-0000-0000-000000000000}:99"})
    assert out["exists"] is False
    assert out["relative_path"] == ""
    assert out["size_bytes"] == 0


def test_asset_lookup_returns_exists_false_when_info_is_none(fake_azlmbr):
    """Some bindings might return None outright — handle it."""
    _override_method(fake_azlmbr, "GetAssetInfoById",
                     lambda bus, dispatch, method, *args: None)
    out = asset_lookup({"asset_id": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:42"})
    assert out["exists"] is False


# --- type name reverse-lookup ---


def test_resolve_asset_type_name_returns_unknown_for_unmatched(fake_azlmbr):
    """An assetType UUID that doesn't match any common-name lookup
    falls through to ``"unknown"``."""
    asset_type_obj = type("_StrangeUuid", (), {
        "ToString": lambda self: "{99999999-9999-9999-9999-999999999999}",
    })()
    name = _resolve_asset_type_name(fake_azlmbr, asset_type_obj)
    assert name == "unknown"


def test_resolve_asset_type_name_finds_model(fake_azlmbr):
    """Default fake: 'Model' display-name → uuid '{11111111-...}'.
    Our default GetAssetInfoById fake returns the same UUID for
    assetType, so the reverse-lookup finds 'Model'."""
    asset_type_obj = type("_FakeUuid", (), {
        "ToString": lambda self: "{11111111-2222-3333-4444-555555555555}",
    })()
    name = _resolve_asset_type_name(fake_azlmbr, asset_type_obj)
    assert name == "Model"


def test_resolve_asset_type_name_handles_none():
    name = _resolve_asset_type_name(None, None)
    assert name == "unknown"


# --- regression / surface checks ---


def test_common_type_names_includes_model_material_texture():
    """Make sure the curated list covers the asset types we expect to
    see most often in V9.x level_designer tasks."""
    for n in ("Model", "Material", "Texture", "Prefab", "Lua Script"):
        assert n in _COMMON_ASSET_TYPE_NAMES


def test_asset_lookup_handles_GetAssetInfoById_exception(fake_azlmbr):
    """If the bus call throws (binding shape mismatch), we re-raise as
    RuntimeError so the caller sees a clean error message."""
    def boom(bus, dispatch, method, *args):
        raise RuntimeError("binding crash")
    _override_method(fake_azlmbr, "GetAssetInfoById", boom)
    with pytest.raises(RuntimeError, match="GetAssetInfoById failed"):
        asset_lookup({"asset_id": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:42"})
