"""V10.1 M2 -- verify a Lua Script component can be attached to an
entity and bound to ``Gem/Assets/Scripts/Hello.lua`` via its catalog
form ``scripts/hello.lua``.

SAFETY: ALL destructive steps run inside MAF_Probe_Sandbox level
(via _sandbox.probe_sandbox) so the user's working level is never
touched. Even if every step fails or this probe crashes mid-run,
the original level on disk is untouched.

Two attach paths get exercised so V10.2 M4 (V9.8 coercer extension
for asset-path-form values) has a known-good baseline:

  Way A -- pass the catalog-form string directly:
      component_set_property({"path": "Script", "value": "scripts/hello.lua"})
    Today's V10.2 M4 coercer regex (^[Aa]ssets/) won't match this form;
    expected to FAIL until the regex is broadened (V10.2 M4.1).

  Way B -- lookup AssetId via GetAssetIdByPath, construct azlmbr.asset.Asset:
      aid = ...AssetCatalogRequestBus.GetAssetIdByPath('scripts/hello.lua')
      asset_obj = az.asset.Asset(aid, type_uuid)
      component_set_property({"path": "Script", "value": <asset_obj>})
    Expected to WORK: this is the same path V9.8 _construct_asset_id
    uses, just driven from a path lookup instead of a UUID literal.

If A fails and B works, the V10.2 M4.1 fix is mechanical: extend the
coercer to recognize bare lowercase ``<...>.lua`` / ``.scriptevents``
catalog paths and do the GetAssetIdByPath lookup the same way.

Logs to ``user/log/xxproject_lua_attach_probe.log``.

Run from Editor Python Console:
    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/lua_attach_probe.py").read())

Pre-req: Hello.lua at Gem/Assets/Scripts/ (commit ea2c044) AND the
lua_asset_probe passed (asset is in the catalog).
"""
from __future__ import annotations

import os
import time
import traceback


_LOG_PATH = None
_LUA_CATALOG_PATH = "scripts/hello.luac"    # AP-compiled product path, not source .lua
_TEST_ENTITY_NAME = "V10_M2_LuaAttach"


def _setup_log():
    global _LOG_PATH
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        import xxproject_mcp as _pkg
        here = os.path.join(os.path.dirname(os.path.abspath(_pkg.__file__)), 'diagnostics')
    project_root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    log_dir = os.path.join(project_root, "user", "log")
    os.makedirs(log_dir, exist_ok=True)
    _LOG_PATH = os.path.join(log_dir, "xxproject_lua_attach_probe.log")
    with open(_LOG_PATH, "w", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] lua attach probe started; pid={os.getpid()}\n")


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


def step1_create_entity():
    """Plain entity at (40, 40, 0) inside the sandbox level."""
    from xxproject_mcp.tools.entity import entity_create

    _log(f"step1: entity_create {_TEST_ENTITY_NAME}...")
    out = entity_create({
        "name": _TEST_ENTITY_NAME,
        "position": [40.0, 40.0, 0.0],
    })
    _log(f"step1: created -> {out}")
    return out["entity_id"]


def step2_add_lua_script_component(entity_id):
    """component_add for 'Lua Script' (no initial properties yet)."""
    from xxproject_mcp.tools.component import component_add

    _log(f"step2: component_add 'Lua Script' to {entity_id}...")
    out = component_add({
        "entity_id": entity_id,
        "component_type": "Lua Script",
    })
    _log(f"step2: added -> {out}")
    return out["component_id"]


def step3a_try_path_string(comp_id):
    """Way A -- catalog-form string. V10.2 M4 coercer recognition test."""
    from xxproject_mcp.tools.component import component_set_property

    path_str = _LUA_CATALOG_PATH
    _log(f"step3a: component_set_property Script={path_str!r} (catalog form)...")
    try:
        out = component_set_property({
            "component_id": comp_id,
            "path": "Script",
            "value": path_str,
        })
        _log(f"step3a: SUCCESS -> {out}")
        _log("step3a: V10.2 M4 coercer worked end-to-end (path -> catalog -> AssetId).")
        return True
    except Exception as exc:    # noqa: BLE001
        _log(f"step3a: FAIL -- {type(exc).__name__}: {exc}")
        return False


def step3b_try_constructed_asset(az, comp_id):
    """Way B -- manual GetAssetIdByPath + Asset(aid, type) constructor.
    The component_set_property tool's coercer passes objects through unchanged."""
    from xxproject_mcp.tools.component import component_set_property

    _log(f"step3b: GetAssetIdByPath({_LUA_CATALOG_PATH!r})...")
    aid = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetIdByPath", _LUA_CATALOG_PATH, az.math.Uuid(), False,
    )
    _log(f"step3b: aid={aid!r}")

    is_valid = False
    for fn_name in ("is_valid", "IsValid"):
        fn = getattr(aid, fn_name, None)
        if callable(fn):
            try:
                is_valid = bool(fn())
                break
            except Exception:    # noqa: BLE001
                pass
    if not is_valid:
        _log("step3b: ABORT -- AssetId invalid; M1 lua_asset_probe should pass first")
        return False

    _log("step3b: GetAssetTypeByDisplayName('Lua Script')...")
    type_uuid = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetTypeByDisplayName", "Lua Script",
    )
    _log(f"step3b: type_uuid={type_uuid!r}")

    try:
        asset_obj = az.asset.Asset(aid, type_uuid)
        _log(f"step3b: constructed Asset -> type={type(asset_obj).__name__}")
    except Exception as exc:    # noqa: BLE001
        _log(f"step3b: Asset() constructor FAILED -- {type(exc).__name__}: {exc}")
        _log("step3b: trying alt -- Asset(aid) without type")
        try:
            asset_obj = az.asset.Asset(aid)
            _log(f"step3b: constructed (no-type) Asset -> {type(asset_obj).__name__}")
        except Exception as exc2:    # noqa: BLE001
            _log(f"step3b: alt constructor also FAILED -- {type(exc2).__name__}: {exc2}")
            return False

    _log("step3b: component_set_property Script=<Asset object>...")
    try:
        out = component_set_property({
            "component_id": comp_id,
            "path": "Script",
            "value": asset_obj,
        })
        _log(f"step3b: SUCCESS -> {out}")
        return True
    except Exception as exc:    # noqa: BLE001
        _log(f"step3b: FAIL -- {type(exc).__name__}: {exc}")
        _log(traceback.format_exc())
        return False


def run_all() -> None:
    _setup_log()
    try:
        import azlmbr
        import azlmbr.asset
        import azlmbr.bus
        import azlmbr.math
        _log("imported azlmbr ok")
    except Exception as exc:    # noqa: BLE001
        _log(f"import azlmbr FAILED -- {type(exc).__name__}: {exc}")
        return

    from xxproject_mcp.diagnostics._sandbox import probe_sandbox

    a_ok = False
    b_ok = False
    with probe_sandbox(_log) as sb:
        if not sb.entered:
            _log("ABORT -- sandbox not entered; refusing to run destructive steps")
            return
        try:
            eid = step1_create_entity()
            comp_id = step2_add_lua_script_component(eid)
            a_ok = step3a_try_path_string(comp_id)
            b_ok = step3b_try_constructed_asset(azlmbr, comp_id)
        except Exception as exc:    # noqa: BLE001
            _log(f"PROBE STOPPED with exception -- {type(exc).__name__}: {exc}")
            _log(traceback.format_exc())

    # Original level is restored by the context manager (success OR failure).
    _log(f"SUMMARY -- Way A (catalog string) {'PASS' if a_ok else 'FAIL'}; "
         f"Way B (constructed Asset) {'PASS' if b_ok else 'FAIL'}")
    if not a_ok and b_ok:
        _log("EXPECTED -- V10.2 M4.1 candidate: extend coercer to accept")
        _log("            bare catalog-form paths (scripts/hello.lua), not")
        _log("            just Assets/<...>-prefixed forms.")
    elif a_ok:
        _log("BONUS -- catalog-form strings already work via V10.2 M4 coercer.")


run_all()
