"""Tests for ``write_scene_snapshot`` + pump-end snapshot integration
(V9.1 M2)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from xxproject_mcp import maf_pump
from xxproject_mcp.maf_pump import (
    SCENE_SNAPSHOT_FORMAT,
    SCENE_SNAPSHOT_RELATIVE_PATH,
    SCENE_SNAPSHOT_VERSION,
    default_scene_snapshot_path,
    write_scene_snapshot,
)


# --- default_scene_snapshot_path ---


def test_default_path_lives_under_user_log() -> None:
    p = default_scene_snapshot_path()
    assert p.parts[-3:] == SCENE_SNAPSHOT_RELATIVE_PATH


def test_default_path_resolves_under_project_root() -> None:
    p = default_scene_snapshot_path()
    project_root = p.parents[2]    # snapshot → log → user → <project root>
    assert (
        project_root / "Editor" / "Scripts" / "xxproject_mcp" / "maf_pump.py"
    ).is_file()


# --- write_scene_snapshot — success path ---


def test_write_returns_ok_and_writes_file(tmp_path, fake_azlmbr):
    out = tmp_path / "snap.json"
    report = write_scene_snapshot(path=out)
    assert report["ok"] is True
    assert report["error"] is None
    assert report["path"] == str(out)
    assert out.is_file()


def test_write_payload_has_canonical_shape(tmp_path, fake_azlmbr):
    out = tmp_path / "snap.json"
    write_scene_snapshot(path=out)
    payload = json.loads(out.read_text(encoding="utf-8"))
    for key in ("version", "snapshot_format", "written_at", "writer_pid",
                "ok", "error", "scene"):
        assert key in payload, f"missing key {key}"
    assert payload["version"] == SCENE_SNAPSHOT_VERSION
    assert payload["snapshot_format"] == SCENE_SNAPSHOT_FORMAT
    assert payload["ok"] is True
    assert payload["error"] is None
    assert payload["written_at"].endswith("Z")


def test_write_embeds_scene_query_result(tmp_path, fake_azlmbr):
    out = tmp_path / "snap.json"
    write_scene_snapshot(path=out)
    payload = json.loads(out.read_text(encoding="utf-8"))
    scene = payload["scene"]
    assert scene is not None
    assert "entity_count" in scene
    assert "entities" in scene
    assert isinstance(scene["entities"], list)


def test_write_creates_parent_dir(tmp_path, fake_azlmbr):
    out = tmp_path / "deep" / "nested" / "snap.json"
    report = write_scene_snapshot(path=out)
    assert report["ok"] is True
    assert out.is_file()


def test_write_overwrites_existing(tmp_path, fake_azlmbr):
    out = tmp_path / "snap.json"
    out.write_text("stale", encoding="utf-8")
    write_scene_snapshot(path=out)
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["snapshot_format"] == SCENE_SNAPSHOT_FORMAT


def test_write_no_tmp_orphan(tmp_path, fake_azlmbr):
    out = tmp_path / "snap.json"
    write_scene_snapshot(path=out)
    siblings = sorted(p.name for p in tmp_path.iterdir())
    assert siblings == ["snap.json"]


def test_write_returns_entity_count(tmp_path, fake_azlmbr):
    out = tmp_path / "snap.json"
    report = write_scene_snapshot(path=out)
    # Default fake hierarchy = root + zero children → 1 entity
    assert report["entity_count"] == 1


# --- write_scene_snapshot — failure path ---


def test_write_records_error_when_scene_query_throws(tmp_path, monkeypatch, fake_azlmbr):
    """If the underlying scene_query throws (no level loaded, etc.),
    we still write a marker file with ok=False + the exception."""
    out = tmp_path / "snap.json"

    from xxproject_mcp import registry

    real_get_tool = registry.get_tool

    def fake_get_tool(name):
        if name == "scene_query":
            class _Rec:
                def __init__(self):
                    self.fn = lambda args: (_ for _ in ()).throw(
                        RuntimeError("synthetic scene_query failure")
                    )
            return _Rec()
        return real_get_tool(name)

    monkeypatch.setattr(registry, "get_tool", fake_get_tool)

    report = write_scene_snapshot(path=out)
    assert report["ok"] is False
    assert "synthetic scene_query failure" in report["error"]
    assert out.is_file()
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["ok"] is False
    assert "synthetic scene_query failure" in payload["error"]
    assert payload["scene"] is None


def test_write_records_error_when_tool_not_registered(tmp_path, monkeypatch):
    """If scene_query isn't in the registry, error reports that — no
    silent stale-snapshot."""
    # Skip the autouse fake_azlmbr fixture by NOT requesting it; the
    # isolate_registry autouse fixture clears the registry, so
    # scene_query stays unregistered. _ensure_tools_registered would
    # normally repopulate — patch it to no-op so we can test the
    # "tool not registered" branch.
    monkeypatch.setattr(maf_pump, "_ensure_tools_registered", lambda: None)
    out = tmp_path / "snap.json"
    report = write_scene_snapshot(path=out)
    assert report["ok"] is False
    assert "scene_query tool not registered" in report["error"]


# --- pump() integration ---


def test_pump_with_no_pending_writes_snapshot(tmp_path, fake_azlmbr, monkeypatch):
    """``pump()`` against an empty queue dir still refreshes snapshot."""
    snap_path = tmp_path / "snap.json"
    monkeypatch.setattr(
        maf_pump, "default_scene_snapshot_path", lambda: snap_path,
    )
    queue_dir = tmp_path / "mcp_queue"
    queue_dir.mkdir()
    summary = maf_pump.pump(queue_dir=queue_dir)
    assert snap_path.is_file()
    assert summary["found"] == 0


def test_pump_writes_snapshot_after_processing_specs(tmp_path, fake_azlmbr, monkeypatch):
    """End-of-pump snapshot is unconditional — fires regardless of per-spec
    success."""
    snap_path = tmp_path / "snap.json"
    monkeypatch.setattr(
        maf_pump, "default_scene_snapshot_path", lambda: snap_path,
    )
    queue_dir = tmp_path / "mcp_queue"
    queue_dir.mkdir()
    # Drop a minimal spec — schema-mismatched on purpose so it FAILS.
    # Snapshot should still be written.
    spec = queue_dir / "Tfake.attempt1.spec.json"
    spec.write_text(json.dumps({"version": 999, "task_id": "Tfake"}), encoding="utf-8")
    summary = maf_pump.pump(queue_dir=queue_dir)
    assert summary["failed"] == 1
    assert snap_path.is_file()


def test_pump_snapshot_failure_does_not_crash_pump(tmp_path, fake_azlmbr, monkeypatch):
    """A snapshot write that itself errors must not bubble out of pump.
    All per-spec result info (committed disk state) must remain
    accessible — snapshot is a nice-to-have, results are the contract."""
    queue_dir = tmp_path / "mcp_queue"
    queue_dir.mkdir()

    def boom(*a, **kw):
        raise RuntimeError("snapshot disk on fire")

    monkeypatch.setattr(maf_pump, "write_scene_snapshot", boom)
    # Both empty-queue and non-empty-queue paths must swallow.
    summary = maf_pump.pump(queue_dir=queue_dir)
    assert summary["found"] == 0    # empty queue case

    # Non-empty queue: drop a (failed) spec, verify pump still completes.
    spec = queue_dir / "Tfake.attempt1.spec.json"
    spec.write_text(json.dumps({"version": 999, "task_id": "Tfake"}), encoding="utf-8")
    summary = maf_pump.pump(queue_dir=queue_dir)
    assert summary["failed"] == 1    # spec failed, but pump didn't crash
