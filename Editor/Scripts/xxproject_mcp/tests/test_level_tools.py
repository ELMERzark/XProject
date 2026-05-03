"""Tests for level tools + entity_create's no-level error hint."""
from __future__ import annotations

import pytest

from xxproject_mcp.tools.entity import entity_create
from xxproject_mcp.tools.level import (
    level_create_new,
    level_info,
    level_open,
    level_save,
)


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


# --- level_open / save / create_new ---


def test_level_open_calls_no_prompt_variant(fake_azlmbr):
    out = level_open({"name": "TestLevel"})
    assert out == {"name": "TestLevel", "opened": True}
    assert fake_azlmbr.legacy.general._last_open == "TestLevel"


def test_level_save_returns_ok(fake_azlmbr):
    out = level_save({})
    assert out == {"saved": True}
    assert fake_azlmbr.legacy.general._last_save is True


def test_level_create_new_uses_no_prompt_variant_with_defaults(fake_azlmbr):
    out = level_create_new({"name": "FreshLevel"})
    assert out["name"] == "FreshLevel"
    assert out["status_code"] == 0
    assert out["ok"] is True
    template, name, res, unit, terrain_tex, terrain = fake_azlmbr.legacy.general._last_create
    assert template == "Empty"        # default
    assert name == "FreshLevel"
    assert res == 1024                # default
    assert unit == 1                  # default
    assert terrain_tex == 4096        # default (V10 fix: 6th binding arg)
    assert terrain is False           # default


def test_level_create_new_respects_overrides(fake_azlmbr):
    level_create_new({
        "name": "Big",
        "template": "Heightmap",
        "resolution": 4096,
        "unit_size": 2,
        "terrain_texture_size": 8192,
        "use_terrain": True,
    })
    template, name, res, unit, terrain_tex, terrain = fake_azlmbr.legacy.general._last_create
    assert template == "Heightmap"
    assert res == 4096
    assert unit == 2
    assert terrain_tex == 8192
    assert terrain is True


def test_level_create_new_nonzero_status_means_failure(fake_azlmbr, monkeypatch):
    """Engine returning non-zero status code → ok flag is False."""
    monkeypatch.setattr(
        fake_azlmbr.legacy.general,
        "create_level_no_prompt",
        classmethod(lambda cls, *a: 7),
    )
    out = level_create_new({"name": "FailLevel"})
    assert out["status_code"] == 7
    assert out["ok"] is False
