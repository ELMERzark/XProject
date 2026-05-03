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
                 "drain", "selftest", "roundtrip", "pump", "pump_list",
                 "refresh_snapshot", "reload_tools"):
        assert callable(getattr(xxproject_mcp, name)), f"{name} is no longer callable"


# --- V9.3 reload_tools ---


def test_reload_tools_returns_count_dict(fake_azlmbr):
    out = xxproject_mcp.reload_tools()
    assert isinstance(out, dict)
    assert "reloaded" in out
    assert "tool_count" in out
    # V9.9: meta + entity + component + batch + level + prefab + scene
    # + asset + maf_pump = 9 modules.
    # V10 fix: + diagnostics._sandbox = 10 (when diagnostics import succeeds).
    assert out["reloaded"] in (9, 10), out


def test_reload_tools_repopulates_registry_after_reset(fake_azlmbr):
    """After a manual _reset_for_tests, calling reload_tools should
    bring the registry back to a non-empty state — that's the whole
    point of the helper (replaces the user's manual 5-line dance)."""
    from xxproject_mcp.registry import _reset_for_tests, list_tool_names
    _reset_for_tests()
    assert list_tool_names() == []    # empty after reset
    out = xxproject_mcp.reload_tools()
    assert out["tool_count"] > 0
    assert len(list_tool_names()) == out["tool_count"]


def test_reload_tools_picks_up_freshly_edited_module(fake_azlmbr, tmp_path, monkeypatch):
    """Smoke: reload_tools really calls importlib.reload on submodules.
    We monkeypatch importlib.reload to count calls."""
    import importlib
    real_reload = importlib.reload
    calls: list[str] = []
    def counting_reload(mod):
        calls.append(mod.__name__)
        return real_reload(mod)
    monkeypatch.setattr(importlib, "reload", counting_reload)
    xxproject_mcp.reload_tools()
    # All 7 tool submodules + maf_pump should have been reloaded.
    expected = {
        "xxproject_mcp.tools.meta",
        "xxproject_mcp.tools.entity",
        "xxproject_mcp.tools.component",
        "xxproject_mcp.tools.batch",
        "xxproject_mcp.tools.level",
        "xxproject_mcp.tools.prefab",
        "xxproject_mcp.tools.scene",
        "xxproject_mcp.tools.asset",     # V9.9
        "xxproject_mcp.maf_pump",
    }
    assert expected.issubset(set(calls))
