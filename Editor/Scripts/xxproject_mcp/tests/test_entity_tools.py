"""Tests for entity tools using the fake azlmbr stub.

These don't validate the actual O3DE bus contracts (only the live Editor
can do that). They validate the *tool surface*:

  - JSON wire shape (string ids, [x,y,z] vectors)
  - The right ``EditorEntityAPIBus`` / ``ToolsApplicationRequestBus``
    method names get called in the right order
  - Error paths (invalid id, missing args)

When the real Editor surfaces a different bus signature, the fake here
needs updating — that's the integration delta.
"""
from __future__ import annotations

from xxproject_mcp.tools.entity import (
    entity_create,
    entity_destroy,
    entity_find_by_name,
    entity_list,
    entity_set_parent,
    entity_set_transform,
)


def test_entity_create_returns_string_id(fake_azlmbr):
    """CreateEditorEntity is the canonical bus call on this O3DE build.
    No parent → no SetParent call (we only re-parent when the user
    explicitly asks)."""
    out = entity_create({"name": "Hero"})
    assert isinstance(out["entity_id"], str)
    assert int(out["entity_id"]) > 0
    assert out["name"] == "Hero"
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert methods[0] == "CreateEditorEntity"
    # Without parent_id, SetParent must NOT be called (clutter / safety).
    assert "SetParent" not in methods


def test_entity_create_with_parent_calls_set_parent(fake_azlmbr):
    out = entity_create({"name": "Child", "parent_id": "42"})
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert methods[0] == "CreateEditorEntity"
    assert "SetParent" in methods


def test_entity_create_with_position_calls_set_world_translation(fake_azlmbr):
    out = entity_create({"name": "Cube", "position": [1.0, 2.0, 3.0]})
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert "SetWorldTranslation" in methods
    # The Vector3 carried the right values.
    set_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetWorldTranslation"][0]
    vec = set_call[2][1]   # (eid, vec3)
    assert (vec.x, vec.y, vec.z) == (1.0, 2.0, 3.0)


def test_entity_destroy_passes_eid_to_destroy_call(fake_azlmbr):
    out = entity_destroy({"entity_id": "42"})
    assert out == {"entity_id": "42", "deleted": True}
    destroy_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "DestroyEditorEntity"][0]
    eid_arg = destroy_call[2][0]
    assert int(eid_arg) == 42


def test_entity_set_parent_passes_both_ids(fake_azlmbr):
    out = entity_set_parent({"entity_id": "10", "parent_id": "20"})
    assert out == {"entity_id": "10", "parent_id": "20"}
    set_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetParent"][0]
    eid_arg, parent_arg = set_call[2]
    assert int(eid_arg) == 10
    assert int(parent_arg) == 20


def test_entity_set_parent_with_empty_parent_detaches(fake_azlmbr):
    """Detach = parent set to invalid EntityId (engine convention)."""
    out = entity_set_parent({"entity_id": "10", "parent_id": ""})
    assert out["parent_id"] == ""
    set_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetParent"][0]
    parent_arg = set_call[2][1]
    assert parent_arg.IsValid() is False


def test_entity_set_transform_position_only(fake_azlmbr):
    out = entity_set_transform({"entity_id": "5", "position": [10, 20, 30]})
    assert out == {"entity_id": "5", "applied": True}
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert methods.count("SetWorldTranslation") == 1


def test_entity_find_by_name_filters_to_matching_names(fake_azlmbr):
    """The fake returns "fake_name" for every GetName, so a match query
    for "fake_name" should hit if any entities exist (none do in the fake)."""
    out = entity_find_by_name({"name": "fake_name"})
    assert out["name"] == "fake_name"
    assert out["entity_ids"] == []   # GetAllEntities returns [] in the fake


def test_entity_list_returns_count_and_list(fake_azlmbr):
    out = entity_list({})
    assert out == {"count": 0, "entities": []}


def test_vec3_wrong_length_raises(fake_azlmbr):
    """[x,y,z] is the only legal vector shape on the wire."""
    import pytest
    with pytest.raises(ValueError):
        entity_create({"name": "x", "position": [1, 2]})
