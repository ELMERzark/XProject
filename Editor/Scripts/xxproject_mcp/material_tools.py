"""Material MCP tools for O3DE Editor Python.

This module intentionally keeps execution conservative. Dry-run validates request
shape and reports what the Editor Python + Atom Material implementation should do.
Actual Atom Material API calls will be filled in once the exact project material
workflow is confirmed in Editor.
"""

from __future__ import annotations

from pathlib import Path

VALID_TARGET_SCOPES = {"agent_decides", "source_asset", "material_variant", "entity_instance"}


def _require_assets_path(material_asset):
    normalized = str(material_asset or "").replace("\\", "/")
    if not normalized.startswith("Assets/"):
        raise ValueError("material_asset must use Assets/... source asset path")
    return normalized


def _source_path_exists(project_root, assets_path):
    source_path = Path(project_root) / assets_path
    return source_path.exists(), source_path


def _validate_changes(changes):
    if not isinstance(changes, list) or not changes:
        raise ValueError("changes must be a non-empty list")
    for change in changes:
        if not str(change.get("property_path") or "").strip():
            raise ValueError("each change requires property_path")


def handle_material_set_properties(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    approved = bool(payload.get("approved", False))
    args = payload.get("arguments") or {}

    material_asset = _require_assets_path(args.get("material_asset"))
    target_scope = args.get("target_scope", "agent_decides")
    if target_scope not in VALID_TARGET_SCOPES:
        raise ValueError("invalid target_scope: {}".format(target_scope))
    changes = args.get("changes") or []
    _validate_changes(changes)

    exists, source_path = _source_path_exists(project_root, material_asset)
    save_asset = bool(args.get("save_asset", False))
    create_variant = bool(args.get("create_variant", True))

    notes = []
    if target_scope == "agent_decides":
        notes.append("Owning agent must confirm old material usage before execution.")
    if create_variant:
        notes.append("Execution should create or target a material variant before applying changes.")
    if save_asset and not approved:
        return {
            "operation_id": operation_id,
            "status": "needs_human_approval",
            "dry_run": dry_run,
            "message": "save_asset=True requires approved=True after human review.",
            "material_asset": material_asset,
            "source_path": str(source_path),
            "source_exists": exists,
            "notes": notes,
        }

    if dry_run:
        return {
            "operation_id": operation_id,
            "status": "dry_run_ok" if exists else "dry_run_missing_asset",
            "dry_run": True,
            "material_asset": material_asset,
            "source_path": str(source_path),
            "source_exists": exists,
            "target_scope": target_scope,
            "editor_api": "Editor Python API + Atom Material API",
            "changes": changes,
            "notes": notes,
            "next_step": "Review this report, confirm target material strategy, then call again with dry_run=false and approved=true if saving is needed.",
        }

    if not bool(config.get("allow_execute_without_approval", False)) and not approved:
        return {
            "operation_id": operation_id,
            "status": "blocked",
            "dry_run": False,
            "message": "Non-dry-run material edits require approved=True.",
        }

    return {
        "operation_id": operation_id,
        "status": "not_implemented",
        "dry_run": False,
        "message": "Real Atom Material API mutation is intentionally not wired yet. Dry-run path is ready.",
        "material_asset": material_asset,
        "changes": changes,
    }