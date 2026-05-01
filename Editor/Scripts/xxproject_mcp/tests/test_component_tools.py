"""Tests for component tools using the fake azlmbr stub."""
from __future__ import annotations

import pytest

from xxproject_mcp.tools.component import (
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
