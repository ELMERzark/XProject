"""V10.1 M2 — verify a Lua Script component can be attached to an
entity and bound to ``Gem/Assets/Scripts/Hello.lua`` via its catalog
form ``scripts/hello.lua``.

Two attach paths get exercised so M4 (V9.8 coercer extension for
asset-path-form values) has a known-good baseline:

  Way A — pass the path string directly:
      component_set_property({"path": "Script", "value": "Assets/Scripts/Hello.lua"})
    Expected to FAIL today: V9.8 coercer only matches ``{UUID}:N`` form
    so the value passes through as a plain str → SetComponentProperty
    rejects ("value type cannot be converted").

  Way B — lookup AssetId via GetAssetIdByPath, construct azlmbr.asset.Asset:
      aid = ...AssetCatalogRequestBus.GetAssetIdByPath('assets/scripts/hello.lua')
      asset_obj = az.asset.Asset(aid, type_uuid)
      component_set_property({"path": "Script", "value": <asset_obj>})
    Expected to WORK: this is the same path V9.8 _construct_asset_id
    uses, just driven from a path lookup instead of a UUID literal.

If A fails and B works, V10.2 M4 = teach the coercer to do B for any
``Assets/...`` path string.

Logs to ``user/log/xxproject_lua_attach_probe.log``.

Run from Editor Python Console:
    exec(open(r"<project>/Editor/Scripts/xxproject_mcp/diagnostics/lua_attach_probe.py").read())

Pre-req: ``Assets/Scripts/Hello.lua`` exists AND the lua_asset_probe
passed (asset is in the catalog). Cleanup is NOT performed; the
M2_LuaAttach test entity stays in the scene for inspection.
"""
from __future__ import annotations

import os
import time
import traceback


_LOG_PATH = None
# Catalog path -- gem-internal disk path Gem/Assets/Scripts/Hello.lua
# becomes "scripts/hello.lua" after AP strips "<gemroot>/Assets/"
# prefix and lowercases (compare Gems/StartingPointInput/Assets/Scripts/Input/pressed.lua
# -> "scripts/input/pressed.lua").
_LUA_CATALOG_PATH = "scripts/hello.lua"
_TEST_ENTITY_NAME = "V10_M2_LuaAttach"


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
    """Plain entity at (40, 40, 0) — somewhere off the V9.x test cluster."""
    from xxproject_mcp.tools.entity import entity_create

    _log(f"step1: entity_create {_TEST_ENTITY_NAME}...")
    out = entity_create({
        "name": _TEST_ENTITY_NAME,
        "position": [40.0, 40.0, 0.0],
    })
    _log(f"step1: created → {out}")
    return out["entity_id"]


def step2_add_lua_script_component(entity_id):
    """``component_add`` for ``Lua Script`` (no initial properties yet —
    the property set is the part we want to isolate)."""
    from xxproject_mcp.tools.component import component_add

    _log(f"step2: component_add 'Lua Script' to {entity_id}...")
    out = component_add({
        "entity_id": entity_id,
        "component_type": "Lua Script",
    })
    _log(f"step2: added → {out}")
    return out["component_id"]


def step3a_try_path_string(comp_id):
    """Way A — pass the catalog-form string. V10.2 M4 coercer should
    recognize it (after a regex update for non-Assets-prefixed forms;
    if step3a still fails after the V10.2 M4 update, the bug is the
    coercer being too restrictive, not Hello.lua being missing)."""
    from xxproject_mcp.tools.component import component_set_property

    path_str = _LUA_CATALOG_PATH
    _log(f"step3a: component_set_property Script={path_str!r} (catalog form)...")
    try:
        out = component_set_property({
            "component_id": comp_id,
            "path": "Script",
            "value": path_str,
        })
        _log(f"step3a: UNEXPECTED SUCCESS → {out}")
        _log("step3a: V10.2 M4 coercer worked end-to-end (path -> catalog -> AssetId).")
        return True
    except Exception as exc:    # noqa: BLE001
        _log(f"step3a: EXPECTED FAIL — {type(exc).__name__}: {exc}")
        return False


def step3b_try_constructed_asset(az, comp_id):
    """Way B — lookup AssetId, construct Asset object, pass directly.
    The component_set_property tool's coercer will pass this through
    unchanged since it's not a string."""
    from xxproject_mcp.tools.component import component_set_property

    _log(f"step3b: GetAssetIdByPath({_LUA_CATALOG_PATH!r})...")
    aid = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetIdByPath", _LUA_CATALOG_PATH, az.math.Uuid(), False,
    )
    _log(f"step3b: aid={aid!r}")

    # Validate the AssetId before bothering with the rest.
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
        _log("step3b: ABORT — AssetId invalid; M1 lua_asset_probe should pass first")
        return False

    # Try the Asset(aid, type_uuid) constructor. Type uuid pulled from
    # GetAssetTypeByDisplayName('Lua Script').
    _log("step3b: GetAssetTypeByDisplayName('Lua Script')...")
    type_uuid = az.asset.AssetCatalogRequestBus(
        az.bus.Broadcast, "GetAssetTypeByDisplayName", "Lua Script",
    )
    _log(f"step3b: type_uuid={type_uuid!r}")

    try:
        asset_obj = az.asset.Asset(aid, type_uuid)
        _log(f"step3b: constructed Asset → type={type(asset_obj).__name__}")
    except Exception as exc:    # noqa: BLE001
        _log(f"step3b: Asset() constructor FAILED — {type(exc).__name__}: {exc}")
        _log("step3b: trying alt — Asset(aid) without type")
        try:
            asset_obj = az.asset.Asset(aid)
            _log(f"step3b: constructed (no-type) Asset → {type(asset_obj).__name__}")
        except Exception as exc2:    # noqa: BLE001
            _log(f"step3b: alt constructor also FAILED — {type(exc2).__name__}: {exc2}")
            return False

    _log("step3b: component_set_property Script=<Asset object>...")
    try:
        out = component_set_property({
            "component_id": comp_id,
            "path": "Script",
            "value": asset_obj,
        })
        _log(f"step3b: SUCCESS → {out}")
        return True
    except Exception as exc:    # noqa: BLE001
        _log(f"step3b: FAIL — {type(exc).__name__}: {exc}")
        _log(traceback.format_exc())
        return False


def step4_save_level():
    from xxproject_mcp.tools.level import level_save
    _log("step4: level_save...")
    out = level_save({})
    _log(f"step4: returned → {out}")


def run_all() -> None:
    _setup_log()
    try:
        import azlmbr
        import azlmbr.asset
        import azlmbr.bus
        import azlmbr.math
        _log("imported azlmbr ok")
    except Exception as exc:    # noqa: BLE001
        _log(f"import azlmbr FAILED — {type(exc).__name__}: {exc}")
        return

    try:
        eid = step1_create_entity()
        comp_id = step2_add_lua_script_component(eid)
        a_ok = step3a_try_path_string(comp_id)
        b_ok = step3b_try_constructed_asset(azlmbr, comp_id)
        step4_save_level()
        _log(f"SUMMARY — Way A (path string) {'PASS' if a_ok else 'FAIL'}; "
             f"Way B (constructed Asset) {'PASS' if b_ok else 'FAIL'}")
        if not a_ok and b_ok:
            _log("EXPECTED state — V10.2 M4 = teach the V9.8 coercer to do Way B")
            _log("                 for any 'Assets/...'-shaped string value.")
        elif a_ok:
            _log("BONUS — path strings already work; M4 just needs to confirm + test.")
    except Exception as exc:    # noqa: BLE001
        _log(f"PROBE STOPPED with exception — {type(exc).__name__}: {exc}")
        _log(traceback.format_exc())


run_all()
