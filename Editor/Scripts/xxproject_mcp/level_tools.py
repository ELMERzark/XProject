"""Level, prefab, encounter, and lighting MCP tool handlers for O3DE Editor Python.

Mix of low_risk_write (prefab_create, level_save) and batch_write tools
(level_blockout_generate, encounter_place, lighting_setup). Real execution paths
are wired for level_save (with approved gate) and prefab_create (with save_asset
gate). Blockout / encounter / lighting remain dry-run only because their
preset-to-component mapping depends on per-project conventions.
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath

from . import _handles


_ALLOWED_BLOCKOUT_STYLES = ("graybox", "whitebox", "voxel", "marker")


def _blocked(operation_id, message):
    return {
        "operation_id": operation_id,
        "status": "blocked",
        "dry_run": True,
        "message": message,
    }


def _dry_run_plan(operation_id, summary, plan, notes):
    return {
        "operation_id": operation_id,
        "status": "dry_run_ok",
        "dry_run": True,
        "summary": summary,
        "plan": plan,
        "notes": notes,
        "next_step": "Review the plan and confirm any save_asset / save_level requests before a real-execute call is wired.",
    }


def _executed(operation_id, summary, payload):
    body = {
        "operation_id": operation_id,
        "status": "executed",
        "dry_run": False,
        "summary": summary,
    }
    body.update(payload or {})
    return body


def _execute_failed(operation_id, summary, message, extras=None):
    body = {
        "operation_id": operation_id,
        "status": "execute_failed",
        "dry_run": False,
        "summary": summary,
        "message": message,
    }
    if extras:
        body.update(extras)
    return body


def _editor_unavailable(operation_id, summary, reason):
    return {
        "operation_id": operation_id,
        "status": "not_available",
        "dry_run": False,
        "summary": summary,
        "message": "azlmbr is not importable: {}".format(reason),
    }


def _not_implemented(operation_id, summary):
    return {
        "operation_id": operation_id,
        "status": "not_implemented",
        "dry_run": False,
        "summary": summary,
        "message": "Real Editor mutation for this tool is intentionally not wired yet. Call again with dry_run=true to review the plan.",
    }


def _try_import_azlmbr_basic():
    try:
        import azlmbr
        import azlmbr.bus as bus
        return azlmbr, bus, None
    except Exception as exc:
        return None, None, str(exc)


def _try_import_general():
    try:
        import azlmbr.legacy.general as general
        return general, None
    except Exception as exc:
        return None, str(exc)


def _try_import_prefab():
    try:
        import azlmbr.prefab as prefab
        return prefab, None
    except Exception as exc:
        return None, str(exc)


def _outcome_ok(outcome):
    if outcome is None:
        return False
    if hasattr(outcome, "IsSuccess"):
        try:
            return bool(outcome.IsSuccess())
        except Exception:
            return False
    return True


def _outcome_value(outcome):
    if outcome is None:
        return None
    if hasattr(outcome, "GetValue"):
        try:
            return outcome.GetValue()
        except Exception:
            return None
    return outcome


def _outcome_error(outcome):
    if outcome is None:
        return ""
    if hasattr(outcome, "GetError"):
        try:
            return str(outcome.GetError())
        except Exception:
            return ""
    return ""


def _validate_assets_path(value, *, field, allow_empty=False):
    text = str(value or "").strip().replace("\\", "/")
    if not text:
        if allow_empty:
            return ""
        raise ValueError("{} is required.".format(field))
    if PurePosixPath(text).is_absolute() or ".." in PurePosixPath(text).parts:
        raise ValueError("{} must be a project-relative path without '..'.".format(field))
    if not text.startswith("Assets/"):
        raise ValueError("{} must use the Assets/... path policy.".format(field))
    return text


def handle_prefab_create(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}

    entity_handles = [str(item).strip() for item in (args.get("entity_ids") or []) if str(item).strip()]
    if not entity_handles:
        return _blocked(operation_id, "entity_ids must be a non-empty list of entity handles.")
    try:
        prefab_path = _validate_assets_path(args.get("prefab_path"), field="prefab_path")
    except ValueError as exc:
        return _blocked(operation_id, str(exc))
    if not prefab_path.lower().endswith(".prefab"):
        return _blocked(operation_id, "prefab_path must end with .prefab.")

    save_asset = bool(args.get("save_asset", False))
    approved = bool(args.get("approved", False))

    plan = {
        "entity_handles": entity_handles,
        "prefab_path": prefab_path,
        "save_asset": save_asset,
    }
    notes = ["Real execution will use prefab.PrefabPublicRequestBus 'CreatePrefabInMemory' or 'CreatePrefabAndSaveToDisk'."]
    if save_asset:
        notes.append("save_asset=True writes to disk and requires approved=True after dry-run review.")
    if dry_run:
        return _dry_run_plan(operation_id, "Create prefab {}".format(prefab_path), plan, notes)

    if save_asset and not approved:
        return _blocked(operation_id, "Saving the prefab to disk requires arguments.approved=True after dry-run review.")

    azlmbr, bus, basic_reason = _try_import_azlmbr_basic()
    if azlmbr is None:
        return _editor_unavailable(operation_id, "Create prefab", basic_reason)
    prefab, prefab_reason = _try_import_prefab()
    if prefab is None:
        return _editor_unavailable(operation_id, "Create prefab", prefab_reason)

    resolved_entities = []
    missing = []
    for handle in entity_handles:
        entity_id = _handles.resolve_entity(handle)
        if entity_id is None:
            missing.append(handle)
        else:
            resolved_entities.append(entity_id)
    if missing:
        return _execute_failed(
            operation_id,
            "Create prefab",
            "Could not resolve entity handles: {}.".format(", ".join(missing)),
        )

    project_root_path = Path(project_root)
    if save_asset:
        absolute_path = (project_root_path / prefab_path).resolve()
        method_name = "CreatePrefabAndSaveToDisk"
        method_path = str(absolute_path)
    else:
        method_name = "CreatePrefabInMemory"
        method_path = prefab_path

    try:
        outcome = prefab.PrefabPublicRequestBus(bus.Broadcast, method_name, resolved_entities, method_path)
    except Exception as exc:
        return _execute_failed(operation_id, "Create prefab", "{} raised: {}".format(method_name, exc))
    if not _outcome_ok(outcome):
        return _execute_failed(
            operation_id,
            "Create prefab",
            _outcome_error(outcome) or "{} outcome reported failure.".format(method_name),
        )
    container_entity_id = _outcome_value(outcome)
    container_handle = _handles.register_entity(container_entity_id)
    return _executed(
        operation_id,
        "Create prefab {}".format(prefab_path),
        {
            "method": method_name,
            "prefab_path": prefab_path,
            "saved_to_disk": save_asset,
            "container_entity_handle": container_handle,
            "source_entity_handles": entity_handles,
        },
    )


def handle_level_save(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}
    approved = bool(args.get("approved", False))
    plan = {
        "approved": approved,
        "level_name_hint": str(args.get("level_name") or "").strip() or None,
    }
    notes = [
        "Real execution will use azlmbr.legacy.general.save_level().",
        "Saving the level rewrites authoritative scene data; approval must be explicit even when dry_run=False.",
    ]
    if dry_run:
        return _dry_run_plan(operation_id, "Save current level", plan, notes)

    if not approved:
        return _blocked(operation_id, "Saving the level requires arguments.approved=True after dry-run review.")

    general, general_reason = _try_import_general()
    if general is None:
        return _editor_unavailable(operation_id, "Save level", general_reason)
    try:
        level_name_before = general.get_current_level_name()
    except Exception:
        level_name_before = None
    try:
        general.save_level()
    except Exception as exc:
        return _execute_failed(operation_id, "Save level", "save_level raised: {}".format(exc))
    return _executed(
        operation_id,
        "Save current level",
        {"level_name": level_name_before},
    )


def handle_level_blockout_generate(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}

    level_name = str(args.get("level") or "").strip()
    style = str(args.get("style") or "graybox").strip().lower()
    if not level_name:
        return _blocked(operation_id, "level is required.")
    if style not in _ALLOWED_BLOCKOUT_STYLES:
        return _blocked(operation_id, "style must be one of: {}.".format(", ".join(_ALLOWED_BLOCKOUT_STYLES)))

    rooms = args.get("rooms") or []
    if not isinstance(rooms, list):
        return _blocked(operation_id, "rooms must be a list of room descriptors when provided.")

    asset_path_policy = str(args.get("asset_path_policy") or "Assets/...")
    plan = {
        "level": level_name,
        "style": style,
        "rooms": rooms,
        "asset_path_policy": asset_path_policy,
        "create_level_if_missing": bool(args.get("create_level_if_missing", False)),
    }
    notes = [
        "Each room descriptor should declare bounds, doorways, and gameplay markers; missing fields will be reported by real execution.",
        "Real execution must compose entity_create + component_add calls per room. The blockout style picks WhiteBox / mesh / marker components.",
    ]
    if dry_run:
        return _dry_run_plan(operation_id, "Generate {} blockout for {}".format(style, level_name), plan, notes)
    return _not_implemented(operation_id, "Generate {} blockout for {}".format(style, level_name))


def handle_encounter_place(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}

    encounters = args.get("encounters") or []
    if not isinstance(encounters, list) or not encounters:
        return _blocked(operation_id, "encounters must be a non-empty list of encounter descriptors.")

    normalized = []
    for index, encounter in enumerate(encounters):
        if not isinstance(encounter, dict):
            return _blocked(operation_id, "encounter[{}] must be an object.".format(index))
        kind = str(encounter.get("kind") or "").strip().lower()
        if kind not in ("enemy", "trigger", "cover", "reward", "checkpoint", "marker"):
            return _blocked(
                operation_id,
                "encounter[{}].kind must be enemy/trigger/cover/reward/checkpoint/marker.".format(index),
            )
        position = encounter.get("position")
        if position is not None and (not isinstance(position, list) or len(position) != 3):
            return _blocked(operation_id, "encounter[{}].position must be a [x, y, z] list.".format(index))
        normalized.append({
            "kind": kind,
            "name": str(encounter.get("name") or "").strip() or None,
            "position": position,
            "prefab_path": str(encounter.get("prefab_path") or "").strip() or None,
            "tuning": encounter.get("tuning"),
        })

    plan = {
        "level": str(args.get("level") or "").strip() or None,
        "encounters": normalized,
    }
    notes = [
        "Encounter placement is a batch_write tool; real execution should compose entity_create + component_add per encounter.",
        "Prefab references should be Assets/ paths; missing prefabs are flagged by real execution rather than guessed.",
    ]
    if dry_run:
        return _dry_run_plan(operation_id, "Place {} encounters".format(len(normalized)), plan, notes)
    return _not_implemented(operation_id, "Place {} encounters".format(len(normalized)))


def handle_lighting_setup(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}

    preset = str(args.get("preset") or "").strip().lower()
    allowed_presets = ("default", "interior_warm", "exterior_day", "exterior_night", "moody_dark", "custom")
    if preset and preset not in allowed_presets:
        return _blocked(operation_id, "preset must be one of: {}.".format(", ".join(allowed_presets)))

    components = args.get("components") or []
    if not isinstance(components, list):
        return _blocked(operation_id, "components must be a list of lighting component descriptors when provided.")

    plan = {
        "level": str(args.get("level") or "").strip() or None,
        "preset": preset or "default",
        "components": components,
        "post_process_overrides": args.get("post_process_overrides") or {},
    }
    notes = [
        "Real execution will add level components such as Global Skylight (IBL), Directional Light, Exposure Control, and HDR Color Grading via EditorLevelComponentAPIBus.",
        "Existing lighting components on the level will be reported but not modified without explicit approval.",
        "The preset-to-component mapping depends on which Atom feature gems are enabled in this project; this is intentionally left as dry-run.",
    ]
    if dry_run:
        return _dry_run_plan(operation_id, "Apply lighting preset {}".format(plan["preset"]), plan, notes)
    return _not_implemented(operation_id, "Apply lighting preset {}".format(plan["preset"]))
