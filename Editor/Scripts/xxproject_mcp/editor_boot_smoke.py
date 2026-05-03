"""Editor boot smoke probe — runs inside Editor's embedded Python via
``--runpython``. Writes a marker JSON to ``<project>/user/log/`` and
force-exits the Editor process with ``os._exit(0)``.

Why a marker file (vs stdout parsing or exit code): Editor's stdout is
intermingled with engine logging and can lose lines under buffering;
the exit code path is fragile because Editor's normal shutdown is a
long event chain that can deadlock with Qt + tick threads. A separate
file on disk is the only signal that survives both flaky shutdown and
log-buffer truncation. The verifier on the MAF side polls for it.

Why ``os._exit`` (vs ``EditorRequestBus::CloseEditor`` or similar): the
clean-shutdown path needs Qt event loop + plugin teardown + asset system
release etc., any of which can hang for reasons unrelated to whether
init succeeded. We don't care about clean shutdown — we only care that
init reached far enough to run our Python. ``os._exit`` skips finalizers
but the marker is already on disk before we call it.

What "ok" means: ``len(registry.list_tool_names()) > 0`` — i.e., this
project's bootstrap.py ran, which it can only do if the Editor's Python
init walked far enough to discover this project's ``Editor/Scripts/``.
That's a proxy for "Editor activate path didn't crash before reaching
project bootstrap". It does NOT verify our C++ Gem activated cleanly;
adding a stronger probe would mean importing one of our reflected
component classes via ``azlmbr.entity`` / SerializeContext, which is
worth doing later but is its own rabbit hole. Tracked in V9 candidates.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MARKER_VERSION = 1
MARKER_FORMAT = "editor_boot_smoke/v1"


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def default_marker_path() -> Path:
    """``<project>/user/log/xxproject_editor_boot_smoke.marker.json``.

    Computed from this script's location so it works whether the script
    is invoked by ``--runpython`` (Editor's CWD is unpredictable) or by
    a test harness from any CWD. ``parents[3]`` walks
    ``editor_boot_smoke.py`` → ``xxproject_mcp/`` → ``Scripts/`` →
    ``Editor/`` → project root.
    """
    return Path(__file__).resolve().parents[3] / "user" / "log" / "xxproject_editor_boot_smoke.marker.json"


def probe_gem_loaded() -> tuple[bool, int, str]:
    """Returns ``(gem_loaded, tool_count, error_str)``.

    Uses tool registry size as the "did our project's Python init run"
    proxy. ``_ensure_tools_registered`` is the same function ``maf_pump``
    uses — short-circuits if registry already populated, otherwise
    re-imports tool modules. So a ``True`` here means at least:
    - This project's ``bootstrap.py`` was discovered by O3DE
    - ``xxproject_mcp`` package importable
    - All tool modules under ``xxproject_mcp/tools/`` import cleanly
    """
    try:
        # Absolute imports only. Editor invokes us via --runpython, which
        # runs this file as a top-level script (__name__ == "__main__"),
        # NOT as a module of xxproject_mcp — so ``from .`` relative
        # imports raise "attempted relative import with no known parent
        # package". Editor adds Editor/Scripts/ to sys.path during Python
        # init (see DiscoverPythonPaths in PythonSystemComponent.cpp), so
        # the absolute form resolves cleanly.
        from xxproject_mcp import registry
        from xxproject_mcp.maf_pump import _ensure_tools_registered
        _ensure_tools_registered()
        names = registry.list_tool_names()
        return (len(names) > 0, len(names), "")
    except Exception as exc:    # noqa: BLE001 — probe must not raise
        return (False, 0, f"{type(exc).__name__}: {exc}")


def collect_smoke_data() -> dict[str, Any]:
    """Build the marker payload. Pure-ish (no FS write, no exit) so tests
    can call it directly. ``editor_pid`` + ``started_at``/``completed_at``
    are real-time so the verifier can distinguish a fresh marker from a
    stale one left by a previous run."""
    started_at = _utcnow_iso()
    gem_loaded, tool_count, gem_error = probe_gem_loaded()
    errors: list[str] = []
    if gem_error:
        errors.append(f"gem probe: {gem_error}")
    return {
        "version": MARKER_VERSION,
        "marker_format": MARKER_FORMAT,
        "started_at": started_at,
        "completed_at": _utcnow_iso(),
        "ok": gem_loaded,
        "gem_loaded": gem_loaded,
        "tool_count": tool_count,
        "errors": errors,
        "editor_pid": os.getpid(),
        "python_executable": sys.executable,
    }


def write_marker_atomic(path: Path, data: dict[str, Any]) -> None:
    """``.tmp`` + ``os.replace`` — readers never see a half-written file
    even if the process dies between the two calls. Same pattern as
    ``scene_spec.atomic_write_json``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def _crash_marker(exc: BaseException) -> dict[str, Any]:
    """Last-ditch payload when ``collect_smoke_data`` itself raised. Keeps
    the verifier from timing out on smoke-script bugs."""
    return {
        "version": MARKER_VERSION,
        "marker_format": MARKER_FORMAT,
        "started_at": _utcnow_iso(),
        "completed_at": _utcnow_iso(),
        "ok": False,
        "gem_loaded": False,
        "tool_count": 0,
        "errors": [f"smoke main crashed: {type(exc).__name__}: {exc}"],
        "editor_pid": os.getpid(),
        "python_executable": sys.executable,
    }


def _smoke_main() -> None:
    """Entry point. Always force-exits — never returns to Editor."""
    marker_path = default_marker_path()
    try:
        data = collect_smoke_data()
        write_marker_atomic(marker_path, data)
    except Exception as exc:    # noqa: BLE001
        try:
            write_marker_atomic(marker_path, _crash_marker(exc))
        except Exception:
            pass    # disk is on fire; verifier will time out, that's the signal
    finally:
        os._exit(0)


if __name__ == "__main__":
    _smoke_main()
