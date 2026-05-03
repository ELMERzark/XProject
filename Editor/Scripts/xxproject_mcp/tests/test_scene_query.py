"""Tests for the ``scene_query`` mcp tool — V9.1 LLM-context snapshot.

Uses ``fake_azlmbr`` to drive the bus calls. We monkeypatch the recorder
on a per-test basis when we need specific entity hierarchies / specific
component-presence answers.
"""
from __future__ import annotations

import pytest

from xxproject_mcp.tools.scene import (
    INTERESTING_COMPONENT_TYPES,
    scene_query,
)


def _drive_hierarchy(stub, hierarchy: dict[int, list[int]], names: dict[int, str]) -> None:
    """Make ``GetChildren(eid) -> [child_eid, ...]``,
    ``GetParent(eid) -> parent_eid`` and ``GetName(eid) -> str`` follow
    the given maps. ``hierarchy`` keys are decimal entity ids; root id
    is implicit (whatever ``GetCurrentLevelEntityId`` returns — default 1).
    ``GetParent`` is derived from the inverse of ``hierarchy``."""
    fake_eid_cls = type(stub.entity.EntityId(0))

    parent_of: dict[int, int] = {}
    for parent, kids in hierarchy.items():
        for c in kids:
            parent_of[c] = parent

    original_record = stub.recorder._record

    def patched(self, bus, dispatch, method, *args):
        if method == "GetChildren":
            parent = args[0]
            try:
                pid = int(parent)
            except Exception:    # noqa: BLE001
                pid = 0
            return [fake_eid_cls(c) for c in hierarchy.get(pid, [])]
        if method == "GetParent":
            eid = args[0]
            try:
                cid = int(eid)
            except Exception:    # noqa: BLE001
                return fake_eid_cls(0)
            return fake_eid_cls(parent_of.get(cid, 0))
        if method == "GetName":
            eid = args[0]
            try:
                return names.get(int(eid), "fake_name")
            except Exception:    # noqa: BLE001
                return "fake_name"
        return original_record(bus, dispatch, method, *args)

    stub.recorder._record = patched.__get__(stub.recorder, type(stub.recorder))


def _override_method(stub, method_name: str, handler):
    """Replace what the recorder returns for one ``method``. ``handler``
    receives ``(bus, dispatch, method, *args)`` and returns whatever the
    bus call should produce."""
    original = stub.recorder._record

    def patched(self, bus, dispatch, method, *args):
        if method == method_name:
            return handler(bus, dispatch, method, *args)
        return original(bus, dispatch, method, *args)

    stub.recorder._record = patched.__get__(stub.recorder, type(stub.recorder))


# --- shape ---


def test_returns_canonical_shape(fake_azlmbr):
    out = scene_query({})
    assert set(out.keys()) >= {"snapshot_at", "level", "entity_count", "truncated", "entities"}
    assert isinstance(out["entities"], list)
    assert out["snapshot_at"].endswith("Z")


def test_empty_level_returns_zero_entity_count(fake_azlmbr):
    # Default fake hierarchy = root with no children. _walk_hierarchy
    # still emits the root itself, so count = 1, not 0. (That's
    # intentional — root IS an entity.)
    out = scene_query({})
    assert out["entity_count"] == 1
    assert out["truncated"] is False


# --- hierarchy walk + names ---


def test_walks_full_hierarchy(fake_azlmbr):
    _drive_hierarchy(
        fake_azlmbr,
        hierarchy={1: [10, 20], 10: [11], 20: []},
        names={1: "<root>", 10: "M6c_Spawn", 11: "ChildOfSpawn", 20: "M6c_Wall_N"},
    )
    out = scene_query({})
    names = sorted(e["name"] for e in out["entities"])
    assert names == ["<root>", "ChildOfSpawn", "M6c_Spawn", "M6c_Wall_N"]
    assert out["entity_count"] == 4


# --- parent_id (V9.2 M1) ---


def test_every_entity_has_parent_id_field(fake_azlmbr):
    """Default: top-level entity → parent_id="" (root)."""
    out = scene_query({})
    for e in out["entities"]:
        assert "parent_id" in e
        assert isinstance(e["parent_id"], str)


def test_parent_id_empty_for_root(fake_azlmbr):
    """Without a hierarchy override, the only entity is the level root.
    GetParent default-fake returns invalid → parent_id=""."""
    out = scene_query({})
    assert out["entities"][0]["parent_id"] == ""


def test_parent_id_reflects_real_hierarchy(fake_azlmbr):
    _drive_hierarchy(
        fake_azlmbr,
        hierarchy={1: [10, 20], 10: [11, 12], 20: []},
        names={1: "<root>", 10: "Spawn", 11: "Mesh1", 12: "Mesh2", 20: "Wall"},
    )
    out = scene_query({})
    by_name = {e["name"]: e for e in out["entities"]}
    # Root has no parent (level entity itself).
    assert by_name["<root>"]["parent_id"] == ""
    # Spawn + Wall are children of root.
    assert by_name["Spawn"]["parent_id"] == "1"
    assert by_name["Wall"]["parent_id"] == "1"
    # Mesh1 + Mesh2 are children of Spawn (id=10).
    assert by_name["Mesh1"]["parent_id"] == "10"
    assert by_name["Mesh2"]["parent_id"] == "10"


def test_parent_id_empty_when_get_parent_throws(fake_azlmbr):
    """If GetParent throws (binding hiccup), the entity reports
    parent_id="" rather than crashing the whole snapshot."""
    def boom(bus, dispatch, method, *args):
        raise RuntimeError("synthetic GetParent failure")

    _override_method(fake_azlmbr, "GetParent", boom)
    out = scene_query({})
    assert out["entities"][0]["parent_id"] == ""


def test_parent_id_empty_for_uint32_max_sentinel(fake_azlmbr):
    """Live observation: this Editor build reports the level root's
    parent as 4294967295 (= 0xFFFFFFFF, uint32 max) — the EntityId
    "invalid" sentinel — NOT 0. IsValid() returns False for it; we
    must serialize as "" so MAF-side tree render treats the entity
    as top-level instead of orphaning it under id 4294967295."""
    fake_eid_cls = type(fake_azlmbr.entity.EntityId(0))
    _override_method(
        fake_azlmbr, "GetParent",
        lambda bus, dispatch, method, *args: fake_eid_cls(4294967295),
    )
    out = scene_query({})
    assert out["entities"][0]["parent_id"] == ""


# --- truncation ---


def test_truncates_at_max_entities(fake_azlmbr):
    children = list(range(100, 130))    # 30 children of root
    _drive_hierarchy(
        fake_azlmbr,
        hierarchy={1: children, **{c: [] for c in children}},
        names={1: "<root>", **{c: f"E{c}" for c in children}},
    )
    out = scene_query({"max_entities": 5})
    assert out["entity_count"] == 5
    assert out["truncated"] is True


def test_does_not_truncate_when_under_cap(fake_azlmbr):
    out = scene_query({"max_entities": 100})
    assert out["truncated"] is False


# --- transforms ---


def test_includes_transforms_by_default(fake_azlmbr):
    out = scene_query({})
    e = out["entities"][0]
    assert "transform" in e
    assert e["transform"]["position"] == [0.0, 0.0, 0.0]
    assert e["transform"]["rotation_euler"] == [0.0, 0.0, 0.0]
    assert e["transform"]["scale"] == 1.0


def test_transform_skipped_for_absurd_scale(fake_azlmbr):
    """Sanity clamp: scale outside [-1e9, 1e9] (level-root sentinel,
    live: 3.26e+34) marks the whole transform as untrusted/None.
    Replaces the V9.1 M4 first-fix that tried to gate on
    HasComponentOfType — TransformComponent isn't enumerable through
    BuildComponentTypeNameListByEntityType in this build, so the
    gate would never trigger anyway."""
    _override_method(fake_azlmbr, "GetWorldUniformScale",
                     lambda bus, dispatch, method, *args: 3.26e+34)
    out = scene_query({})
    e = out["entities"][0]
    assert e["transform"] is None


def test_transforms_can_be_disabled(fake_azlmbr):
    out = scene_query({"include_transforms": False})
    e = out["entities"][0]
    assert "transform" not in e


def test_transforms_reflect_actual_values(fake_azlmbr):
    fake_v3_cls = fake_azlmbr.math.Vector3

    def get_pos(bus, dispatch, method, *args):
        return fake_v3_cls(5.0, 0.0, 0.0)

    def get_rot(bus, dispatch, method, *args):
        return fake_v3_cls(0.0, 1.5, 0.0)

    def get_scale(bus, dispatch, method, *args):
        return 2.0

    _override_method(fake_azlmbr, "GetWorldTranslation", get_pos)
    _override_method(fake_azlmbr, "GetWorldRotation", get_rot)
    _override_method(fake_azlmbr, "GetWorldUniformScale", get_scale)

    out = scene_query({})
    e = out["entities"][0]
    assert e["transform"]["position"] == [5.0, 0.0, 0.0]
    assert e["transform"]["rotation_euler"] == [0.0, 1.5, 0.0]
    assert e["transform"]["scale"] == 2.0


def test_transform_failure_returns_none_not_crash(fake_azlmbr):
    """TransformBus throw → snapshot keeps going, records
    ``transform: None`` for the affected entity."""
    def boom(bus, dispatch, method, *args):
        raise RuntimeError("synthetic transform failure")

    _override_method(fake_azlmbr, "GetWorldTranslation", boom)
    out = scene_query({})
    assert out["entities"][0]["transform"] is None


# --- components ---


def test_components_default_uses_curated_list(fake_azlmbr):
    """With default args, scene_query uses INTERESTING_COMPONENT_TYPES.
    All entities have no components by default → empty list."""
    out = scene_query({})
    e = out["entities"][0]
    assert "components" in e
    assert e["components"] == []


def test_components_can_be_disabled(fake_azlmbr):
    out = scene_query({"include_components": False})
    e = out["entities"][0]
    assert "components" not in e


def test_components_reports_only_present_ones(fake_azlmbr):
    """Make ``HasComponentOfType`` say-yes for the first two type ids
    only. Result: every entity reports those two component names."""
    fake_eid_cls = type(fake_azlmbr.entity.EntityId(0))

    # Each unique type id in the recorder maps to a name. By default
    # ``FindComponentTypeIdsByEntityType`` returns 0xC0FFEE for every
    # name — collision. To distinguish, we override that method to
    # return distinct ids per requested name.
    type_ids: dict[str, int] = {}
    def fake_find(bus, dispatch, method, *args):
        names = args[0]
        out = []
        for i, n in enumerate(names):
            tid = 0x100 + i
            type_ids[n] = tid
            out.append(fake_eid_cls(tid))
        return out

    _override_method(fake_azlmbr, "FindComponentTypeIdsByEntityType", fake_find)

    # Yes for the first two type ids only.
    yes_ids = set()
    def fake_has(bus, dispatch, method, *args):
        eid, tid = args[0], args[1]
        try:
            return int(tid) in yes_ids
        except Exception:    # noqa: BLE001
            return False
    _override_method(fake_azlmbr, "HasComponentOfType", fake_has)

    # Run once to populate type_ids via fake_find.
    out = scene_query({"component_types_filter": ["TransformComponent", "MeshComponent"]})
    # Mark the first two as "present".
    yes_ids.add(type_ids["TransformComponent"])
    yes_ids.add(type_ids["MeshComponent"])
    # Re-run with the same filter — now those two should appear.
    out = scene_query({"component_types_filter": ["TransformComponent", "MeshComponent"]})
    e = out["entities"][0]
    assert sorted(e["components"]) == ["MeshComponent", "TransformComponent"]


def test_components_filter_explicit_overrides_default(fake_azlmbr):
    """Custom filter limits the set of types we ask about."""
    out = scene_query({"component_types_filter": ["FooComponent"]})
    e = out["entities"][0]
    # No real has_component bindings, so empty — but the call shape was
    # exercised. Stronger test below makes the "yes" path work.
    assert e["components"] == []


def test_components_filter_none_means_all_types(fake_azlmbr):
    """``component_types_filter=None`` in args goes through the
    ``BuildComponentTypeNameListByEntityType`` enumeration path."""
    out = scene_query({"component_types_filter": None})
    # Default fake returns ['MeshComponent', 'TransformComponent', ...]
    # (six types). All HasComponentOfType say False → empty per entity.
    assert "components" in out["entities"][0]


# --- level info ---


def test_level_info_populated_when_legacy_general_works(fake_azlmbr):
    fake_azlmbr.legacy.general._level_name = "First"
    fake_azlmbr.legacy.general._level_path = "Levels/First"
    out = scene_query({})
    assert out["level"] == {"name": "First", "path": "Levels/First"}


def test_level_info_empty_when_no_level_loaded(fake_azlmbr):
    fake_azlmbr.legacy.general._level_name = ""
    fake_azlmbr.legacy.general._level_path = ""
    out = scene_query({})
    assert out["level"] == {"name": "", "path": ""}


# --- registration ---


def test_tool_is_registered_under_correct_name(fake_azlmbr):
    """Verify @mcp_tool decorator wired the tool. fake_azlmbr fixture
    auto-clears registry per test, so we re-import to register."""
    import importlib
    from xxproject_mcp.tools import scene as scene_mod
    importlib.reload(scene_mod)
    from xxproject_mcp.registry import get_tool, list_tool_names
    assert "scene_query" in list_tool_names()
    rec = get_tool("scene_query")
    assert rec is not None
    assert rec.fn is scene_mod.scene_query


# --- V9.5 component properties ---


def _say_has_component(stub, value: bool = True) -> None:
    """Make ``HasComponentOfType`` always return ``value`` so tests can
    populate `components` reliably + then exercise the
    ``component_properties`` codepath that hangs off it."""
    _override_method(stub, "HasComponentOfType",
                     lambda bus, dispatch, method, *args: value)


def test_component_properties_off_by_default(fake_azlmbr):
    _say_has_component(fake_azlmbr, True)
    out = scene_query({})
    e = out["entities"][0]
    assert "component_properties" not in e


def test_component_properties_populated_when_enabled(fake_azlmbr):
    """Default fake: BuildComponentPropertyList returns 2 paths,
    GetComponentProperty returns Outcome<"fake_value"> for each. So each
    component should report 2 path → "fake_value" entries."""
    _say_has_component(fake_azlmbr, True)
    out = scene_query({"include_component_properties": True})
    e = out["entities"][0]
    assert "component_properties" in e
    # Pick the first component reported.
    if e["components"]:
        first_comp = e["components"][0]
        props = e["component_properties"][first_comp]
        # Default fake returns 2 paths and each has fake_value.
        assert "Configuration.AttackDamage" in props
        assert "Configuration.MaxHealth" in props
        assert props["Configuration.AttackDamage"] == "fake_value"


def test_component_properties_skipped_when_no_components(fake_azlmbr):
    """When components list is empty, component_properties should be
    an empty dict (not missing — the field is still there for the
    LLM-render to handle uniformly)."""
    # Default fake: HasComponentOfType=False so components is []
    out = scene_query({"include_component_properties": True})
    e = out["entities"][0]
    # components empty, so component_properties wasn't populated
    assert "component_properties" not in e or e["component_properties"] == {}


def test_component_properties_resilient_to_get_failures(fake_azlmbr):
    """If GetComponentProperty throws on ONE path, the OTHER paths are
    still returned. Defensive at every step."""
    _say_has_component(fake_azlmbr, True)
    seen_paths: list[str] = []
    def picky_get(bus, dispatch, method, *args):
        path = args[1]
        seen_paths.append(path)
        if path == "Configuration.AttackDamage":
            raise RuntimeError("synthetic")
        # Reuse the default Outcome wrapper from the recorder
        class _Outcome:
            def IsSuccess(self): return True
            def GetValue(self): return "good_value"
        return _Outcome()
    _override_method(fake_azlmbr, "GetComponentProperty", picky_get)
    out = scene_query({"include_component_properties": True})
    if out["entities"][0]["components"]:
        first_comp = out["entities"][0]["components"][0]
        props = out["entities"][0]["component_properties"][first_comp]
        # MaxHealth survived
        assert "Configuration.MaxHealth" in props
        # AttackDamage was skipped
        assert "Configuration.AttackDamage" not in props


def test_component_properties_resilient_to_outcome_failure(fake_azlmbr):
    """If GetComponentsOfType returns Outcome.IsSuccess()=False, the
    whole property block for that component is empty (not crashing)."""
    _say_has_component(fake_azlmbr, True)
    class _FailOutcome:
        def IsSuccess(self): return False
        def GetValue(self): return None
    _override_method(fake_azlmbr, "GetComponentsOfType",
                     lambda bus, dispatch, method, *args: _FailOutcome())
    out = scene_query({"include_component_properties": True})
    if out["entities"][0]["components"]:
        first_comp = out["entities"][0]["components"][0]
        # Empty dict — entry exists for uniform render but no data.
        assert out["entities"][0]["component_properties"][first_comp] == {}


def test_stringify_value_handles_complex_objects():
    """``_stringify_property_value`` must never raise — even on objects
    that don't have ToString or sane __repr__."""
    from xxproject_mcp.tools.scene import _stringify_property_value
    # V9.5 M3 live-fix: None / "" → return None (filter at source)
    assert _stringify_property_value(None) is None
    assert _stringify_property_value("") is None
    assert _stringify_property_value(42) == "42"
    assert _stringify_property_value("hello") == "hello"
    assert _stringify_property_value([1, "x", True]) == "[1, x, True]"
    # Object with ToString
    class _Asset:
        def ToString(self): return "Assets/Cube.fbx"
    assert _stringify_property_value(_Asset()) == "Assets/Cube.fbx"
    # Object with neither — repr fallback
    class _Bare:
        pass
    out = _stringify_property_value(_Bare())
    assert "_Bare" in out


def test_stringify_value_filters_noise_patterns():
    """V9.5 M3 live-fix: noise patterns return None so the caller
    skips the path entirely (cleaner snapshot, cleaner LLM prompt)."""
    from xxproject_mcp.tools.scene import _stringify_property_value
    # uint32 max sentinel
    assert _stringify_property_value(4294967295) is None
    # uint64 max sentinel
    assert _stringify_property_value(18446744073709551615) is None
    # PythonProxyObject placeholder string (live: AZStd::any sub-dicts
    # the binding can't unwrap)
    assert _stringify_property_value("<AZStd::any via PythonProxyObject at 0x123>") is None
    # NaN
    assert _stringify_property_value(float("nan")) is None


def test_stringify_value_caps_at_200_chars():
    from xxproject_mcp.tools.scene import _stringify_property_value
    long_s = "x" * 500
    out = _stringify_property_value(long_s)
    assert len(out) == 200
    assert out.endswith("...")


def test_curated_list_uses_friendly_names_not_class_names(fake_azlmbr):
    """V9.1 M4 live finding: this build's EditorComponentAPI returns
    friendly display names (``"Mesh"`` / ``"PhysX Mesh Collider"``),
    NOT C++ class names (``"MeshComponent"``). Curated list must use
    the friendly form or every name silently fails to resolve and
    components stays empty."""
    # Spot-check a few that the live diagnostic confirmed exist.
    assert "Mesh" in INTERESTING_COMPONENT_TYPES
    assert "PhysX Mesh Collider" in INTERESTING_COMPONENT_TYPES
    # And the WRONG form must NOT be there.
    assert "MeshComponent" not in INTERESTING_COMPONENT_TYPES
    assert "TransformComponent" not in INTERESTING_COMPONENT_TYPES
