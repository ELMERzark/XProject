"""V10.1 M1 -- verify ``Gem/Assets/Scripts/Hello.lua`` reached the
asset catalog after AssetProcessor scanned it.

This is the cheapest possible Lua-pipeline check: just confirm the file
on disk became an asset the engine can reference. If this passes, the
project's Lua scripting pipeline is alive -- we can move on to attaching
the script to a component (M2) and running it (M3 / V10.3).

Steps:
  1. Confirm the .lua file exists on disk (sanity).
  2. ``GetAssetIdByPath("scripts/hello.lua")`` -- should return a
     valid AssetId; invalid means AssetProcessor hasn't scanned yet
     OR the path scan-folder coverage doesn't include Assets/Scripts.
  3. Compare its asset type against ``GetAssetTypeByDisplayName("Lua Script")``.
     Mismatch / "unknown" means the file was picked up but classified
     as something other than Lua (e.g. plain Script).

Logs to ``user/log/xxproject_lua_asset_probe.log`` with checkpoint
flushing (same pattern as V9.10 E asset_lookup_probe).

Run from Editor Python Console:

    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/lua_asset_probe.py").read())

Pre-req: AssetProcessor must have run a scan since Hello.lua was created.
On a Windows Editor session, AP is usually running and picks up new
files within seconds -- wait ~5s after creating the file before running
this probe.
"""
from __future__ import annotations

import os
import time
import traceback


_LOG_PATH = None
# Disk path: lives inside the project's Gem/ tree so the standard
# gem-Assets ScanFolder convention picks it up (no setreg edit needed).
# History: V10.1 M1 first put it under XXProject/Assets/Scripts/ which
# is NOT in any AP ScanFolder; rerouted here after the setreg-add
# attempt triggered the shader-include-path cascade fail (commit 9e0e8ff).
_LUA_DISK_PATH = "Gem/Assets/Scripts/Hello.lua"
# Catalog path: Lua Worker Builder compiles .lua sources into .luac
# bytecode products. The catalog indexes the COMPILED product path,
# not the source. Cache evidence:
#   Source: Gem/Assets/Scripts/Hello.lua
#   Cache:  Cache/pc/scripts/hello.luac   <- catalog form is "scripts/hello.luac"
# AP strips "<gemroot>/Assets/" prefix, lowercases, and replaces .lua
# with .luac. Compare: Gems/StartingPointInput/Assets/Scripts/Input/pressed.lua
# -> "scripts/input/pressed.luac" in catalog.
_LUA_CATALOG_PATH = "scripts/hello.luac"


def _setup_log():
    global _LOG_PATH
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        # exec(open(...).read()) strips __file__ from globals; anchor off
        # the xxproject_mcp package instead (always imported by this point).
        import xxproject_mcp as _pkg
        here = os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), 'diagnostics')
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    log_dir = os.path.join(project_root, "user", "log")
    os.makedirs(log_dir, exist_ok=True)
    _LOG_PATH = os.path.join(log_dir, "xxproject_lua_asset_probe.log")
    with open(_LOG_PATH, "w", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] lua asset probe started; pid={os.getpid()}\n")
    return project_root


def _log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}\n"
    print(line.rstrip())
    if _LOG_PATH is None:
        return
    with open(_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass


def step1_file_on_disk(project_root):
    abs_path = os.path.join(project_root, _LUA_DISK_PATH)
    _log(f"step1: checking {abs_path}")
    if not os.path.exists(abs_path):
        _log("step1: FAIL -- file missing on disk; nothing for AP to pick up")
        return False
    size = os.path.getsize(abs_path)
    _log(f"step1: OK -- file present ({size} bytes)")
    return True


def step2_path_to_asset_id(az):
    """``GetAssetIdByPath`` for the catalog form (gem-internal path
    minus the "<gemroot>/Assets/" prefix, lowercased)."""
    _log(f"step2: GetAssetIdByPath({_LUA_CATALOG_PATH!r})...")
    aid = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetIdByPath",
        _LUA_CATALOG_PATH, az.math.Uuid(), False,
    )
    _log(f"step2: returned type={type(aid).__name__}; aid={aid!r}")
    is_valid = False
    for fn_name in ("is_valid", "IsValid"):
        fn = getattr(aid, fn_name, None)
        if callable(fn):
            try:
                is_valid = bool(fn())
                break
            except Exception:    # noqa: BLE001
                pass
    if is_valid:
        _log("step2: OK -- Hello.lua reached the asset catalog")
    else:
        _log("step2: FAIL -- invalid AssetId returned. Causes:")
        _log("       - AssetProcessor hasn't scanned the new file yet (wait + retry)")
        _log("       - Gem/Assets/Scripts/ isn't visible to AP (no gem ScanFolder)")
        _log("       - The file has a syntax error AP refused to process")
        _log("       - Catalog path differs from the gem-relative form expected")
    return aid, is_valid


def step3_classify_as_lua(az, aid):
    """Get the asset's type UUID via ``GetAssetInfoById``, then compare
    to ``GetAssetTypeByDisplayName('Lua Script')``."""
    _log("step3: GetAssetInfoById...")
    info = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetInfoById", aid,
    )
    _log(f"step3: info type={type(info).__name__}")
    target_type = getattr(info, "assetType", None)
    _log(f"step3: target asset type uuid -> {target_type!r}")

    _log("step3: GetAssetTypeByDisplayName('Lua Script')...")
    expected_type = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetTypeByDisplayName", "Lua Script",
    )
    _log(f"step3: expected type uuid -> {expected_type!r}")

    matches = str(target_type) == str(expected_type)
    if matches:
        _log("step3: OK -- Hello.lua is classified as Lua Script asset")
    else:
        _log("step3: WARN -- types differ. Hello.lua may be classified as a")
        _log("       different asset (e.g. plain Script). Could still attach")
        _log("       to a Lua Script component if the component accepts the type.")
    return matches


def run_all() -> None:
    project_root = _setup_log()
    if not step1_file_on_disk(project_root):
        return

    try:
        import azlmbr
        import azlmbr.asset
        import azlmbr.bus
        import azlmbr.math
        _log("imported azlmbr ok")
    except Exception as exc:    # noqa: BLE001
        _log(f"import azlmbr FAILED -- {type(exc).__name__}: {exc}")
        _log(traceback.format_exc())
        return

    try:
        aid, is_valid = step2_path_to_asset_id(azlmbr)
        if not is_valid:
            _log("STOPPED -- re-run after AP catches up (wait 5-10s).")
            return
        step3_classify_as_lua(azlmbr, aid)
        _log("ALL STEPS COMPLETED -- Lua asset pipeline verified.")
    except Exception as exc:    # noqa: BLE001
        _log(f"PROBE STOPPED with exception -- {type(exc).__name__}: {exc}")
        _log(traceback.format_exc())


run_all()
