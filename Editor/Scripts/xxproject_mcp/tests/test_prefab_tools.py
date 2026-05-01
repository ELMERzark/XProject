"""Tests for prefab tools."""
from __future__ import annotations

import pytest

from xxproject_mcp.tools.prefab import (
    prefab_create_from_entities,
    prefab_delete_entities,
    prefab_instantiate,
)


def test_prefab_instantiate_returns_container_id(fake_azlmbr):
    out = prefab_instantiate({
        "file_path": "Prefabs/Wall.prefab",
        "parent_id": "100",
        "position": [10.0, 0.0, 5.0],
    })
    assert out["file_path"] == "Prefabs/Wall.prefab"
    assert isinstance(out["container_entity_id"], str)
    assert int(out["container_entity_id"]) > 0
    # The bus call we made:
    call = [c for c in fake_azlmbr.recorder.calls if c[1] == "InstantiatePrefab"][0]
    fp, parent, pos = call[2]
    assert fp == "Prefabs/Wall.prefab"
    assert int(parent) == 100
    assert (pos.x, pos.y, pos.z) == (10.0, 0.0, 5.0)


def test_prefab_instantiate_default_parent_and_position(fake_azlmbr):
    """No parent → invalid EntityId; no position → zero vector."""
    out = prefab_instantiate({"file_path": "Prefabs/Light.prefab"})
    call = [c for c in fake_azlmbr.recorder.calls if c[1] == "InstantiatePrefab"][0]
    _, parent, pos = call[2]
    assert parent.IsValid() is False
    assert (pos.x, pos.y, pos.z) == (0.0, 0.0, 0.0)


def test_prefab_instantiate_failed_outcome_raises(fake_azlmbr, monkeypatch):
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "InstantiatePrefab":
            class _Failed:
                def IsSuccess(self): return False
                def GetError(self): return "asset not found"
                def GetValue(self): return None
            return _Failed()
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    with pytest.raises(RuntimeError, match="asset not found"):
        prefab_instantiate({"file_path": "Prefabs/Bogus.prefab"})


def test_prefab_create_from_entities_passes_id_list(fake_azlmbr):
    out = prefab_create_from_entities({
        "file_path": "Prefabs/Cluster.prefab",
        "entity_ids": ["10", "20", "30"],
    })
    assert out["source_count"] == 3
    assert out["file_path"] == "Prefabs/Cluster.prefab"
    call = [c for c in fake_azlmbr.recorder.calls if c[1] == "CreatePrefabInMemory"][0]
    eid_list, fp = call[2]
    assert [int(e) for e in eid_list] == [10, 20, 30]
    assert fp == "Prefabs/Cluster.prefab"


def test_prefab_create_empty_list_rejected(fake_azlmbr):
    with pytest.raises(ValueError, match="non-empty list"):
        prefab_create_from_entities({"entity_ids": [], "file_path": "x"})


def test_prefab_delete_entities_passes_id_list(fake_azlmbr):
    out = prefab_delete_entities({"entity_ids": ["100", "200"]})
    assert out == {"deleted_count": 2}
    call = [c for c in fake_azlmbr.recorder.calls if c[1] == "DeleteEntitiesAndAllDescendantsInInstance"][0]
    eid_list = call[2][0]
    assert [int(e) for e in eid_list] == [100, 200]


def test_prefab_delete_failed_outcome_raises(fake_azlmbr, monkeypatch):
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "DeleteEntitiesAndAllDescendantsInInstance":
            class _Failed:
                def IsSuccess(self): return False
                def GetError(self): return "entities span multiple prefabs"
                def GetValue(self): return None
            return _Failed()
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    with pytest.raises(RuntimeError, match="span multiple prefabs"):
        prefab_delete_entities({"entity_ids": ["1", "2"]})
