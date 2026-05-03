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
    # Add 30 fake entities.
    for i in range(30):
        payload["scene"]["entities"].append({
            "entity_id": str(100 + i),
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
