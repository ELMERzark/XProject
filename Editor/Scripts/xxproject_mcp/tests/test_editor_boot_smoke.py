"""Tests for ``editor_boot_smoke`` — the Editor-side boot probe.

We never invoke ``_smoke_main`` directly (it calls ``os._exit``). Tests
target the pure functions: ``default_marker_path`` / ``probe_gem_loaded``
/ ``collect_smoke_data`` / ``write_marker_atomic`` / ``_crash_marker``.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from xxproject_mcp import editor_boot_smoke as ebs


# --- default_marker_path ---


def test_default_marker_path_lives_under_user_log() -> None:
    p = ebs.default_marker_path()
    parts = p.parts
    assert parts[-3:] == ("user", "log", "xxproject_editor_boot_smoke.marker.json")


def test_default_marker_path_resolves_under_project_root() -> None:
    """marker → log → user → <project root>; project root has the source file."""
    p = ebs.default_marker_path()
    project_root = p.parents[2]    # marker.json's 3 levels up
    assert (project_root / "Editor" / "Scripts" / "xxproject_mcp" / "editor_boot_smoke.py").is_file()


# --- probe_gem_loaded ---


def test_probe_gem_loaded_returns_true_when_tools_register(fake_azlmbr) -> None:
    """When the tool modules can import (fake_azlmbr provides azlmbr),
    ``_ensure_tools_registered`` populates the registry → probe says ok."""
    ok, count, err = ebs.probe_gem_loaded()
    assert ok is True
    assert count > 0
    assert err == ""


def test_probe_gem_loaded_returns_false_when_register_raises(monkeypatch) -> None:
    """If the tool-registration step throws, the probe must NOT propagate
    — it has to return ok=False with the error string for the marker."""
    from xxproject_mcp import maf_pump

    def _boom() -> None:
        raise RuntimeError("synthetic boom")

    monkeypatch.setattr(maf_pump, "_ensure_tools_registered", _boom)
    ok, count, err = ebs.probe_gem_loaded()
    assert ok is False
    assert count == 0
    assert "RuntimeError" in err
    assert "synthetic boom" in err


def test_probe_gem_loaded_returns_false_when_registry_empty(monkeypatch) -> None:
    """Registry stays empty (no fake_azlmbr → no tool import side-effects;
    we also stub out _ensure_tools_registered so it doesn't repopulate).
    Result: ok=False, count=0, no exception text."""
    from xxproject_mcp import maf_pump

    monkeypatch.setattr(maf_pump, "_ensure_tools_registered", lambda: None)
    ok, count, err = ebs.probe_gem_loaded()
    assert ok is False
    assert count == 0
    assert err == ""


# --- collect_smoke_data ---


_REQUIRED_KEYS = {
    "version", "marker_format", "started_at", "completed_at",
    "ok", "gem_loaded", "tool_count", "errors",
    "editor_pid", "python_executable",
}


def test_collect_smoke_data_has_all_required_keys(fake_azlmbr) -> None:
    data = ebs.collect_smoke_data()
    assert _REQUIRED_KEYS.issubset(data.keys())


def test_collect_smoke_data_pins_schema_version_and_format(fake_azlmbr) -> None:
    data = ebs.collect_smoke_data()
    assert data["version"] == ebs.MARKER_VERSION
    assert data["marker_format"] == ebs.MARKER_FORMAT


def test_collect_smoke_data_marks_ok_when_tools_register(fake_azlmbr) -> None:
    data = ebs.collect_smoke_data()
    assert data["ok"] is True
    assert data["gem_loaded"] is True
    assert data["tool_count"] > 0
    assert data["errors"] == []


def test_collect_smoke_data_records_probe_failure(monkeypatch) -> None:
    from xxproject_mcp import maf_pump
    monkeypatch.setattr(maf_pump, "_ensure_tools_registered",
                        lambda: (_ for _ in ()).throw(RuntimeError("probe-fail")))
    data = ebs.collect_smoke_data()
    assert data["ok"] is False
    assert data["gem_loaded"] is False
    assert data["tool_count"] == 0
    assert any("probe-fail" in e for e in data["errors"])


def test_collect_smoke_data_includes_runtime_facts(fake_azlmbr) -> None:
    data = ebs.collect_smoke_data()
    assert data["editor_pid"] == os.getpid()
    assert isinstance(data["python_executable"], str) and data["python_executable"]


def test_collect_smoke_data_started_at_is_iso_z(fake_azlmbr) -> None:
    data = ebs.collect_smoke_data()
    # ISO-8601 with explicit Z (UTC) — verifier may parse this.
    assert data["started_at"].endswith("Z")
    assert data["completed_at"].endswith("Z")
    assert "T" in data["started_at"]


# --- write_marker_atomic ---


def test_write_marker_atomic_creates_parent_dir(tmp_path) -> None:
    target = tmp_path / "deep" / "nested" / "marker.json"
    ebs.write_marker_atomic(target, {"hello": "world"})
    assert target.is_file()
    assert json.loads(target.read_text(encoding="utf-8")) == {"hello": "world"}


def test_write_marker_atomic_overwrites_existing(tmp_path) -> None:
    target = tmp_path / "marker.json"
    target.write_text("stale", encoding="utf-8")
    ebs.write_marker_atomic(target, {"fresh": True})
    assert json.loads(target.read_text(encoding="utf-8")) == {"fresh": True}


def test_write_marker_atomic_does_not_leave_tmp(tmp_path) -> None:
    target = tmp_path / "marker.json"
    ebs.write_marker_atomic(target, {"x": 1})
    siblings = sorted(p.name for p in tmp_path.iterdir())
    assert siblings == ["marker.json"]    # no .tmp orphan


def test_write_marker_atomic_handles_unicode(tmp_path) -> None:
    target = tmp_path / "marker.json"
    payload = {"summary": "测试 entity 创建", "errors": ["路径不存在"]}
    ebs.write_marker_atomic(target, payload)
    assert json.loads(target.read_text(encoding="utf-8")) == payload


# --- _crash_marker ---


def test_crash_marker_marks_failure_with_exception_text() -> None:
    try:
        raise ValueError("boom-detail")
    except ValueError as exc:
        crash = ebs._crash_marker(exc)
    assert crash["ok"] is False
    assert crash["gem_loaded"] is False
    assert crash["tool_count"] == 0
    assert any("ValueError" in e and "boom-detail" in e for e in crash["errors"])
    # Crash marker still pins schema version so verifier can parse it.
    assert crash["version"] == ebs.MARKER_VERSION
    assert crash["marker_format"] == ebs.MARKER_FORMAT
