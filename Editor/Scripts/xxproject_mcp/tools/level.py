"""Level / scene tools.

Verified bindings (CryEditPy.cpp:407-411 + CryEditDoc.cpp:1534, all
reflected onto ``azlmbr.legacy.general``):

  - ``open_level(name)``                              → bool
  - ``open_level_no_prompt(name)``                    → bool
  - ``create_level(template, name, res, unitSize, useTerrain)``  → int
  - ``create_level_no_prompt(template, name, res, unitSize, useTerrain)`` → int
  - ``save_level()``                                  → bool
  - ``get_current_level_name()`` / ``get_current_level_path()`` → str

We default to the ``_no_prompt`` variants for everything mutating —
MAF specialists shouldn't be triggering Editor modal dialogs.
"""
from __future__ import annotations

from typing import Any

from .. import _azlmbr_shim
from ..registry import mcp_tool


def _legacy_general(az: Any) -> Any:
    """Return ``azlmbr.legacy.general`` or raise if not available."""
    legacy = getattr(az, "legacy", None)
    general = getattr(legacy, "general", None) if legacy is not None else None
    if general is None:
        raise RuntimeError(
            "azlmbr.legacy.general not available — level tools need this surface"
        )
    return general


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


@mcp_tool("level_open", summary="Open an existing level by name (no save-prompt). Returns success bool.")
def level_open(args: dict) -> dict:
    """args: ``{"name": str}`` — level name (engine resolves to .prefab path).

    Uses the ``_no_prompt`` variant so this never blocks on a modal
    "save current level?" dialog — the caller decides separately whether
    to save first via ``level_save``."""
    az = _azlmbr_shim.get()
    name = str(args["name"])
    ok = bool(_legacy_general(az).open_level_no_prompt(name))
    return {"name": name, "opened": ok}


@mcp_tool("level_save", summary="Save the current level. Returns success bool.")
def level_save(args: dict) -> dict:
    az = _azlmbr_shim.get()
    ok = bool(_legacy_general(az).save_level())
    return {"saved": ok}


@mcp_tool(
    "level_create_new",
    summary="Create a new level (no save-prompt). Returns engine status code.",
)
def level_create_new(args: dict) -> dict:
    """args: ``{"name": str, "template"?: str, "resolution"?: int,
    "unit_size"?: int, "terrain_texture_size"?: int, "use_terrain"?: bool}``

    Engine signature (6 params, verified at CryEditPy.cpp:187-188):
      ``create_level_no_prompt(templateName, levelName, heightmapResolution,
        heightmapUnitSize, terrainExportTextureSize, useTerrain) -> int``

    Status code 0 typically means success (level created + opened);
    non-zero is an engine-defined error code (see ECreateLevelResult
    enum in CryEdit.cpp). Defaults (no terrain, 1024x1024 @ 1m) match
    the Editor's "Empty Level" preset.

    V10 M2 lesson: missing the 6th arg makes BehaviorContext silently
    accept the call but pass garbage to the C++ side and return None.
    Always pass all 6 in order.
    """
    az = _azlmbr_shim.get()
    name = str(args["name"])
    template = str(args.get("template", "Empty"))
    resolution = int(args.get("resolution", 1024))
    unit_size = int(args.get("unit_size", 1))
    terrain_texture_size = int(args.get("terrain_texture_size", 4096))
    use_terrain = bool(args.get("use_terrain", False))
    raw = _legacy_general(az).create_level_no_prompt(
        template, name, resolution, unit_size, terrain_texture_size, use_terrain,
    )
    # V10 M2 hardening: binding sometimes returns None (e.g. when the
    # template name doesn't resolve, or the engine pre-rejects the call
    # without an error code). int(None) crashes the caller; treat None
    # as a non-zero failure and surface the raw value for diagnostics.
    if raw is None:
        return {
            "name": name,
            "status_code": -1,
            "raw_return": None,
            "ok": False,
        }
    try:
        code = int(raw)
    except (TypeError, ValueError):
        return {
            "name": name,
            "status_code": -1,
            "raw_return": repr(raw),
            "ok": False,
        }
    return {
        "name": name,
        "status_code": code,
        "ok": code == 0,
    }
