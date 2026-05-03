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


# --- V9.10 B: per-component property truncation ---


def test_property_truncation_below_cap_renders_all() -> None:
    """Component with property count <= cap renders every property
    (no truncation line)."""
    props = {f"P{i}": f"v{i}" for i in range(5)}
    payload = _hier_snapshot_with_props(("10", "", "X", ["C"], {"C": props}))
    text = summarize_for_prompt(payload, max_props_per_component=12)
    for i in range(5):
        assert f'C.P{i} = "v{i}"' in text
    assert "truncated" not in text


def test_property_truncation_above_cap_keeps_first_n_and_emits_ellipsis() -> None:
    """20 properties with cap=10 → render first 9 + 1 ellipsis line."""
    props = {f"P{i:02d}": f"v{i}" for i in range(20)}
    payload = _hier_snapshot_with_props(("10", "", "X", ["C"], {"C": props}))
    text = summarize_for_prompt(payload, max_props_per_component=10)
    # First 9 should be present.
    for i in range(9):
        assert f'C.P{i:02d} = "v{i}"' in text
    # P09..P19 should NOT appear.
    for i in range(9, 20):
        assert f"C.P{i:02d}" not in text
    # Ellipsis line carries the hidden count and total.
    assert "C.... (11 more properties truncated; total 20)" in text


def test_property_truncation_counts_only_non_empty() -> None:
    """Empty / None property values are filtered before truncation —
    they shouldn't push useful properties into the truncated tail."""
    props = {f"P{i}": (f"v{i}" if i < 8 else "") for i in range(20)}
    # 8 non-empty + 12 empty. With cap=10 → all 8 non-empty render, no
    # ellipsis (8 <= 10).
    payload = _hier_snapshot_with_props(("10", "", "X", ["C"], {"C": props}))
    text = summarize_for_prompt(payload, max_props_per_component=10)
    for i in range(8):
        assert f'C.P{i} = "v{i}"' in text
    assert "truncated" not in text


def test_property_truncation_per_component_independent() -> None:
    """Cap applies per component, not per entity. Two components with
    5 props each (cap=10) both render fully."""
    payload = _hier_snapshot_with_props(
        ("10", "", "X", ["A", "B"], {
            "A": {f"PA{i}": f"a{i}" for i in range(5)},
            "B": {f"PB{i}": f"b{i}" for i in range(5)},
        }),
    )
    text = summarize_for_prompt(payload, max_props_per_component=10)
    for i in range(5):
        assert f'A.PA{i} = "a{i}"' in text
        assert f'B.PB{i} = "b{i}"' in text
    assert "truncated" not in text


def test_property_truncation_default_cap_is_12() -> None:
    """Sanity: the module-level default kicks in when caller omits the
    parameter, and matches the documented value."""
    from xxproject_maf.tools.scene_snapshot import (
        MAX_PROPS_PER_COMPONENT_DEFAULT,
    )
    assert MAX_PROPS_PER_COMPONENT_DEFAULT == 12
    # 13 props at default cap → truncation triggers.
    props = {f"P{i:02d}": f"v{i}" for i in range(13)}
    payload = _hier_snapshot_with_props(("10", "", "X", ["C"], {"C": props}))
    text = summarize_for_prompt(payload)    # default
    assert "truncated" in text


# --- V9.9 snapshot diff render + cache ---


def _hier_with_full_data(*entities) -> dict:
    """``entities`` = list of (id, parent_id, name, components, props_dict).
    Builds a snapshot with full transform + components + properties."""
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


def test_diff_no_change_renders_compact_no_change_line():
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    snap = _hier_with_full_data(("10", "", "A", [], {}))
    text = summarize_for_prompt_diff(snap, snap)
    assert "NO CHANGE" in text
    assert "DIFF" in text


def _bulk_unchanged(*tuples):
    """Make a list of (id, parent_id, name, comps, props) tuples for
    'background' entities that don't change between prev and curr —
    needed to keep diff ratio under the 30% fallback threshold."""
    return list(tuples)


_BACKGROUND_10 = _bulk_unchanged(*[(str(i), "", f"Bg{i}", [], {}) for i in range(50, 60)])


def test_diff_added_entity_renders_full_headline():
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    prev = _hier_with_full_data(*_BACKGROUND_10)
    curr = _hier_with_full_data(
        *_BACKGROUND_10,
        ("20", "", "NewBee", ["Mesh"], {"Mesh": {"path": "x"}}),
    )
    text = summarize_for_prompt_diff(curr, prev)
    assert "1 added" in text
    assert "+ NewBee (id=20)" in text


def test_diff_removed_entity_renders_one_liner():
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    doomed = ("20", "", "Doomed", [], {})
    prev = _hier_with_full_data(*_BACKGROUND_10, doomed)
    curr = _hier_with_full_data(*_BACKGROUND_10)
    text = summarize_for_prompt_diff(curr, prev)
    assert "1 removed" in text
    assert "- Doomed (id=20): removed" in text


def test_diff_position_change_shows_old_and_new():
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    prev = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "Mover", [], {}))
    curr = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "Mover", [], {}))
    # Mover is the last entity in curr — change its position.
    curr["scene"]["entities"][-1]["transform"]["position"] = [5.0, 0.0, 0.0]
    text = summarize_for_prompt_diff(curr, prev)
    assert "1 changed" in text
    assert "~ Mover (id=99)" in text
    assert "pos" in text and "5" in text


def test_diff_added_component_listed():
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    prev = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "X", ["Mesh"], {}))
    curr = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "X", ["Mesh", "Material"], {}))
    text = summarize_for_prompt_diff(curr, prev)
    assert "+ components: ['Material']" in text


def test_diff_removed_component_listed():
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    prev = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "X", ["Mesh", "Material"], {}))
    curr = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "X", ["Mesh"], {}))
    text = summarize_for_prompt_diff(curr, prev)
    assert "- components: ['Material']" in text


def test_diff_property_change_summarized():
    """Per-component property diff: count of changed paths, not full
    dict (full prop list would defeat the diff savings)."""
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    prev = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "X", ["Mesh"], {"Mesh": {"a": "1", "b": "2"}}))
    curr = _hier_with_full_data(*_BACKGROUND_10, ("99", "", "X", ["Mesh"], {"Mesh": {"a": "1", "b": "999"}}))
    text = summarize_for_prompt_diff(curr, prev)
    assert "Mesh: 1 property change" in text


def test_diff_falls_back_to_full_when_too_much_changed():
    """Threshold default 30% — if more changed, full render is clearer."""
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    prev = _hier_with_full_data(*[(str(i), "", f"E{i}", [], {}) for i in range(10)])
    # Add 5 new entities (50% increase) → exceeds 30% threshold
    curr_entities = list(prev["scene"]["entities"])
    for j in range(100, 105):
        curr_entities.append({
            "entity_id": str(j), "parent_id": "", "name": f"N{j}",
            "transform": {"position": [0, 0, 0], "rotation_euler": [0, 0, 0], "scale": 1.0},
            "components": [], "component_properties": {},
        })
    curr = dict(prev)
    curr["scene"] = dict(prev["scene"])
    curr["scene"]["entities"] = curr_entities
    text = summarize_for_prompt_diff(curr, prev)
    # Falls back to FULL: no DIFF marker, the new entities render as headlines.
    assert "DIFF" not in text
    # Every entity (including N100..N104) should be in the output
    assert "N100" in text
    assert "N104" in text


def test_diff_threshold_configurable():
    """Caller can lower the threshold to force diff even on big changes."""
    from xxproject_maf.tools.scene_snapshot import summarize_for_prompt_diff
    prev = _hier_with_full_data(*[(str(i), "", f"E{i}", [], {}) for i in range(10)])
    curr_entities = list(prev["scene"]["entities"])
    for j in range(100, 105):
        curr_entities.append({
            "entity_id": str(j), "parent_id": "", "name": f"N{j}",
            "transform": {"position": [0, 0, 0], "rotation_euler": [0, 0, 0], "scale": 1.0},
            "components": [], "component_properties": {},
        })
    curr = dict(prev)
    curr["scene"] = dict(prev["scene"])
    curr["scene"]["entities"] = curr_entities
    # Set threshold very high → force diff
    text = summarize_for_prompt_diff(curr, prev, max_full_render_threshold=0.99)
    assert "DIFF" in text
    assert "5 added" in text


# --- cache helpers ---


def test_cache_roundtrip(tmp_path):
    from xxproject_maf.tools.scene_snapshot import (
        read_cached_snapshot, write_cached_snapshot,
    )
    snap = _hier_with_full_data(("10", "", "X", [], {}))
    cache = tmp_path / "cache.json"
    write_cached_snapshot(snap, cache)
    loaded = read_cached_snapshot(cache)
    assert loaded is not None
    assert loaded["scene"]["entities"][0]["name"] == "X"


def test_cache_read_returns_none_when_missing(tmp_path):
    from xxproject_maf.tools.scene_snapshot import read_cached_snapshot
    assert read_cached_snapshot(tmp_path / "nope.json") is None


def test_cache_read_returns_none_for_corrupt():
    from xxproject_maf.tools.scene_snapshot import read_cached_snapshot
    import tempfile, pathlib
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".json", encoding="utf-8") as f:
        f.write("not json{")
        p = pathlib.Path(f.name)
    try:
        assert read_cached_snapshot(p) is None
    finally:
        p.unlink()


def test_cache_write_swallows_errors_silently():
    """write_cached_snapshot must NEVER raise — cache failure should
    not propagate up and break an LLM call."""
    from xxproject_maf.tools.scene_snapshot import write_cached_snapshot
    # Pass an unwritable path (deep nested under read-only dir would
    # require platform-specific setup; using an empty Path object
    # crashes mkdir gracefully which we want to swallow).
    snap = _hier_with_full_data(("10", "", "X", [], {}))
    # We just call it with a path that mkdir can't satisfy and assert
    # no exception. On Windows, paths with NUL bytes always fail.
    from pathlib import Path
    write_cached_snapshot(snap, Path("\x00invalid\x00"))    # no exception expected


# --- summarize_with_diff convenience ---


def test_summarize_with_diff_falls_back_to_full_on_first_run(tmp_path):
    """First time (no cache) → full render."""
    from xxproject_maf.tools.scene_snapshot import summarize_with_diff
    snap = _hier_with_full_data(("10", "", "FirstEver", [], {}))
    text = summarize_with_diff(snap, cache_path=tmp_path / "c.json")
    assert "FirstEver" in text
    assert "DIFF" not in text    # full render, not diff


def test_summarize_with_diff_uses_cache_on_second_run(tmp_path):
    """Second call sees cache → diff render. Use enough background
    entities that adding 1 more stays under the 30% fallback threshold."""
    from xxproject_maf.tools.scene_snapshot import summarize_with_diff
    cache = tmp_path / "c.json"

    snap1 = _hier_with_full_data(*_BACKGROUND_10)    # 10 entities baseline
    summarize_with_diff(snap1, cache_path=cache)    # warms cache

    snap2 = _hier_with_full_data(
        *_BACKGROUND_10,
        ("99", "", "Second", [], {}),    # 1 add of 11 = 9% < threshold
    )
    text = summarize_with_diff(snap2, cache_path=cache)
    assert "DIFF" in text
    assert "Second" in text


def test_summarize_with_diff_update_cache_false_does_not_persist(tmp_path):
    """Diagnostic mode — preview without overwriting cache."""
    from xxproject_maf.tools.scene_snapshot import (
        read_cached_snapshot, summarize_with_diff,
    )
    cache = tmp_path / "c.json"
    snap = _hier_with_full_data(("10", "", "X", [], {}))
    summarize_with_diff(snap, cache_path=cache, update_cache=False)
    # Cache file does NOT exist after this.
    assert not cache.exists()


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
