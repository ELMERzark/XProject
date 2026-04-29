"""Read-only MCP tool handlers for O3DE Editor Python.

These handlers run inside O3DE Editor Python 3.10. They never mutate Editor state;
they only inspect project files on disk or call azlmbr read APIs. When azlmbr is
unavailable (e.g. running outside Editor or running before level load), the handler
falls back to a structured ``status=not_available`` response so the caller still sees
what was attempted.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from . import _handles


_PROJECT_LOG_TAIL_DEFAULT = 80
_ASSET_LIST_DEFAULT_LIMIT = 200
_ASSET_LIST_HARD_CAP = 2000


def _ok(operation_id, extras=None):
    body = {"operation_id": operation_id, "status": "ok", "dry_run": True}
    if extras:
        body.update(extras)
    return body


def _not_available(operation_id, reason, extras=None):
    body = {
        "operation_id": operation_id,
        "status": "not_available",
        "dry_run": True,
        "message": reason,
    }
    if extras:
        body.update(extras)
    return body


def _try_import_azlmbr():
    try:
        import azlmbr
        import azlmbr.bus as bus
        import azlmbr.editor as editor
        import azlmbr.legacy.general as general
        return azlmbr, bus, editor, general
    except Exception as exc:
        return None, None, None, str(exc)


def handle_project_read_manifest(payload, project_root, config):
    operation_id = payload.get("operation_id")
    project_root_path = Path(project_root)
    manifest_path = project_root_path / "project.json"
    if not manifest_path.exists():
        return _not_available(
            operation_id,
            "project.json not found at {}.".format(manifest_path.as_posix()),
            {"project_root": str(project_root_path), "manifest_path": str(manifest_path)},
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return _not_available(
            operation_id,
            "failed to parse project.json: {}".format(exc),
            {"manifest_path": str(manifest_path)},
        )
    summary = {
        "project_name": manifest.get("project_name"),
        "version": manifest.get("version"),
        "engine": manifest.get("engine"),
        "engine_version": manifest.get("engine_version"),
        "display_name": manifest.get("display_name"),
        "gem_names": list(manifest.get("gem_names") or []),
    }
    return _ok(
        operation_id,
        {
            "project_root": str(project_root_path),
            "manifest_path": str(manifest_path),
            "summary": summary,
        },
    )


def handle_editor_get_state(payload, project_root, config):
    operation_id = payload.get("operation_id")
    azlmbr, bus, editor, general = _try_import_azlmbr()
    if azlmbr is None:
        return _not_available(
            operation_id,
            "azlmbr is not importable: {}".format(general),
        )
    state = {}
    try:
        state["current_level_name"] = general.get_current_level_name()
    except Exception as exc:
        state["current_level_name"] = None
        state["current_level_name_error"] = str(exc)
    try:
        state["current_level_path"] = general.get_current_level_path()
    except Exception as exc:
        state["current_level_path"] = None
        state["current_level_path_error"] = str(exc)
    try:
        state["is_in_simulation_mode"] = bool(general.is_in_simulation_mode())
    except Exception as exc:
        state["is_in_simulation_mode"] = None
        state["simulation_mode_error"] = str(exc)
    try:
        state["editor_python_version"] = "{}.{}".format(*__import__("sys").version_info[:2])
    except Exception:
        pass
    return _ok(operation_id, {"editor_state": state})


def handle_entity_list(payload, project_root, config):
    operation_id = payload.get("operation_id")
    args = payload.get("arguments") or {}
    name_filter = str(args.get("name_filter") or "").strip()
    limit = int(args.get("limit") or 200)
    if limit <= 0 or limit > 5000:
        limit = 200

    azlmbr, bus, editor, general = _try_import_azlmbr()
    if azlmbr is None:
        return _not_available(
            operation_id,
            "azlmbr is not importable: {}".format(general),
            {"name_filter": name_filter, "limit": limit},
        )

    try:
        search_filter = azlmbr.entity.SearchFilter()
        search_filter.names = [name_filter] if name_filter else ["*"]
        entity_ids = azlmbr.entity.SearchBus(bus.Broadcast, "SearchEntities", search_filter) or []
    except Exception as exc:
        return _not_available(
            operation_id,
            "SearchEntities failed: {}".format(exc),
            {"name_filter": name_filter, "limit": limit},
        )

    entities = []
    truncated = False
    for index, entity_id in enumerate(entity_ids):
        if index >= limit:
            truncated = True
            break
        handle = _handles.register_entity(entity_id) or str(entity_id)
        try:
            name = editor.EditorEntityInfoRequestBus(bus.Event, "GetName", entity_id)
        except Exception:
            name = None
        try:
            parent_id = editor.EditorEntityInfoRequestBus(bus.Event, "GetParent", entity_id)
            parent_handle = _handles.register_entity(parent_id) or str(parent_id)
        except Exception:
            parent_handle = None
        entities.append({"entity_handle": handle, "name": name, "parent_handle": parent_handle})

    return _ok(
        operation_id,
        {
            "name_filter": name_filter or "*",
            "limit": limit,
            "total_matches": len(entity_ids),
            "returned": len(entities),
            "truncated": truncated,
            "entities": entities,
        },
    )


def handle_component_describe(payload, project_root, config):
    operation_id = payload.get("operation_id")
    args = payload.get("arguments") or {}
    component_name = str(args.get("component_name") or "").strip()
    if not component_name:
        return {
            "operation_id": operation_id,
            "status": "blocked",
            "dry_run": True,
            "message": "component_name is required.",
        }
    azlmbr, bus, editor, general = _try_import_azlmbr()
    if azlmbr is None:
        return _not_available(
            operation_id,
            "azlmbr is not importable: {}".format(general),
            {"component_name": component_name},
        )
    try:
        type_ids = editor.EditorComponentAPIBus(
            bus.Broadcast, "FindComponentTypeIdsByEntityType", [component_name], 0
        ) or []
    except Exception as exc:
        return _not_available(
            operation_id,
            "FindComponentTypeIdsByEntityType failed: {}".format(exc),
            {"component_name": component_name},
        )
    if not type_ids:
        return _ok(
            operation_id,
            {
                "component_name": component_name,
                "type_ids": [],
                "message": "No component type id found. Component may live in a different EntityType (Level/UI) or be unregistered.",
            },
        )
    type_id_strs = [str(value) for value in type_ids]
    try:
        type_names = editor.EditorComponentAPIBus(bus.Broadcast, "FindComponentTypeNames", type_ids) or []
    except Exception:
        type_names = []
    return _ok(
        operation_id,
        {
            "component_name": component_name,
            "type_ids": type_id_strs,
            "type_names": list(type_names),
            "next_step": "Use the first type_id with o3de_component_add to attach this component to an entity.",
        },
    )


def handle_asset_list(payload, project_root, config):
    operation_id = payload.get("operation_id")
    args = payload.get("arguments") or {}
    relative_root = str(args.get("relative_root") or "Assets").strip().replace("\\", "/").lstrip("/")
    extension_filter = [str(item).lower().lstrip(".") for item in (args.get("extensions") or []) if str(item).strip()]
    limit = int(args.get("limit") or _ASSET_LIST_DEFAULT_LIMIT)
    if limit <= 0 or limit > _ASSET_LIST_HARD_CAP:
        limit = _ASSET_LIST_DEFAULT_LIMIT

    if ".." in relative_root.split("/"):
        return {
            "operation_id": operation_id,
            "status": "blocked",
            "dry_run": True,
            "message": "relative_root must not contain '..'.",
        }

    project_root_path = Path(project_root)
    target = project_root_path / relative_root
    if not target.exists() or not target.is_dir():
        return _not_available(
            operation_id,
            "asset path not found: {}".format(target.as_posix()),
            {"target_path": str(target), "relative_root": relative_root},
        )

    files = []
    truncated = False
    total_seen = 0
    for path in target.rglob("*"):
        if not path.is_file():
            continue
        total_seen += 1
        suffix = path.suffix.lower().lstrip(".")
        if extension_filter and suffix not in extension_filter:
            continue
        try:
            relative = path.relative_to(project_root_path).as_posix()
        except ValueError:
            relative = path.as_posix()
        files.append({"relative_path": relative, "extension": suffix, "size_bytes": path.stat().st_size})
        if len(files) >= limit:
            truncated = True
            break

    return _ok(
        operation_id,
        {
            "relative_root": relative_root,
            "extension_filter": extension_filter,
            "limit": limit,
            "total_seen": total_seen,
            "returned": len(files),
            "truncated": truncated,
            "files": files,
        },
    )


def handle_log_read(payload, project_root, config):
    operation_id = payload.get("operation_id")
    args = payload.get("arguments") or {}
    log_name = str(args.get("log_name") or "editor_mcp_runtime").strip()
    tail_lines = int(args.get("tail_lines") or _PROJECT_LOG_TAIL_DEFAULT)
    if tail_lines <= 0 or tail_lines > 1000:
        tail_lines = _PROJECT_LOG_TAIL_DEFAULT

    project_root_path = Path(project_root)
    candidates = {
        "editor_mcp_runtime": project_root_path / "maf" / "mcp" / "editor_mcp_runtime.log",
        "editor": project_root_path / "user" / "log" / "Editor.log",
        "asset_processor": project_root_path / "user" / "log" / "AP_GUI.log",
        "game_launcher": project_root_path / "user" / "log" / "Game.log",
    }
    log_path = candidates.get(log_name)
    if log_path is None:
        return {
            "operation_id": operation_id,
            "status": "blocked",
            "dry_run": True,
            "message": "Unknown log_name. Allowed: {}.".format(", ".join(sorted(candidates.keys()))),
        }
    if not log_path.exists():
        return _not_available(
            operation_id,
            "log file not found: {}".format(log_path.as_posix()),
            {"log_name": log_name, "log_path": str(log_path)},
        )

    try:
        with log_path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            file_size = handle.tell()
            block = 4096
            data = b""
            while file_size > 0 and data.count(b"\n") <= tail_lines:
                step = block if file_size >= block else file_size
                file_size -= step
                handle.seek(file_size)
                data = handle.read(step) + data
        text = data.decode("utf-8", errors="replace")
    except Exception as exc:
        return _not_available(
            operation_id,
            "failed to read log: {}".format(exc),
            {"log_name": log_name, "log_path": str(log_path)},
        )

    lines = text.splitlines()
    tail = lines[-tail_lines:] if len(lines) > tail_lines else lines
    return _ok(
        operation_id,
        {
            "log_name": log_name,
            "log_path": str(log_path),
            "tail_lines_requested": tail_lines,
            "tail_lines_returned": len(tail),
            "read_at": datetime.now().isoformat(timespec="seconds"),
            "lines": tail,
        },
    )
