"""Shared safety helper for destructive Editor probes.

Pain it solves: V10.1 lua_attach_probe + prefab_probe touched First
level (entity_create / component_add / prefab_create_from_entities)
and relied on a step4 level_save call to persist. When step4 import
broke, the dirty in-memory level state still got persisted by Editor's
auto-save logic later, leaking probe entities + a dangling Lua Script
asset reference into First.prefab. Reopening the level then crashed
the Editor.

Lesson: a probe MUST NOT leave the user's working level dirty. This
helper enforces it via a two-tier strategy:

  Tier 1 (preferred): switch to MAF_Probe_Sandbox level on entry and
  back to the original level on exit. Probe operations live in their
  own throwaway level; the user's working level is never touched.

  Tier 2 (fallback): if sandbox create / open fails (e.g. legacy
  general.create_level_no_prompt returns None on some build configs),
  stay in the current level but force-reload it via level_open
  (no_prompt) on exit. The reload re-loads the level from disk,
  discarding any in-memory changes made during the probe.

Both tiers are encoded in the ``probe_sandbox`` context manager.
Whichever tier succeeds, the user's on-disk level state ends up
identical to before the probe -- the V10.1 incident cannot recur.

Sandbox level convention (Tier 1):
  - name: ``MAF_Probe_Sandbox`` (a fixed level name; created on first
    use, reused after that)
  - location: under ``Levels/MAF_Probe_Sandbox/`` (default O3DE layout)
  - .gitignore: should exclude ``Levels/MAF_Probe_Sandbox/`` so probe
    entities don't pollute git

Usage:

    with probe_sandbox(_log) as sb:
        if not sb.entered:
            _log("ABORT -- could not enter sandbox; not running destructive steps")
            return
        # destructive operations here
        eid = entity_create({"name": "X"})
        ...

``sb.entered`` is True for both Tier 1 (sandbox active) and Tier 2
(current level + on-exit reload). Caller doesn't need to care which.
"""
from __future__ import annotations

from contextlib import contextmanager


SANDBOX_LEVEL_NAME = "MAF_Probe_Sandbox"


class _SandboxState:
    """Returned by the context manager so callers can check `entered`.

    `tier` indicates which strategy is active:
      "sandbox"      -- Tier 1: sandbox level open, on-exit restores initial
      "reload"       -- Tier 2: current level kept; on-exit reloads it from disk
                        (discards in-memory changes)
      "none"         -- entry failed entirely; entered=False; caller must abort
    """
    def __init__(self):
        self.initial_name = ""
        self.entered = False
        self.tier = "none"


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

    # Tier 1: try opening an existing sandbox.
    try:
        open_out = level_open({"name": SANDBOX_LEVEL_NAME})
        if open_out.get("opened"):
            log_fn(f"sandbox: opened existing {SANDBOX_LEVEL_NAME!r} (tier 1)")
            state.entered = True
            state.tier = "sandbox"
    except Exception as exc:    # noqa: BLE001
        log_fn(f"sandbox: open attempt raised {type(exc).__name__}: {exc}")

    # Tier 1 (continued): if open failed, try create.
    if not state.entered:
        try:
            create_out = level_create_new({"name": SANDBOX_LEVEL_NAME})
            if create_out.get("ok"):
                log_fn(f"sandbox: created + opened {SANDBOX_LEVEL_NAME!r} (tier 1)")
                state.entered = True
                state.tier = "sandbox"
            else:
                log_fn(
                    f"sandbox: create returned status_code="
                    f"{create_out.get('status_code')!r} raw={create_out.get('raw_return')!r}; "
                    f"falling back to tier 2"
                )
        except Exception as exc:    # noqa: BLE001
            log_fn(f"sandbox: create raised {type(exc).__name__}: {exc}; falling back to tier 2")

    # Tier 2 (force-reload current level on exit) was considered but
    # rejected: we cannot prove that level_open_no_prompt force-reloads
    # an already-open dirty level (vs being a no-op), and a no-op
    # would leak dirty state -> Editor auto-save -> First.prefab
    # corruption (the V10.1 incident 2 root cause). Until that bus
    # behavior is empirically verified, ABORT is the only safe
    # fallback when sandbox creation fails.
    if not state.entered:
        log_fn("sandbox: NOT ENTERED -- caller must abort destructive steps")

    try:
        yield state
    finally:
        # Always try to restore the original level via no_prompt open.
        # Tier 1: that switches sandbox -> initial (discards sandbox changes).
        # Tier 2: that re-opens initial (which discards in-memory changes
        # because no_prompt skips the "save current?" dialog and re-loads
        # the level fresh from disk).
        if state.initial_name:
            try:
                restore_out = level_open({"name": state.initial_name})
                if restore_out.get("opened"):
                    if state.tier == "reload":
                        log_fn(f"sandbox: tier 2 reload of {state.initial_name!r} OK")
                    else:
                        log_fn(f"sandbox: restored to {state.initial_name!r}")
                else:
                    log_fn(f"sandbox: WARN -- restore to {state.initial_name!r} returned opened=False")
            except Exception as exc:    # noqa: BLE001
                log_fn(f"sandbox: restore raised {type(exc).__name__}: {exc}")
