"""Tests for level tools + entity_create's no-level error hint."""
from __future__ import annotations

import pytest

from xxproject_mcp.tools.entity import entity_create
from xxproject_mcp.tools.level import level_info


def test_level_info_reports_no_level_when_unloaded(fake_azlmbr):
    fake_azlmbr.legacy.general._level_name = ""
    fake_azlmbr.legacy.general._level_path = ""
    out = level_info({})
    assert out["loaded"] is False
    assert out["name"] == ""
    assert out["via"] == "azlmbr.legacy.general"


def test_level_info_reports_loaded_level(fake_azlmbr):
    fake_azlmbr.legacy.general._level_name = "Test_Level"
    fake_azlmbr.legacy.general._level_path = "Levels/Test_Level/Test_Level.prefab"
    out = level_info({})
    assert out["loaded"] is True
    assert out["name"] == "Test_Level"
    assert out["path"].endswith(".prefab")


def test_entity_create_error_hints_no_level(fake_azlmbr, monkeypatch):
    """When CreateEditorEntity returns invalid id AND no level is loaded,
    the error message should explicitly point at the level requirement."""
    fake_azlmbr.legacy.general._level_name = ""
    # Force CreateEditorEntity to return invalid id (simulating "no context").
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "CreateNewEntity":
            return fake_azlmbr.entity.EntityId(0)   # invalid
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    with pytest.raises(RuntimeError, match="no level is currently loaded"):
        entity_create({"name": "Doomed"})


def test_entity_create_no_level_hint(fake_azlmbr, monkeypatch):
    """Same scenario but ensure the hint copy mentions the menu path."""
    fake_azlmbr.legacy.general._level_name = ""
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "CreateNewEntity":
            return fake_azlmbr.entity.EntityId(0)
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)
    with pytest.raises(RuntimeError, match="File . New Level"):
        entity_create({"name": "Doomed"})


def test_entity_create_error_includes_level_name_when_loaded(fake_azlmbr, monkeypatch):
    """If a level IS loaded but CreateNewEntity STILL fails, the error
    should mention the current level so we know the binding is the suspect."""
    fake_azlmbr.legacy.general._level_name = "MyLevel"
    real = fake_azlmbr.recorder._record
    def patched(bus, dispatch, method, *args):
        if method == "CreateNewEntity":
            return fake_azlmbr.entity.EntityId(0)
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    with pytest.raises(RuntimeError, match="current level: 'MyLevel'"):
        entity_create({"name": "Doomed"})
