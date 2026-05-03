"""V9.10 E -- progressive diagnostic for the V9.9 asset_lookup Editor crash.

V9.9 M3 ran the full asset_lookup tool in the Editor console and crashed
the Editor entirely (no traceback, no error.dmp distinguishable). The
hypothesis is one of three steps in ``tools/asset.py`` is the culprit:

  1. ``az.asset.AssetCatalogRequestBus`` itself (bus reach / threading)
  2. ``GetAssetInfoById`` for a well-formed AssetId
  3. The reverse-name loop calling ``GetAssetTypeByDisplayName`` 20x

This script runs each step **separately**, writing a checkpoint marker
to ``user/log/xxproject_asset_probe.log`` after each survives. If the
Editor crashes, the last line of the log tells you the last step that
finished -- the next step is the suspect.

Run from Editor Python Console as one of these:

    # Option A -- full probe (each step on its own line, logs as it goes)
    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/asset_lookup_probe.py").read())

    # Option B -- one step at a time
    import importlib.util as _u
    spec = _u.spec_from_file_location(
        "_probe", r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/asset_lookup_probe.py")
    m = _u.module_from_spec(spec); spec.loader.exec_module(m)
    m.step1_bus_alive()
    m.step2_path_to_id()
    m.step3_id_to_info()
    m.step4_info_fields(...)    # pass result of step 3
    m.step5_type_name_one(...)
    m.step6_type_name_loop()

The full-probe path runs every step but breaks early on the first
exception, so failure mode is "log shows steps 1-N OK, step N+1 raised
exception X" rather than crashing the Editor on a downstream step.
"""
from __future__ import annotations

import os
import time
import traceback


_LOG_PATH = None    # filled by _setup_log


def _setup_log():
    """Resolve ``user/log/xxproject_asset_probe.log`` and start fresh."""
    global _LOG_PATH
    # Walk up from this file to the project root.
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        # exec(open(...).read()) strips __file__ from globals; anchor off
        # the xxproject_mcp package instead (always imported by this point).
        import xxproject_mcp as _pkg
        here = os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), 'diagnostics')
    # Editor/Scripts/xxproject_mcp/diagnostics -> project root is 4 up.
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    log_dir = os.path.join(project_root, "user", "log")
    os.makedirs(log_dir, exist_ok=True)
    _LOG_PATH = os.path.join(log_dir, "xxproject_asset_probe.log")
    with open(_LOG_PATH, "w", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] probe started; pid={os.getpid()}\n")


def _log(msg: str) -> None:
    """Append + flush so the line is on disk before the next risky call."""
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
            pass    # fsync not always available; best effort


def _import_az():
    """Import azlmbr modules. Done once at the start so a failure here
    surfaces before any bus call."""
    import azlmbr
    import azlmbr.asset
    import azlmbr.bus
    return azlmbr


def step1_bus_alive(az):
    """Step 1: prove ``AssetCatalogRequestBus`` is reachable. We don't
    actually need the result; we just need the bus call to NOT crash.
    Use ``GetAssetTypeByDisplayName("Model")`` since it takes a single
    string and returns a Uuid (cheap, no asset I/O)."""
    _log("step1: calling GetAssetTypeByDisplayName('Model')...")
    out = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetTypeByDisplayName", "Model",
    )
    _log(f"step1: OK -- returned {type(out).__name__}: {out!r}")
    return out


def step2_path_to_id(az):
    """Step 2: convert a known asset path -> AssetId. Picks a path that
    SHOULD exist in any default O3DE project; if none of the candidates
    resolves, the test infrastructure is broken (not ``asset_lookup``)."""
    candidates = (
        "objects/groundplane/groundplane_512x512m.azmodel",
        "materials/special/debug_default.azmaterial",
        "objects/_primitives/_box_1x1.fbx",
        "objects/_primitives/_box_1x1.azmodel",
    )
    for path in candidates:
        _log(f"step2: GetAssetIdByPath({path!r})...")
        aid = az.asset.AssetCatalogRequestBus(
            az.bus.Broadcast, "GetAssetIdByPath", path, az.math.Uuid(), False,
        )
        _log(f"step2: returned type={type(aid).__name__}; aid={aid!r}")
        # AssetId is_valid check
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
            _log(f"step2: OK -- '{path}' resolved to a valid AssetId")
            return aid, path
    _log("step2: WARN -- no candidate path resolved; pick a known path manually")
    return None, None


def step3_id_to_info(az, aid):
    """Step 3: ``GetAssetInfoById`` on the AssetId from step 2. This is
    the call most likely to be the V9.9 crash culprit."""
    if aid is None:
        _log("step3: skipped (no AssetId from step 2)")
        return None
    _log("step3: calling GetAssetInfoById...")
    info = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetInfoById", aid,
    )
    _log(f"step3: OK -- returned type={type(info).__name__}")
    return info


def step4_info_fields(info):
    """Step 4: read the fields we care about (assetId / assetType /
    relativePath / sizeBytes). Field access can also crash if the
    object is a partially-constructed proxy."""
    if info is None:
        _log("step4: skipped (no AssetInfo from step 3)")
        return
    for attr in ("assetId", "assetType", "relativePath", "sizeBytes"):
        try:
            v = getattr(info, attr, None)
            _log(f"step4: {attr} -> type={type(v).__name__}; value={v!r}")
        except Exception as exc:    # noqa: BLE001
            _log(f"step4: {attr} ACCESS FAILED -- {type(exc).__name__}: {exc}")


def step5_type_name_one(az, info):
    """Step 5: reverse-lookup ONE asset type name (not the full 20-name
    loop). If this works but step 6 crashes, the loop iteration count
    is the issue."""
    if info is None:
        _log("step5: skipped (no AssetInfo)")
        return
    target = getattr(info, "assetType", None)
    if target is None:
        _log("step5: skipped (no assetType field)")
        return
    _log("step5: calling GetAssetTypeByDisplayName('Model') for compare...")
    candidate = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetTypeByDisplayName", "Model",
    )
    _log(f"step5: candidate type uuid -> {candidate!r}")
    _log(f"step5: target type uuid -> {target!r}")
    _log(f"step5: equal? -> {str(candidate) == str(target)}")


def step6_type_name_loop(az):
    """Step 6: full 20-name reverse loop. If this is what crashes the
    Editor, asset_lookup needs to limit / cache."""
    names = (
        "Model", "Material", "Texture", "Image", "Mesh", "Audio",
        "Sound Bank", "Animation Graph", "Actor", "Motion", "Prefab",
        "Procedural Prefab", "Spawnable", "Script", "Lua Script",
        "Script Canvas", "Font", "Shader", "Render Pipeline", "MaterialType",
    )
    _log(f"step6: iterating {len(names)} names...")
    for i, n in enumerate(names):
        _log(f"step6:   [{i + 1}/{len(names)}] GetAssetTypeByDisplayName({n!r})...")
        result = az.asset.AssetCatalogRequestBus(
            az.bus.Broadcast, "GetAssetTypeByDisplayName", n,
        )
        _log(f"step6:   [{i + 1}/{len(names)}] {n!r} -> {result!r}")
    _log("step6: OK -- loop completed without crash")


def run_all() -> None:
    """Drive every step in order, breaking on first exception."""
    _setup_log()
    try:
        az = _import_az()
        _log(f"imported azlmbr ok; module={az}")
    except Exception as exc:    # noqa: BLE001
        _log(f"import azlmbr FAILED -- {type(exc).__name__}: {exc}")
        _log(traceback.format_exc())
        return

    try:
        step1_bus_alive(az)
        s2_aid, _s2_path = step2_path_to_id(az)
        s3_info = step3_id_to_info(az, s2_aid)
        step4_info_fields(s3_info)
        step5_type_name_one(az, s3_info)
        step6_type_name_loop(az)
        _log("ALL STEPS PASSED -- asset_lookup tool can be safely run.")
    except Exception as exc:    # noqa: BLE001
        _log(f"PROBE STOPPED with exception -- {type(exc).__name__}: {exc}")
        _log(traceback.format_exc())


# exec(open(this_file).read()) entry -- run immediately.
run_all()
