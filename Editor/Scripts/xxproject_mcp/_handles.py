"""Session-scoped handle registry for entity / component proxies.

O3DE EditorPythonBindings exposes EntityId and EntityComponentIdPair as Python
proxy objects, but the BehaviorContext reflection only allows the default
constructor and ToString/Equal accessors. There is no public path to rebuild a
proxy from a numeric or string id. Across HTTP that means the Editor MCP server
must remember the proxy instance it returned and look it up again when the
caller sends the handle back.

The cache is in-memory on the Editor process. Restarting the Editor invalidates
all handles, which is fine because entity ids themselves are not stable across
runs. Handlers should re-list entities to get fresh handles after restart.
"""

from __future__ import annotations


_ENTITY_HANDLES = {}
_COMPONENT_HANDLES = {}

_INVALID_ENTITY_HANDLE_HINTS = ("invalid", "<entityid", "<azlmbr")


def _safe_str(value):
    if value is None:
        return ""
    try:
        text = str(value)
    except Exception:
        return ""
    return text.strip()


def _looks_invalid_entity_handle(handle):
    if not handle:
        return True
    lowered = handle.lower()
    return any(token in lowered for token in _INVALID_ENTITY_HANDLE_HINTS)


def register_entity(entity_id):
    """Cache an EntityId proxy and return a stable string handle."""

    handle = _safe_str(entity_id)
    if _looks_invalid_entity_handle(handle):
        return None
    _ENTITY_HANDLES[handle] = entity_id
    return handle


def resolve_entity(handle):
    """Resolve a cached EntityId proxy by handle, or rescan visible entities."""

    if not handle:
        return None
    cached = _ENTITY_HANDLES.get(handle)
    if cached is not None:
        return cached

    try:
        import azlmbr
        import azlmbr.bus as bus
    except Exception:
        return None
    try:
        search_filter = azlmbr.entity.SearchFilter()
        results = azlmbr.entity.SearchBus(bus.Broadcast, "SearchEntities", search_filter) or []
    except Exception:
        return None

    for entity_id in results:
        text = _safe_str(entity_id)
        if not text:
            continue
        _ENTITY_HANDLES[text] = entity_id
        if text == handle:
            return entity_id
    return None


def register_component(component_id_pair):
    """Cache an EntityComponentIdPair proxy and return a stable string handle."""

    handle = _safe_str(component_id_pair)
    if not handle:
        return None
    _COMPONENT_HANDLES[handle] = component_id_pair
    return handle


def resolve_component(handle):
    """Resolve a cached EntityComponentIdPair proxy by handle. No fallback scan."""

    if not handle:
        return None
    return _COMPONENT_HANDLES.get(handle)


def remember_entities(entity_ids):
    """Bulk register a list of EntityId proxies and return their handles."""

    handles = []
    for entity_id in entity_ids or ():
        handle = register_entity(entity_id)
        if handle is not None:
            handles.append(handle)
    return handles


def clear_session():
    """Drop all cached handles. Used by tests or by an explicit MCP reset call."""

    _ENTITY_HANDLES.clear()
    _COMPONENT_HANDLES.clear()
