"""Level / scene tools.

v0 ships only ``level_info`` — a read-only probe that returns whether
a level is loaded + its name/path. Critical for diagnosing
``CreateEditorEntity returned invalid id`` (which usually means no
level → no entity context).

v2 will add ``level_create_new`` / ``level_save`` / ``level_open``
once the entity / component path is fully validated.
"""
from __future__ import annotations

from typing import Any

from .. import _azlmbr_shim
from ..registry import mcp_tool


@mcp_tool("level_info", summary="Report whether a level is loaded + its name / path.")
def level_info(args: dict) -> dict:
    """``args``: none. Returns:

      - ``loaded``: bool  — true if a level is open
      - ``name``:   str   — level name (or empty string)
      - ``path``:   str   — level on-disk path (or empty string)
      - ``via``:    str   — which API surface answered (audit)

    Tries ``azlmbr.legacy.general`` first (the canonical CryEditor-era
    Python wrapper that survived all the refactors). Falls back to
    EditorRequestBus probes if legacy isn't exposed.
    """
    az = _azlmbr_shim.get()

    # Path 1: legacy.general.get_current_level_name / _path — works on all
    # O3DE versions I've seen, the most stable surface.
    legacy = getattr(az, "legacy", None)
    if legacy is not None:
        general = getattr(legacy, "general", None)
        if general is not None:
            name_fn = getattr(general, "get_current_level_name", None)
            path_fn = getattr(general, "get_current_level_path", None)
            name = name_fn() if name_fn else ""
            path = path_fn() if path_fn else ""
            return {
                "loaded": bool(name),
                "name": name or "",
                "path": path or "",
                "via": "azlmbr.legacy.general",
            }

    # Path 2: EditorRequestBus may expose level methods on newer builds.
    er = getattr(getattr(az, "editor", None), "EditorRequestBus", None)
    if er is not None:
        try:
            name = az.editor.EditorRequestBus(az.bus.Broadcast, "GetLevelName") or ""
        except Exception:    # noqa: BLE001
            name = ""
        return {
            "loaded": bool(name),
            "name": name,
            "path": "",
            "via": "azlmbr.editor.EditorRequestBus",
        }

    return {
        "loaded": False,
        "name": "",
        "path": "",
        "via": "(no level API surface found on this build)",
    }
