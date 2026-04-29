"""Entity and component MCP tool handlers for O3DE Editor Python.

These tools are low_risk_write in mcp_tools.py policy. The dry-run path performs
shape validation; the execute path drives real azlmbr Editor APIs:

- entity_create: editor.ToolsApplicationRequestBus CreateNewEntity / CreateNewEntityAtPosition,
  followed by SetName and optional FindComponentTypeIdsByEntityType + AddComponentsOfType.
- entity_rename: editor.EditorEntityAPIBus SetName.
- component_add: editor.EditorComponentAPIBus FindComponentTypeIdsByEntityType + AddComponentsOfType.
- component_set_property: editor.EditorComponentAPIBus SetComponentProperty.
"""

from __future__ import annotations

from . import _handles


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
        "next_step": "Review the plan, then call again with dry_run=false to execute.",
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


def _try_import_azlmbr():
    try:
        import azlmbr
        import azlmbr.bus as bus
        import azlmbr.editor as editor
        return azlmbr, bus, editor, None
    except Exception as exc:
        return None, None, None, str(exc)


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


def _require_string(args, key):
    value = str(args.get(key) or "").strip()
    if not value:
        raise ValueError("{} is required.".format(key))
    return value


def _resolve_component_type_ids(editor, bus, component_name, component_type_id):
    if component_type_id:
        return [component_type_id], None
    type_ids = editor.EditorComponentAPIBus(
        bus.Broadcast, "FindComponentTypeIdsByEntityType", [component_name], 0
    ) or []
    if not type_ids:
        return [], "No component type id found for {}; check that the owning Gem is enabled and the name matches the registered component.".format(component_name)
    return type_ids, None


def handle_entity_create(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}
    try:
        name = _require_string(args, "name")
    except ValueError as exc:
        return _blocked(operation_id, str(exc))

    parent_handle = str(args.get("parent_entity_id") or "").strip() or None
    position = args.get("position") or None
    components = [str(item).strip() for item in (args.get("components") or []) if str(item).strip()]
    if position is not None and (not isinstance(position, list) or len(position) != 3):
        return _blocked(operation_id, "position must be a list [x, y, z] of three numbers.")

    plan = {
        "name": name,
        "parent_entity_handle": parent_handle,
        "position": position,
        "components_to_attach": components,
    }
    notes = []
    if components:
        notes.append("Each component_name will be resolved via FindComponentTypeIdsByEntityType before AddComponentsOfType.")
    if parent_handle is None:
        notes.append("Parent is unset; entity will be created at the level root.")
    if position is None:
        notes.append("Position is unset; CreateNewEntity will use the default location.")

    if dry_run:
        return _dry_run_plan(operation_id, "Create entity {}".format(name), plan, notes)

    azlmbr, bus, editor, reason = _try_import_azlmbr()
    if azlmbr is None:
        return _editor_unavailable(operation_id, "Create entity {}".format(name), reason)

    parent_id = azlmbr.entity.EntityId()
    if parent_handle:
        resolved = _handles.resolve_entity(parent_handle)
        if resolved is None:
            return _execute_failed(
                operation_id,
                "Create entity {}".format(name),
                "Could not resolve parent entity handle {}.".format(parent_handle),
            )
        parent_id = resolved

    try:
        if position is not None:
            vec = azlmbr.math.Vector3(float(position[0]), float(position[1]), float(position[2]))
            new_entity_id = editor.ToolsApplicationRequestBus(
                bus.Broadcast, "CreateNewEntityAtPosition", vec, parent_id
            )
        else:
            new_entity_id = editor.ToolsApplicationRequestBus(
                bus.Broadcast, "CreateNewEntity", parent_id
            )
    except Exception as exc:
        return _execute_failed(operation_id, "Create entity {}".format(name), "CreateNewEntity raised: {}".format(exc))

    if new_entity_id is None or (hasattr(new_entity_id, "IsValid") and not new_entity_id.IsValid()):
        return _execute_failed(operation_id, "Create entity {}".format(name), "CreateNewEntity returned an invalid EntityId.")

    handle = _handles.register_entity(new_entity_id)

    rename_warning = None
    try:
        editor.EditorEntityAPIBus(bus.Event, "SetName", new_entity_id, name)
    except Exception as exc:
        rename_warning = "SetName failed after creation: {}".format(exc)

    component_results = []
    for comp_name in components:
        type_ids, find_error = _resolve_component_type_ids(editor, bus, comp_name, None)
        if find_error:
            component_results.append({"component_name": comp_name, "status": "type_not_found", "message": find_error})
            continue
        try:
            outcome = editor.EditorComponentAPIBus(
                bus.Broadcast, "AddComponentsOfType", new_entity_id, [type_ids[0]]
            )
        except Exception as exc:
            component_results.append({"component_name": comp_name, "status": "add_failed", "message": str(exc)})
            continue
        if not _outcome_ok(outcome):
            component_results.append({
                "component_name": comp_name,
                "status": "add_outcome_failed",
                "message": _outcome_error(outcome) or "AddComponentsOfType outcome reported failure.",
            })
            continue
        added_pairs = _outcome_value(outcome) or []
        component_handles = []
        for pair in added_pairs:
            comp_handle = _handles.register_component(pair)
            if comp_handle:
                component_handles.append(comp_handle)
        component_results.append({
            "component_name": comp_name,
            "status": "added",
            "type_id": str(type_ids[0]),
            "component_handles": component_handles,
        })

    return _executed(
        operation_id,
        "Create entity {}".format(name),
        {
            "entity_handle": handle,
            "entity_name": name,
            "rename_warning": rename_warning,
            "components": component_results,
        },
    )


def handle_entity_rename(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}
    try:
        entity_handle = _require_string(args, "entity_id")
        new_name = _require_string(args, "new_name")
    except ValueError as exc:
        return _blocked(operation_id, str(exc))
    plan = {"entity_handle": entity_handle, "new_name": new_name}
    notes = ["Real execution will use editor.EditorEntityAPIBus(bus.Event, 'SetName', entity_id, new_name)."]
    if dry_run:
        return _dry_run_plan(operation_id, "Rename entity {} -> {}".format(entity_handle, new_name), plan, notes)

    azlmbr, bus, editor, reason = _try_import_azlmbr()
    if azlmbr is None:
        return _editor_unavailable(operation_id, "Rename entity", reason)
    entity_id = _handles.resolve_entity(entity_handle)
    if entity_id is None:
        return _execute_failed(
            operation_id,
            "Rename entity",
            "Could not resolve entity handle {}.".format(entity_handle),
        )
    try:
        editor.EditorEntityAPIBus(bus.Event, "SetName", entity_id, new_name)
    except Exception as exc:
        return _execute_failed(operation_id, "Rename entity", "SetName raised: {}".format(exc))
    return _executed(
        operation_id,
        "Rename entity {} -> {}".format(entity_handle, new_name),
        {"entity_handle": entity_handle, "new_name": new_name},
    )


def handle_component_add(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}
    try:
        entity_handle = _require_string(args, "entity_id")
    except ValueError as exc:
        return _blocked(operation_id, str(exc))

    component_name = str(args.get("component_name") or "").strip() or None
    component_type_id = str(args.get("component_type_id") or "").strip() or None
    if not component_name and not component_type_id:
        return _blocked(operation_id, "Either component_name or component_type_id is required.")

    plan = {
        "entity_handle": entity_handle,
        "component_name": component_name,
        "component_type_id": component_type_id,
    }
    notes = []
    if component_name:
        notes.append("component_name will be resolved via FindComponentTypeIdsByEntityType before AddComponentsOfType.")
    if component_type_id:
        notes.append("component_type_id will be passed directly to AddComponentsOfType.")
    if dry_run:
        return _dry_run_plan(operation_id, "Add component to {}".format(entity_handle), plan, notes)

    azlmbr, bus, editor, reason = _try_import_azlmbr()
    if azlmbr is None:
        return _editor_unavailable(operation_id, "Add component", reason)
    entity_id = _handles.resolve_entity(entity_handle)
    if entity_id is None:
        return _execute_failed(
            operation_id,
            "Add component",
            "Could not resolve entity handle {}.".format(entity_handle),
        )
    type_ids, find_error = _resolve_component_type_ids(editor, bus, component_name, component_type_id)
    if find_error:
        return _execute_failed(operation_id, "Add component", find_error)
    try:
        outcome = editor.EditorComponentAPIBus(
            bus.Broadcast, "AddComponentsOfType", entity_id, [type_ids[0]]
        )
    except Exception as exc:
        return _execute_failed(operation_id, "Add component", "AddComponentsOfType raised: {}".format(exc))
    if not _outcome_ok(outcome):
        return _execute_failed(
            operation_id,
            "Add component",
            _outcome_error(outcome) or "AddComponentsOfType outcome reported failure.",
        )
    added_pairs = _outcome_value(outcome) or []
    component_handles = []
    for pair in added_pairs:
        comp_handle = _handles.register_component(pair)
        if comp_handle:
            component_handles.append(comp_handle)
    return _executed(
        operation_id,
        "Add component to {}".format(entity_handle),
        {
            "entity_handle": entity_handle,
            "component_name": component_name,
            "type_id": str(type_ids[0]),
            "component_handles": component_handles,
        },
    )


def handle_component_set_property(payload, project_root, config):
    operation_id = payload.get("operation_id")
    dry_run = bool(payload.get("dry_run", True))
    args = payload.get("arguments") or {}
    try:
        property_path = _require_string(args, "property_path")
    except ValueError as exc:
        return _blocked(operation_id, str(exc))

    component_handle = str(args.get("component_handle") or "").strip() or None
    entity_handle = str(args.get("entity_id") or "").strip() or None
    component_name = str(args.get("component_name") or "").strip() or None
    component_type_id = str(args.get("component_type_id") or "").strip() or None
    if "value" not in args:
        return _blocked(operation_id, "value is required.")
    if not component_handle and not (entity_handle and (component_name or component_type_id)):
        return _blocked(
            operation_id,
            "Provide component_handle, or provide entity_id together with component_name or component_type_id.",
        )

    plan = {
        "component_handle": component_handle,
        "entity_handle": entity_handle,
        "component_name": component_name,
        "component_type_id": component_type_id,
        "property_path": property_path,
        "value": args.get("value"),
        "value_type": str(args.get("value_type") or "auto"),
    }
    notes = [
        "Real execution will use editor.EditorComponentAPIBus(bus.Broadcast, 'SetComponentProperty', component_id, property_path, value).",
        "Property path uses the O3DE Property Tree path syntax (e.g. 'Settings|Visible').",
    ]
    if dry_run:
        return _dry_run_plan(
            operation_id,
            "Set property {} on {}".format(property_path, component_handle or entity_handle),
            plan,
            notes,
        )

    azlmbr, bus, editor, reason = _try_import_azlmbr()
    if azlmbr is None:
        return _editor_unavailable(operation_id, "Set component property", reason)

    component_id = _handles.resolve_component(component_handle) if component_handle else None
    if component_id is None and entity_handle:
        entity_id = _handles.resolve_entity(entity_handle)
        if entity_id is None:
            return _execute_failed(
                operation_id,
                "Set component property",
                "Could not resolve entity handle {}.".format(entity_handle),
            )
        type_ids, find_error = _resolve_component_type_ids(editor, bus, component_name, component_type_id)
        if find_error:
            return _execute_failed(operation_id, "Set component property", find_error)
        try:
            get_outcome = editor.EditorComponentAPIBus(
                bus.Broadcast, "GetComponentOfType", entity_id, type_ids[0]
            )
        except Exception as exc:
            return _execute_failed(operation_id, "Set component property", "GetComponentOfType raised: {}".format(exc))
        if not _outcome_ok(get_outcome):
            return _execute_failed(
                operation_id,
                "Set component property",
                _outcome_error(get_outcome) or "GetComponentOfType outcome reported failure.",
            )
        component_id = _outcome_value(get_outcome)
        component_handle = _handles.register_component(component_id) or component_handle

    if component_id is None:
        return _execute_failed(
            operation_id,
            "Set component property",
            "Could not resolve a component to set property on.",
        )

    try:
        set_outcome = editor.EditorComponentAPIBus(
            bus.Broadcast, "SetComponentProperty", component_id, property_path, args.get("value")
        )
    except Exception as exc:
        return _execute_failed(operation_id, "Set component property", "SetComponentProperty raised: {}".format(exc))
    if not _outcome_ok(set_outcome):
        return _execute_failed(
            operation_id,
            "Set component property",
            _outcome_error(set_outcome) or "SetComponentProperty outcome reported failure.",
        )
    return _executed(
        operation_id,
        "Set property {} on {}".format(property_path, component_handle or entity_handle),
        {
            "entity_handle": entity_handle,
            "component_handle": component_handle,
            "property_path": property_path,
        },
    )
