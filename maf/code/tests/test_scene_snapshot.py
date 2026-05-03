"""Tests for the MAF-side ``scene_snapshot`` reader (V9.1 M3)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.tools.scene_snapshot import (
    SCENE_SNAPSHOT_FORMAT,
    SCENE_SNAPSHOT_RELATIVE_PATH,
    SCENE_SNAPSHOT_VERSION,
    default_snapshot_path,
    is_snapshot_stale,
    read_snapshot,
    summarize_for_prompt,
)


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _write_valid_snapshot(path: Path, **overrides) -> dict:
    """Drop a v1 snapshot at ``path``; returns the payload."""
    payload = {
        "version": SCENE_SNAPSHOT_VERSION,
        "snapshot_format": SCENE_SNAPSHOT_FORMAT,
        "written_at": "2026-05-03T08:00:00.000Z",
        "writer_pid": 1234,
        "ok": True,
        "error": None,
        "scene": {
            "snapshot_at": "2026-05-03T08:00:00.000Z",
            "level": {"name": "First", "path": "Levels/First"},
            "entity_count": 2,
            "truncated": False,
            "entities": [
                {
                    "entity_id": "10",
                    "parent_id": "",    # V9.2: top-level
                    "name": "M6c_Spawn",
                    "transform": {
                        "position": [0.0, 0.0, 0.0],
                        "rotation_euler": [0.0, 0.0, 0.0],
                        "scale": 1.0,
                    },
                    "components": ["TransformComponent", "MeshComponent"],
                },
                {
                    "entity_id": "20",
                    "parent_id": "",    # V9.2: top-level
                    "name": "M6c_Wall_N",
                    "transform": {
                        "position": [0.0, 5.0, 0.0],
                        "rotation_euler": [0.0, 0.0, 0.0],
                        "scale": 1.0,
                    },
                    "components": ["TransformComponent", "MeshComponent"],
                },
            ],
        },
    }
    payload.update(overrides)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return payload


# --- default_snapshot_path ---


def test_default_path_lives_under_user_log() -> None:
    p = default_snapshot_path()
    assert p.parts[-3:] == SCENE_SNAPSHOT_RELATIVE_PATH


def test_default_path_under_project_root() -> None:
    p = default_snapshot_path()
    assert p.parents[2] == _paths.PROJECT_ROOT


# --- read_snapshot ---


def test_read_returns_none_when_file_missing(tmp_path) -> None:
    assert read_snapshot(tmp_path / "nope.json") is None


def test_read_parses_valid_snapshot(tmp_path) -> None:
    target = tmp_path / "snap.json"
    _write_valid_snapshot(target)
    out = read_snapshot(target)
    assert out is not None
    assert out["version"] == SCENE_SNAPSHOT_VERSION
    assert out["scene"]["entity_count"] == 2


def test_read_returns_none_for_corrupt_json(tmp_path) -> None:
    target = tmp_path / "snap.json"
    target.write_text("not json {{", encoding="utf-8")
    assert read_snapshot(target) is None


def test_read_returns_none_for_non_dict_root(tmp_path) -> None:
    target = tmp_path / "snap.json"
    target.write_text("[]", encoding="utf-8")
    assert read_snapshot(target) is None


def test_read_returns_none_for_version_mismatch(tmp_path) -> None:
    target = tmp_path / "snap.json"
    _write_valid_snapshot(target, version=999)
    assert read_snapshot(target) is None


def test_read_returns_none_when_ok_false(tmp_path) -> None:
    target = tmp_path / "snap.json"
    _write_valid_snapshot(target, ok=False, error="scene_query failed", scene=None)
    assert read_snapshot(target) is None


# --- summarize_for_prompt ---


def test_summarize_renders_entities_one_per_line(tmp_path) -> None:
    target = tmp_path / "snap.json"
    payload = _write_valid_snapshot(target)
    text = summarize_for_prompt(payload)
    lines = text.splitlines()
    assert lines[0].startswith("# Scene snapshot")
    assert "First" in lines[0]
    assert "2 entities" in lines[0]
    body = "\n".join(lines[1:])
    assert "M6c_Spawn" in body
    assert "M6c_Wall_N" in body
    assert "id=10" in body
    assert "id=20" in body


def test_summarize_includes_position_and_components(tmp_path) -> None:
    target = tmp_path / "snap.json"
    payload = _write_valid_snapshot(target)
    text = summarize_for_prompt(payload)
    assert "pos=(0, 0, 0)" in text
    assert "pos=(0, 5, 0)" in text
    assert "TransformComponent" in text
    assert "MeshComponent" in text


def test_summarize_can_disable_transform(tmp_path) -> None:
    payload = _write_valid_snapshot(tmp_path / "snap.json")
    text = summarize_for_prompt(payload, include_transform=False)
    assert "pos=" not in text
    # Components still appear
    assert "MeshComponent" in text


def test_summarize_can_disable_components(tmp_path) -> None:
    payload = _write_valid_snapshot(tmp_path / "snap.json")
    text = summarize_for_prompt(payload, include_components=False)
    assert "MeshComponent" not in text


def test_summarize_truncates_at_max_entities(tmp_path) -> None:
    target = tmp_path / "snap.json"
    payload = _write_valid_snapshot(target)
    # Add 30 fake entities (all top-level so they show as flat siblings).
    for i in range(30):
        payload["scene"]["entities"].append({
            "entity_id": str(100 + i),
            "parent_id": "",
            "name": f"E{i}",
            "transform": {"position": [0, 0, 0], "rotation_euler": [0, 0, 0], "scale": 1.0},
            "components": [],
        })
    text = summarize_for_prompt(payload, max_entities=5)
    lines = text.splitlines()
    rendered_entities = [ln for ln in lines if "id=" in ln]
    assert len(rendered_entities) == 5
    assert any("more entities not shown" in ln for ln in lines)


def test_summarize_handles_no_entities(tmp_path) -> None:
    payload = _write_valid_snapshot(tmp_path / "snap.json", scene={
        "snapshot_at": "2026-05-03T08:00:00.000Z",
        "level": {"name": "Empty", "path": ""},
        "entity_count": 0,
        "truncated": False,
        "entities": [],
    })
    text = summarize_for_prompt(payload)
    assert "(no entities)" in text


def test_summarize_handles_missing_scene_block() -> None:
    text = summarize_for_prompt({"version": 1})
    assert text == ""


def test_summarize_marks_truncated(tmp_path) -> None:
    payload = _write_valid_snapshot(tmp_path / "snap.json")
    payload["scene"]["truncated"] = True
    text = summarize_for_prompt(payload)
    assert "TRUNCATED" in text


# --- V9.2 indented tree rendering ---


def _hier_snapshot(*entities) -> dict:
    """Build a snapshot payload around a flat list of (id, parent_id, name) tuples."""
    return {
        "version": SCENE_SNAPSHOT_VERSION,
        "snapshot_format": SCENE_SNAPSHOT_FORMAT,
        "written_at": "2026-05-03T08:00:00.000Z",
        "writer_pid": 1,
        "ok": True,
        "error": None,
        "scene": {
            "snapshot_at": "...",
            "level": {"name": "L", "path": ""},
            "entity_count": len(entities),
            "truncated": False,
            "entities": [
                {
                    "entity_id": eid,
                    "parent_id": pid,
                    "name": name,
                    "transform": {"position": [0, 0, 0], "rotation_euler": [0, 0, 0], "scale": 1.0},
                    "components": [],
                }
                for (eid, pid, name) in entities
            ],
        },
    }


def test_tree_renders_top_level_at_zero_indent(tmp_path) -> None:
    payload = _hier_snapshot(("10", "", "Top"))
    text = summarize_for_prompt(payload)
    body = [ln for ln in text.splitlines() if "id=" in ln]
    assert len(body) == 1
    assert body[0].startswith("Top (id=10)")    # no leading whitespace


def test_tree_indents_child_under_parent(tmp_path) -> None:
    payload = _hier_snapshot(
        ("10", "", "Spawn"),
        ("11", "10", "ChildOfSpawn"),
    )
    text = summarize_for_prompt(payload)
    body = [ln for ln in text.splitlines() if "id=" in ln]
    assert body[0].startswith("Spawn (id=10)")
    assert body[1].startswith("  ChildOfSpawn (id=11)")    # 2-space indent


def test_tree_indents_grandchildren_at_double_depth(tmp_path) -> None:
    payload = _hier_snapshot(
        ("10", "", "Root"),
        ("11", "10", "Child"),
        ("12", "11", "Grandchild"),
    )
    text = summarize_for_prompt(payload)
    body = [ln for ln in text.splitlines() if "id=" in ln]
    assert body[0].startswith("Root (id=10)")
    assert body[1].startswith("  Child (id=11)")
    assert body[2].startswith("    Grandchild (id=12)")


def test_tree_supports_multiple_top_levels(tmp_path) -> None:
    payload = _hier_snapshot(
        ("10", "", "TopA"),
        ("11", "10", "ChildA"),
        ("20", "", "TopB"),
        ("21", "20", "ChildB"),
    )
    text = summarize_for_prompt(payload)
    body = [ln for ln in text.splitlines() if "id=" in ln]
    assert body[0].startswith("TopA (id=10)")
    assert body[1].startswith("  ChildA (id=11)")
    assert body[2].startswith("TopB (id=20)")
    assert body[3].startswith("  ChildB (id=21)")


def test_tree_marks_orphans(tmp_path) -> None:
    """An entity whose parent_id points at someone NOT in the snapshot
    (truncation case) gets re-rooted with [orphan] marker."""
    payload = _hier_snapshot(
        ("10", "", "TopA"),
        ("99", "777", "Orphan"),    # parent 777 doesn't exist
    )
    text = summarize_for_prompt(payload)
    body = [ln for ln in text.splitlines() if "id=" in ln]
    assert body[0].startswith("TopA (id=10)")
    assert "[orphan]" in body[1]
    assert "Orphan (id=99)" in body[1]


def test_tree_indent_per_depth_overridable(tmp_path) -> None:
    payload = _hier_snapshot(
        ("10", "", "Top"),
        ("11", "10", "Child"),
    )
    text = summarize_for_prompt(payload, indent_per_depth="    ")    # 4 spaces
    body = [ln for ln in text.splitlines() if "id=" in ln]
    assert body[1].startswith("    Child (id=11)")


def test_tree_max_entities_counts_across_depths(tmp_path) -> None:
    """max_entities caps the TOTAL emitted nodes, not just top-levels."""
    payload = _hier_snapshot(
        ("10", "", "A"),    # depth 0
        ("11", "10", "B"),    # depth 1
        ("12", "11", "C"),    # depth 2
        ("13", "12", "D"),    # depth 3
        ("14", "13", "E"),    # depth 4
        ("20", "", "F"),    # never reached because cap=3
    )
    text = summarize_for_prompt(payload, max_entities=3)
    body = [ln for ln in text.splitlines() if "id=" in ln]
    assert len(body) == 3
    assert any("more entities not shown" in ln for ln in text.splitlines())


# --- V9.5 component property rendering ---


def _hier_snapshot_with_props(*entities) -> dict:
    """``entities`` = list of (id, parent_id, name, components, comp_props)
    tuples where ``comp_props`` is ``{comp_name: {path: value}}``."""
    return {
        "version": SCENE_SNAPSHOT_VERSION,
        "snapshot_format": SCENE_SNAPSHOT_FORMAT,
        "written_at": "2026-05-03T08:00:00.000Z",
        "writer_pid": 1,
        "ok": True,
        "error": None,
        "scene": {
            "snapshot_at": "...",
            "level": {"name": "L", "path": ""},
            "entity_count": len(entities),
            "truncated": False,
            "entities": [
                {
                    "entity_id": eid,
                    "parent_id": pid,
                    "name": name,
                    "transform": {"position": [0, 0, 0], "rotation_euler": [0, 0, 0], "scale": 1.0},
                    "components": comps,
                    "component_properties": props,
                }
                for (eid, pid, name, comps, props) in entities
            ],
        },
    }


def test_property_rendering_single_component(tmp_path) -> None:
    payload = _hier_snapshot_with_props(
        ("10", "", "Ground", ["Mesh"], {"Mesh": {"Mesh Asset": "Assets/Cube.fbx"}}),
    )
    text = summarize_for_prompt(payload)
    body = [ln for ln in text.splitlines() if ln.strip()]
    # Headline + 1 property line
    assert any('Mesh.Mesh Asset = "Assets/Cube.fbx"' in ln for ln in body)


def test_property_rendering_multiple_components_and_paths(tmp_path) -> None:
    payload = _hier_snapshot_with_props(
        ("10", "", "Ground", ["Mesh", "Material"],
         {"Mesh": {"Mesh Asset": "ground.fbx"},
          "Material": {"Default Material": "default.material"}}),
    )
    text = summarize_for_prompt(payload)
    assert "Mesh.Mesh Asset" in text
    assert "Material.Default Material" in text


def test_property_rendering_skips_empty_values(tmp_path) -> None:
    """Empty / None property values are noise — skip them."""
    payload = _hier_snapshot_with_props(
        ("10", "", "X", ["C"],
         {"C": {"Filled": "value", "Empty": "", "Null": None}}),
    )
    text = summarize_for_prompt(payload)
    assert "Filled" in text
    assert "Empty" not in text
    assert "Null" not in text


def test_property_rendering_indents_under_entity_at_correct_depth(tmp_path) -> None:
    """A child's property lines should be indented one level deeper than
    the child's own line (i.e. parent depth + child indent + property
    indent)."""
    payload = _hier_snapshot_with_props(
        ("1", "", "Parent", [], {}),
        ("2", "1", "Child", ["Mesh"], {"Mesh": {"path": "x"}}),
    )
    text = summarize_for_prompt(payload, indent_per_depth="  ")
    lines = text.splitlines()
    # Child line: "  Child (id=2)..."  (depth 1 = 2 spaces)
    # Property line: "    Mesh.path..."  (entity prefix + 2-space property indent)
    child_lines = [ln for ln in lines if "Child (id=2)" in ln]
    prop_lines = [ln for ln in lines if "Mesh.path" in ln]
    assert child_lines and prop_lines
    # Property line starts with at least 4 spaces (depth 1 = 2 + property indent 2).
    assert prop_lines[0].startswith("    Mesh.path")


def test_property_rendering_quotes_string_values(tmp_path) -> None:
    payload = _hier_snapshot_with_props(
        ("10", "", "X", ["C"], {"C": {"asset": "foo.fbx"}}),
    )
    text = summarize_for_prompt(payload)
    assert 'asset = "foo.fbx"' in text


def test_property_rendering_handles_int_float_bool(tmp_path) -> None:
    payload = _hier_snapshot_with_props(
        ("10", "", "X", ["C"],
         {"C": {"count": 42, "ratio": 1.5, "flag_t": True, "flag_f": False}}),
    )
    text = summarize_for_prompt(payload)
    assert "count = 42" in text
    assert "ratio = 1.5" in text
    assert "flag_t = true" in text
    assert "flag_f = false" in text


def test_property_rendering_silent_when_field_missing(tmp_path) -> None:
    """Snapshot without ``component_properties`` field (V9.4 and earlier)
    must render unchanged — the property-detail lines simply don't appear.
    Property lines always have the shape ``<comp>.<path> = ...`` so we
    check no line matches that."""
    payload = _hier_snapshot(("10", "", "X"))    # no comp_props field
    text = summarize_for_prompt(payload)
    # No line should have the property-detail shape "<word>.<word> = ".
    import re
    prop_pattern = re.compile(r"^\s+\w+\.\S+ = ")
    detail_lines = [ln for ln in text.splitlines() if prop_pattern.match(ln)]
    assert detail_lines == []


# --- is_snapshot_stale ---


def test_stale_returns_false_for_fresh_snapshot(tmp_path) -> None:
    payload = _write_valid_snapshot(tmp_path / "snap.json")
    now = datetime.now(timezone.utc)
    payload["written_at"] = now.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    assert is_snapshot_stale(payload) is False


def test_stale_returns_true_for_old_snapshot(tmp_path) -> None:
    payload = _write_valid_snapshot(tmp_path / "snap.json")
    old = datetime.now(timezone.utc) - timedelta(hours=2)
    payload["written_at"] = old.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    assert is_snapshot_stale(payload) is True


def test_stale_returns_true_for_missing_written_at() -> None:
    assert is_snapshot_stale({"version": 1}) is True


def test_stale_returns_true_for_unparseable_written_at() -> None:
    assert is_snapshot_stale({"written_at": "not a timestamp"}) is True


# --- sync invariants ---


def test_relative_path_matches_editor_side() -> None:
    """Both sides must hardcode the same path. Check the Editor-side
    constant by reading its source."""
    editor_pump = (
        Path(__file__).resolve().parents[3]
        / "Editor" / "Scripts" / "xxproject_mcp" / "maf_pump.py"
    )
    assert editor_pump.is_file()
    src = editor_pump.read_text(encoding="utf-8")
    assert SCENE_SNAPSHOT_RELATIVE_PATH[-1] in src, (
        f"Editor-side maf_pump.py doesn't reference "
        f"{SCENE_SNAPSHOT_RELATIVE_PATH[-1]!r} — MAF/Editor diverged"
    )


def test_format_string_matches_editor_side() -> None:
    editor_pump = (
        Path(__file__).resolve().parents[3]
        / "Editor" / "Scripts" / "xxproject_mcp" / "maf_pump.py"
    )
    src = editor_pump.read_text(encoding="utf-8")
    assert SCENE_SNAPSHOT_FORMAT in src
