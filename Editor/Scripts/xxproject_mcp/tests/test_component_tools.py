"""Tests for component tools using the fake azlmbr stub."""
from __future__ import annotations

import pytest

from xxproject_mcp.tools.component import (
    _comp_id_to_str,
    component_add,
    component_get_properties,
    component_list_types,
    component_remove,
    component_set_property,
)


def test_component_add_resolves_type_then_calls_add(fake_azlmbr):
    out = component_add({
        "entity_id": "42",
        "component_type": "MeshComponent",
    })
    assert out["type"] == "MeshComponent"
    assert isinstance(out["component_id"], str)
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    # Resolve type → add components.
    assert methods[0] == "FindComponentTypeIdsByEntityType"
    assert methods[1] == "AddComponentsOfType"


def test_component_add_with_properties_sets_each(fake_azlmbr):
    out = component_add({
        "entity_id": "42",
        "component_type": "CombatComponent",
        "properties": {
            "Configuration.AttackDamage": 25.0,
            "Configuration.MaxHealth": 100.0,
        },
    })
    assert out["type"] == "CombatComponent"
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    # Two property sets after add.
    assert methods.count("SetComponentProperty") == 2


def test_component_add_unknown_type_raises(fake_azlmbr, monkeypatch):
    """Patch the fake to return an invalid TypeId for any lookup."""
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "FindComponentTypeIdsByEntityType":
            return [fake_azlmbr.entity.EntityId(0)]   # invalid id
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    with pytest.raises(ValueError, match="unknown component type"):
        component_add({"entity_id": "42", "component_type": "DoesNotExist"})


def test_component_remove_passes_id(fake_azlmbr):
    out = component_remove({"component_id": "9999"})
    assert out == {"component_id": "9999", "removed": True}
    remove_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "RemoveComponents"][0]
    assert remove_call[2][0] == ["9999"]


def test_component_set_property_calls_underlying_setter(fake_azlmbr):
    out = component_set_property({
        "component_id": "1",
        "path": "Configuration.AttackDamage",
        "value": 99.5,
    })
    assert out == {"component_id": "1", "path": "Configuration.AttackDamage", "set": True}
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert methods == ["SetComponentProperty"]


def test_component_get_properties_walks_property_list(fake_azlmbr):
    out = component_get_properties({"component_id": "7"})
    assert out["component_id"] == "7"
    # Fake's BuildComponentPropertyList returns 2 paths; both come back.
    assert set(out["properties"].keys()) == {
        "Configuration.AttackDamage",
        "Configuration.MaxHealth",
    }


def test_component_list_types_returns_sorted_unique(fake_azlmbr):
    out = component_list_types({})
    assert out["count"] == 3
    assert out["type_names"] == sorted({"MeshComponent", "TransformComponent", "CombatComponent"})


def test_set_property_failure_surfaces_error(fake_azlmbr, monkeypatch):
    """Engine returns failed Outcome → tool raises with the error."""
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "SetComponentProperty":
            class _Failed:
                def IsSuccess(self): return False
                def GetError(self): return "engine said no"
                def GetValue(self): return None
            return _Failed()
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    with pytest.raises(RuntimeError, match="engine said no"):
        component_set_property({"component_id": "1", "path": "x", "value": 0})


# --- V9.8 type-aware coercion ---


def _last_set_value(stub):
    """Grab the value passed in the most recent SetComponentProperty call."""
    for bus, method, args in reversed(stub.recorder.calls):
        if method == "SetComponentProperty":
            # args = (comp_id, path, value)
            return args[2]
    raise AssertionError("no SetComponentProperty call recorded")


def test_coerce_passthrough_for_primitives(fake_azlmbr):
    """V9.7 path: primitives go straight through (no string-pattern match)."""
    component_set_property({"component_id": "1", "path": "x", "value": 50.0})
    assert _last_set_value(fake_azlmbr) == 50.0
    component_set_property({"component_id": "1", "path": "x", "value": 7})
    assert _last_set_value(fake_azlmbr) == 7
    component_set_property({"component_id": "1", "path": "x", "value": True})
    assert _last_set_value(fake_azlmbr) is True


def test_coerce_passthrough_for_plain_string(fake_azlmbr):
    """A plain string that doesn't match any complex pattern stays a string."""
    component_set_property({"component_id": "1", "path": "x", "value": "some/path/file.txt"})
    assert _last_set_value(fake_azlmbr) == "some/path/file.txt"


def test_coerce_vector3_string_to_azlmbr_vector3(fake_azlmbr):
    """V9.5-snapshot-shape ``(x=2,y=4,z=6)`` should arrive at the bus as
    a real azlmbr.math.Vector3 (the fake's _Vector3)."""
    component_set_property({
        "component_id": "1", "path": "Box Dimensions",
        "value": "(x=2.0,y=4.0,z=6.0)",
    })
    v = _last_set_value(fake_azlmbr)
    assert hasattr(v, "x") and hasattr(v, "y") and hasattr(v, "z")
    assert (v.x, v.y, v.z) == (2.0, 4.0, 6.0)


def test_coerce_quaternion_string(fake_azlmbr):
    component_set_property({
        "component_id": "1", "path": "Rotation",
        "value": "(x=0.0,y=0.0,z=0.707,w=0.707)",
    })
    q = _last_set_value(fake_azlmbr)
    assert hasattr(q, "w")
    assert (q.x, q.y, q.z, q.w) == (0.0, 0.0, 0.707, 0.707)


def test_coerce_color_string(fake_azlmbr):
    component_set_property({
        "component_id": "1", "path": "Light Color",
        "value": "(r=1.0,g=0.0,b=0.0,a=1.0)",
    })
    c = _last_set_value(fake_azlmbr)
    assert hasattr(c, "r")
    assert (c.r, c.g, c.b, c.a) == (1.0, 0.0, 0.0, 1.0)


def test_coerce_asset_id_string(fake_azlmbr):
    component_set_property({
        "component_id": "1", "path": "Mesh Asset",
        "value": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:10904372",
    })
    a = _last_set_value(fake_azlmbr)
    assert hasattr(a, "uuid")
    assert a.uuid == "0CD745C0-6AA8-569A-A68A-73A3270986C4"
    assert a.sub_id == 10904372


def test_coerce_quaternion_pattern_takes_precedence_over_vector3(fake_azlmbr):
    """Vector3 pattern is a prefix of Quaternion pattern; the longer
    (4-component) match must win or we'd lose the w component."""
    component_set_property({
        "component_id": "1", "path": "Q",
        "value": "(x=1.0,y=2.0,z=3.0,w=4.0)",
    })
    v = _last_set_value(fake_azlmbr)
    # Should be quaternion (has .w), not vec3 (silent w drop).
    assert hasattr(v, "w") and v.w == 4.0


def test_coerce_negative_and_scientific_floats(fake_azlmbr):
    """Snapshot reader emits floats like ``-0.5000000`` and small ones in
    scientific notation. Pattern must accept both."""
    component_set_property({
        "component_id": "1", "path": "Offset",
        "value": "(x=-0.5,y=0.0,z=1.5e-3)",
    })
    v = _last_set_value(fake_azlmbr)
    assert (v.x, v.y, v.z) == (-0.5, 0.0, 0.0015)


def test_coerce_falls_back_to_string_when_construction_fails(fake_azlmbr, monkeypatch):
    """If azlmbr.math.Vector3 isn't exposed (or constructor throws), the
    coercer returns the original string so the engine's own error
    surfaces instead of an opaque coercion failure."""
    # Replace Vector3 with a constructor that always raises.
    class _BoomVec3:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("synthetic constructor crash")
    monkeypatch.setattr(fake_azlmbr.math, "Vector3", _BoomVec3)
    # Should not raise at coercion time — the value stays a string.
    component_set_property({
        "component_id": "1", "path": "x",
        "value": "(x=1.0,y=2.0,z=3.0)",
    })
    v = _last_set_value(fake_azlmbr)
    assert v == "(x=1.0,y=2.0,z=3.0)"


def test_component_add_with_complex_property_uses_coerced_value(fake_azlmbr):
    """End-to-end via component_add: properties dict containing a Vec3
    string should get coerced before the SetComponentProperty bus call."""
    component_add({
        "entity_id": "42",
        "component_type": "PhysX Primitive Collider",
        "properties": {"Box Dimensions": "(x=2.0,y=2.0,z=2.0)"},
    })
    v = _last_set_value(fake_azlmbr)
    assert hasattr(v, "x")
    assert (v.x, v.y, v.z) == (2.0, 2.0, 2.0)


# --- V9.10 A: pretty render for EntityComponentIdPair ---


def test_comp_id_str_none_is_empty():
    assert _comp_id_to_str(None) == ""


def test_comp_id_str_int_passthrough():
    """Plain int handle (older builds) renders as decimal."""
    assert _comp_id_to_str(42) == "42"


def test_comp_id_str_uses_to_string_when_callable():
    class _Pair:
        def ToString(self):
            return "[7]"
    assert _comp_id_to_str(_Pair()) == "7"


def test_comp_id_str_extracts_eid_cid_via_getters():
    """EntityComponentIdPair-shaped object with GetEntityId/GetComponentId."""
    class _Pair:
        def GetEntityId(self):
            return 1234
        def GetComponentId(self):
            return 5678
    assert _comp_id_to_str(_Pair()) == "eid=1234:cid=5678"


def test_comp_id_str_extracts_eid_cid_via_fields():
    """Fallback to direct attributes if no getter methods."""
    class _Pair:
        entityId = 11
        componentId = 22
    assert _comp_id_to_str(_Pair()) == "eid=11:cid=22"


def test_comp_id_str_clean_class_name_when_no_extractor_works():
    """The live V9.7 failure mode: pair has no int(), no ToString, no
    GetEntityId — instead of leaking ``<EntityComponentIdPair via
    PythonProxyObject at 0x...>`` (with address), render
    ``<EntityComponentIdPair>``."""
    class EntityComponentIdPair:
        pass
    out = _comp_id_to_str(EntityComponentIdPair())
    assert out == "<EntityComponentIdPair>"
    assert "0x" not in out
    assert "PythonProxyObject" not in out


def test_comp_id_str_extractor_swallows_getter_exceptions():
    """If GetEntityId throws, fall through to the next strategy rather
    than crashing the whole render."""
    class _Pair:
        def GetEntityId(self):
            raise RuntimeError("boom")
    # No fields, no working getter → clean class name.
    assert _comp_id_to_str(_Pair()) == "<_Pair>"


# --- V10.2 M4: asset-path coercion ---


def test_coerce_asset_path_resolves_via_catalog(fake_azlmbr):
    """``Assets/Scripts/Hello.lua`` → AssetCatalogRequestBus.GetAssetIdByPath
    is called, the resulting AssetId object is what reaches SetComponentProperty."""
    component_set_property({
        "component_id": "1",
        "path": "Script",
        "value": "Assets/Scripts/Hello.lua",
    })
    # GetAssetIdByPath should be in the recorder.
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert "GetAssetIdByPath" in methods
    # The path arg should be normalized lower + forward-slash.
    get_path_call = next(c for c in fake_azlmbr.recorder.calls if c[1] == "GetAssetIdByPath")
    assert get_path_call[2][0] == "assets/scripts/hello.lua"
    # The value reaching SetComponentProperty should be the AssetId object,
    # NOT the original string.
    v = _last_set_value(fake_azlmbr)
    assert not isinstance(v, str), f"expected AssetId object, got string {v!r}"
    # Stub returns _FakeAssetId with is_valid()=True.
    assert hasattr(v, "is_valid") and v.is_valid()


def test_coerce_asset_path_normalizes_backslash_and_case(fake_azlmbr):
    """Windows-shape ``Assets\\Scripts\\Hello.LUA`` should normalize
    the same as the forward-slash form before catalog lookup."""
    component_set_property({
        "component_id": "1",
        "path": "Script",
        "value": r"Assets\Scripts\Hello.LUA",
    })
    get_path_call = next(c for c in fake_azlmbr.recorder.calls if c[1] == "GetAssetIdByPath")
    assert get_path_call[2][0] == "assets/scripts/hello.lua"


def test_coerce_asset_path_invalid_aid_falls_back_to_string(fake_azlmbr, monkeypatch):
    """If GetAssetIdByPath returns an invalid AssetId (catalog miss /
    AP scan pending), the coercer's outer try/except falls back to the
    raw string so the engine surfaces "asset not found" itself."""
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "GetAssetIdByPath":
            return type("_BadAid", (), {
                "is_valid": lambda self: False,
                "ToString": lambda self: "{0}:0",
            })()
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    component_set_property({
        "component_id": "1",
        "path": "Script",
        "value": "Assets/Scripts/Missing.lua",
    })
    # The fallback means the original string reaches SetComponentProperty.
    v = _last_set_value(fake_azlmbr)
    assert v == "Assets/Scripts/Missing.lua"


def test_coerce_non_assets_path_passes_through_unchanged(fake_azlmbr):
    """Strings that don't look like catalog paths (no asset extension,
    or uppercase, or non-path-shape) should NOT trigger catalog lookup.

    V10.2 M4.1 broadened catalog detection to include bare-form paths
    with known asset extensions (e.g. "scripts/foo.lua"), so paths
    like "a/b/c.lua" DO now trigger -- that's intentional. The cases
    below specifically exercise non-catalog values."""
    for path_value in (
        "Gem/Source/Foo.h",          # uppercase + non-asset extension
        "/tmp/scratch.txt",          # non-asset extension
        "Gem/Foo.cpp",               # uppercase + non-asset extension
    ):
        # Wipe the recorder between cases so we can assert "no GetAssetIdByPath".
        fake_azlmbr.recorder.calls.clear()
        component_set_property({
            "component_id": "1", "path": "x", "value": path_value,
        })
        methods = [c[1] for c in fake_azlmbr.recorder.calls]
        assert "GetAssetIdByPath" not in methods, (
            f"non-catalog path {path_value!r} should not trigger catalog lookup")
        # And the raw string passes through to SetComponentProperty.
        v = _last_set_value(fake_azlmbr)
        assert v == path_value


def test_coerce_asset_path_does_not_collide_with_uuid_form(fake_azlmbr):
    """``{UUID}:N`` form must still take the V9.8 _construct_asset_id
    branch (NOT the V10.2 catalog-lookup branch)."""
    component_set_property({
        "component_id": "1", "path": "Mesh Asset",
        "value": "{0CD745C0-6AA8-569A-A68A-73A3270986C4}:0",
    })
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    # V10.2 path must NOT trigger.
    assert "GetAssetIdByPath" not in methods
    # The V9.8 path constructed an AssetId without a catalog call.
    v = _last_set_value(fake_azlmbr)
    assert hasattr(v, "uuid") and v.uuid == "0CD745C0-6AA8-569A-A68A-73A3270986C4"


# --- V10.2 M4.1: bare catalog-form path coercion ---


def test_coerce_bare_catalog_path_lua_swaps_to_luac(fake_azlmbr):
    """LLM-friendly: passing 'scripts/hello.lua' should trigger a
    catalog lookup that auto-swaps the .lua extension to .luac
    (the AP-compiled product form). LLM doesn't need to know AP
    bytecode-compiles Lua sources."""
    component_set_property({
        "component_id": "1",
        "path": "Script",
        "value": "scripts/hello.lua",
    })
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert "GetAssetIdByPath" in methods
    # Either source or product form should be tried; the conftest stub
    # returns valid for any path so the FIRST candidate wins.
    paths_tried = [c[2][0] for c in fake_azlmbr.recorder.calls if c[1] == "GetAssetIdByPath"]
    assert "scripts/hello.lua" in paths_tried


def test_coerce_bare_catalog_path_luac_passes_through(fake_azlmbr):
    """Direct .luac form (V9.5 snapshot's natural rendering) should
    also trigger the catalog branch."""
    component_set_property({
        "component_id": "1",
        "path": "Script",
        "value": "scripts/hello.luac",
    })
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert "GetAssetIdByPath" in methods
    paths_tried = [c[2][0] for c in fake_azlmbr.recorder.calls if c[1] == "GetAssetIdByPath"]
    assert "scripts/hello.luac" in paths_tried


def test_coerce_bare_catalog_known_extensions(fake_azlmbr):
    """Other known asset extensions (.azmodel / .azmaterial / .prefab)
    also count as catalog-form paths."""
    for value in (
        "objects/cube.azmodel",
        "materials/red.azmaterial",
        "prefabs/spawner.prefab",
    ):
        fake_azlmbr.recorder.calls.clear()
        component_set_property({
            "component_id": "1", "path": "Mesh Asset", "value": value,
        })
        methods = [c[1] for c in fake_azlmbr.recorder.calls]
        assert "GetAssetIdByPath" in methods, (
            f"{value!r} should have triggered catalog lookup")


def test_coerce_bare_catalog_unknown_extension_passes_through(fake_azlmbr):
    """Strings that look like paths but end in a non-asset extension
    (.json / .txt / .h) should NOT trigger catalog lookup."""
    for value in (
        "config/settings.json",
        "notes/readme.txt",
        "include/Foo.h",
    ):
        fake_azlmbr.recorder.calls.clear()
        component_set_property({
            "component_id": "1", "path": "x", "value": value,
        })
        methods = [c[1] for c in fake_azlmbr.recorder.calls]
        assert "GetAssetIdByPath" not in methods, (
            f"{value!r} should not trigger catalog lookup")
        # The raw string passes through to SetComponentProperty.
        v = _last_set_value(fake_azlmbr)
        assert v == value
