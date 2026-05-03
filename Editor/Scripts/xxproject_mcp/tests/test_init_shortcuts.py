"""Tests for the package-level convenience shortcuts in __init__.py.

These don't probe HTTP / azlmbr — just verify the shortcut functions
delegate to the right underlying module."""
from __future__ import annotations

from pathlib import Path

import xxproject_mcp


def test_pump_shortcut_delegates_to_maf_pump(tmp_path: Path, monkeypatch):
    """``xxproject_mcp.pump()`` calls ``maf_pump.pump()`` with no args.
    The default queue_dir resolution is maf_pump's responsibility."""
    captured = {}
    def fake_pump(**kwargs):
        captured.update(kwargs)
        return {"queue_dir": "fake", "found": 0, "processed": 0, "succeeded": 0, "failed": 0}

    monkeypatch.setattr("xxproject_mcp.maf_pump.pump", fake_pump)
    out = xxproject_mcp.pump()
    assert out["found"] == 0
    # Caller didn't pass queue_dir — shortcut should NOT pass anything either
    # (lets maf_pump's default kick in).
    assert captured == {}


def test_pump_list_shortcut_delegates_to_maf_pump(monkeypatch):
    sentinel = [{"task_id": "Tx", "attempt": 1, "summary": "demo", "spec_file": "Tx.attempt1.spec.json"}]
    monkeypatch.setattr("xxproject_mcp.maf_pump.list_pending", lambda: sentinel)
    assert xxproject_mcp.pump_list() == sentinel


def test_existing_shortcuts_still_work():
    """Sanity: the V0 shortcuts (start/stop/status/probe/...) are unchanged
    after M4. Just confirm they're still callable attributes."""
    for name in ("start", "stop", "status", "probe", "tick_count",
                 "drain", "selftest", "roundtrip", "pump", "pump_list"):
        assert callable(getattr(xxproject_mcp, name)), f"{name} is no longer callable"
