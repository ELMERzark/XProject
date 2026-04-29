"""Asset and ScriptCanvas MCP tool handlers for O3DE Editor Python.

These are batch_write tools in mcp_tools.py policy. Current implementation is
dry-run only. Real Editor mutation will land per tool once flow is confirmed.
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath


_ASSET_IMPORT_KINDS = ("model", "texture", "material", "audio", "animation", "scriptcanvas", "scriptevent", "lua", "prefab", "other")
_SCRIPTCANVAS_KINDS = ("scriptcanvas", "scriptevent")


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
        "next_step": "Review the plan; real execution must be wired per tool with explicit approval before assets are written.",
    }


def _not_implemented(operation_id, summary):
    return {
        "operation_id": operation_id,
        "status": "not_implemented",
        "dry_run": False,
        "summary": summary,
        "message": "Real Editor mutation for this tool is intentionally not wired yet. Call again with dry_run=true to review the plan.",
    }


def _validate_assets_path(value, *, field):
    text = str(value or "").strip().replace("\\", "/")
    if not text:
        raise ValueError("{} is required.".format(field))
    if PurePosixPath(text).is_absolute() or ".." in PurePosixPath(text).parts:
        raise ValueError("{} must be a project-relative path without '..'.".format(field))
    if not text.startswith("Assets/"):
        raise ValueError("{} must use the Assets/... path policy.".format(field))
    return text


def handle_asset_import_plan(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}

    items = args.get("items") or []
    if not isinstance(items, list) or not items:
        return _blocked(operation_id, "items must be a non-empty list of asset import descriptors.")

    project_root_path = Path(project_root)
    normalized = []
    missing_sources = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            return _blocked(operation_id, "items[{}] must be an object.".format(index))
        kind = str(item.get("kind") or "").strip().lower()
        if kind not in _ASSET_IMPORT_KINDS:
            return _blocked(
                operation_id,
                "items[{}].kind must be one of: {}.".format(index, ", ".join(_ASSET_IMPORT_KINDS)),
            )
        try:
            destination = _validate_assets_path(item.get("destination"), field="items[{}].destination".format(index))
        except ValueError as exc:
            return _blocked(operation_id, str(exc))
        source_path = str(item.get("source_path") or "").strip().replace("\\", "/")
        if source_path:
            absolute_source = Path(source_path)
            exists = absolute_source.exists() if absolute_source.is_absolute() else (project_root_path / source_path).exists()
            if not exists:
                missing_sources.append(source_path)
        normalized.append({
            "kind": kind,
            "source_path": source_path or None,
            "destination": destination,
            "rename": str(item.get("rename") or "").strip() or None,
            "tags": [str(tag).strip() for tag in (item.get("tags") or []) if str(tag).strip()],
        })

    plan = {
        "items": normalized,
        "missing_sources": missing_sources,
        "asset_path_policy": "Assets/...",
    }
    notes = [
        "Real execution will copy each source into Assets/, then poll AssetProcessor until product asset state is Ready.",
        "Imports never overwrite an existing destination without explicit approval.",
    ]
    if missing_sources:
        notes.append("{} source path(s) could not be located. Real execution will refuse to import these.".format(len(missing_sources)))
    if not dry_run:
        return _not_implemented(operation_id, "Import {} asset(s)".format(len(normalized)))
    return _dry_run_plan(operation_id, "Import {} asset(s)".format(len(normalized)), plan, notes)


def handle_scriptcanvas_generate(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}

    kind = str(args.get("kind") or "scriptcanvas").strip().lower()
    if kind not in _SCRIPTCANVAS_KINDS:
        return _blocked(operation_id, "kind must be scriptcanvas or scriptevent.")
    try:
        target_path = _validate_assets_path(args.get("target_path"), field="target_path")
    except ValueError as exc:
        return _blocked(operation_id, str(exc))
    expected_suffix = ".scriptcanvas" if kind == "scriptcanvas" else ".scriptevents"
    if not target_path.lower().endswith(expected_suffix):
        return _blocked(operation_id, "target_path must end with {} for kind={}.".format(expected_suffix, kind))

    nodes = args.get("nodes") or []
    if not isinstance(nodes, list):
        return _blocked(operation_id, "nodes must be a list of node descriptors when provided.")
    events = args.get("events") or []
    if not isinstance(events, list):
        return _blocked(operation_id, "events must be a list of event descriptors when provided.")

    plan = {
        "kind": kind,
        "target_path": target_path,
        "nodes": nodes,
        "events": events,
        "behavior_context_exposure": str(args.get("behavior_context_exposure") or "none"),
        "owning_module": str(args.get("owning_module") or "").strip() or None,
    }
    notes = [
        "ScriptCanvas / ScriptEvents scaffolding will be generated under Assets/ and processed by AssetProcessor.",
        "BehaviorContext exposure changes must be reviewed by EngineIntegrationAgent per EBus governance.",
    ]
    if not dry_run:
        return _not_implemented(operation_id, "Generate {} {}".format(kind, target_path))
    return _dry_run_plan(operation_id, "Generate {} {}".format(kind, target_path), plan, notes)
