"""Shared safety helper for destructive Editor probes.

Pain it solves: V10.1 lua_attach_probe + prefab_probe touched First
level (entity_create / component_add / prefab_create_from_entities)
and relied on a step4 level_save call to persist. When step4 import
broke, the dirty in-memory level state still got persisted by Editor's
auto-save logic later, leaking probe entities + a dangling Lua Script
asset reference into First.prefab. Reopening the level then crashed
the Editor.

Lesson: a probe MUST NOT leave the user's working level dirty. This
helper enforces it by switching to a sandbox level on entry and
switching back to the original level on exit (success or failure).

Sandbox level convention:
  - name: ``MAF_Probe_Sandbox`` (a fixed level name; created on first
    use, reused after that)
  - location: under ``Levels/MAF_Probe_Sandbox/`` (default O3DE layout)
  - .gitignore: should exclude ``Levels/MAF_Probe_Sandbox/`` so probe
    entities don't pollute git
  - All destructive probe operations MUST happen inside the with-block
    handed back by ``probe_sandbox()``

Usage:

    with probe_sandbox(_log) as sb:
        if not sb.entered:
            _log("ABORT -- could not enter sandbox; not running destructive steps")
            return
        # destructive operations here
        eid = entity_create({"name": "X"})
        ...

The ``with`` block restores the original level via ``level_open``
(no_prompt) on exit -- that discards any dirty in-memory state from
the sandbox and re-loads the original level fresh from disk. Even
if the user later closes Editor, the original level on disk is
untouched.
"""
from __future__ import annotations

from contextlib import contextmanager


SANDBOX_LEVEL_NAME = "MAF_Probe_Sandbox"


class _SandboxState:
    """Returned by the context manager so callers can check `entered`."""
    def __init__(self):
        self.initial_name = ""
        self.entered = False


@contextmanager
def probe_sandbox(log_fn):
    """Context manager: switch to MAF_Probe_Sandbox level on enter,
    restore the original level on exit. ``log_fn(msg)`` is called for
    progress + error messages -- typically the probe's ``_log`` helper.

    On exit (success OR exception), the original level is force-reopened
    via no_prompt API to discard any sandbox-side dirty state without
    a modal dialog.

    If sandbox creation/open fails, ``state.entered = False`` and the
    caller MUST abort destructive operations (running them in the
    user's current level would re-create the V10.1 incident).
    """
    from xxproject_mcp.tools.level import (
        level_create_new,
        level_info,
        level_open,
    )

    state = _SandboxState()

    try:
        info = level_info({})
        state.initial_name = info.get("name", "") or ""
        log_fn(f"sandbox: initial level was {state.initial_name!r}")
    except Exception as exc:    # noqa: BLE001
        log_fn(f"sandbox: WARN -- could not read initial level ({type(exc).__name__}: {exc})")
        state.initial_name = ""

    # 1. Try opening an existing sandbox.
    try:
        open_out = level_open({"name": SANDBOX_LEVEL_NAME})
        if open_out.get("opened"):
            log_fn(f"sandbox: opened existing {SANDBOX_LEVEL_NAME!r}")
            state.entered = True
    except Exception as exc:    # noqa: BLE001
        log_fn(f"sandbox: open attempt raised {type(exc).__name__}: {exc}")

    # 2. If open failed (level doesn't exist), create it.
    if not state.entered:
        try:
            create_out = level_create_new({"name": SANDBOX_LEVEL_NAME})
            if create_out.get("ok"):
                log_fn(f"sandbox: created + opened {SANDBOX_LEVEL_NAME!r}")
                state.entered = True
            else:
                log_fn(f"sandbox: create returned status {create_out.get('status_code')!r}; not entering")
        except Exception as exc:    # noqa: BLE001
            log_fn(f"sandbox: create raised {type(exc).__name__}: {exc}")

    if not state.entered:
        log_fn("sandbox: NOT ENTERED -- caller must abort destructive steps")

    try:
        yield state
    finally:
        # Always try to restore the original level, even if entry failed.
        if state.initial_name and state.initial_name != SANDBOX_LEVEL_NAME:
            try:
                restore_out = level_open({"name": state.initial_name})
                if restore_out.get("opened"):
                    log_fn(f"sandbox: restored to {state.initial_name!r}")
                else:
                    log_fn(f"sandbox: WARN -- restore to {state.initial_name!r} returned opened=False")
            except Exception as exc:    # noqa: BLE001
                log_fn(f"sandbox: restore raised {type(exc).__name__}: {exc}")
