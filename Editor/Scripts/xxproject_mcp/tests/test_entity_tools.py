"""Tests for entity tools using the fake azlmbr stub.

These don't validate the actual O3DE bus contracts (only the live Editor
can do that). They validate the *tool surface*:

  - JSON wire shape (string ids, [x,y,z] vectors)
  - The right ``EditorEntityAPIBus`` / ``ToolsApplicationRequestBus``
    method names get called in the right order
  - Error paths (invalid id, missing args)

When the real Editor surfaces a different bus signature, the fake here
needs updating — that's the integration delta.
"""
from __future__ import annotations

from xxproject_mcp.tools import entity as _entity_mod    # for V10.4 cache tests
from xxproject_mcp.tools.entity import (
    _eid_from_str,
    _find_eid_by_id_string,
    entity_create,
    entity_destroy,
    entity_find_by_name,
    entity_list,
    entity_set_parent,
    entity_set_transform,
)


def test_entity_create_returns_string_id(fake_azlmbr):
    """ToolsApplicationRequestBus.CreateNewEntity(parent) → SetName(eid, name).
    No parent given → empty (invalid) parent EntityId is passed."""
    out = entity_create({"name": "Hero"})
    assert isinstance(out["entity_id"], str)
    assert int(out["entity_id"]) > 0
    assert out["name"] == "Hero"
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert methods[0] == "CreateNewEntity"
    # Name set via SetName immediately after create — required because
    # CreateNewEntity itself doesn't take a name.
    assert "SetName" in methods


def test_entity_create_with_parent_passes_parent_eid_to_create(fake_azlmbr):
    """parent_id flows into CreateNewEntity(parent) AND into a follow-up
    SetParent (V9.2 fix — live observation that this build's
    CreateNewEntity silently ignores the parent arg, so we belt-and-
    suspenders by also calling SetParent)."""
    out = entity_create({"name": "Child", "parent_id": "42"})
    create_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "CreateNewEntity"][0]
    parent_arg = create_call[2][0]
    assert int(parent_arg) == 42
    # V9.2: also expect a SetParent call with the same parent.
    set_parent_calls = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetParent"]
    assert len(set_parent_calls) == 1, (
        "expected exactly one SetParent fallback after CreateNewEntity"
    )
    eid_arg, parent_arg = set_parent_calls[0][2]
    assert int(parent_arg) == 42
    # Returned dict carries parent_id back to the caller (V9.2 +field).
    assert out["parent_id"] == "42"


def test_entity_create_no_parent_skips_setparent_call(fake_azlmbr):
    """When no parent_id is passed (or empty string), don't fire
    SetParent — that would be a no-op-ish but still a wasted bus call,
    and could confuse callers reading the audit log."""
    entity_create({"name": "Top"})
    set_parent_calls = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetParent"]
    assert set_parent_calls == []


def test_eid_from_str_returns_invalid_for_empty(fake_azlmbr):
    eid = _eid_from_str("")
    assert eid.IsValid() is False


def test_eid_from_str_uses_constructor_when_roundtrip_matches(fake_azlmbr):
    """For ids that fit in the binding's int width, constructor wins
    and we skip the (slow) hierarchy walk."""
    eid = _eid_from_str("42")
    assert eid.IsValid() is True
    assert int(eid) == 42


def test_eid_from_str_walks_when_constructor_truncates(fake_azlmbr):
    """V9.2 M4 live-fix: this build's EntityId(uint64) constructor
    truncates high-bit values silently. When the roundtrip ToString
    doesn't match the input string, fall back to a hierarchy walk
    that returns the actual EntityId object the bus knows about."""
    fake_eid_cls = type(fake_azlmbr.entity.EntityId(0))
    target_str = "11637164011240732996"

    # Make the constructor "truncate" — return an EntityId whose
    # ToString doesn't match. The fake's EntityId stores int(value),
    # so simulate truncation by overriding what int() narrowed to:
    # we can't easily monkeypatch the constructor, so instead drive
    # the hierarchy walk by overriding GetChildren + GetName so the
    # walk DOES find a matching entity.
    target_eid = fake_eid_cls(11637164011240732996)
    other_eid = fake_eid_cls(2)

    # Wire hierarchy: root has 2 children, one of which (target_eid)
    # has the matching ToString.
    original_record = fake_azlmbr.recorder._record
    def patched(self, bus, dispatch, method, *args):
        if method == "GetChildren":
            parent = args[0]
            try:
                pid = int(parent)
            except Exception:    # noqa: BLE001
                pid = 0
            if pid == 1:    # default root id
                return [other_eid, target_eid]
            return []
        return original_record(bus, dispatch, method, *args)
    fake_azlmbr.recorder._record = patched.__get__(
        fake_azlmbr.recorder, type(fake_azlmbr.recorder)
    )

    # _find_eid_by_id_string drives the walk + matches by string.
    found = _find_eid_by_id_string(fake_azlmbr, target_str)
    assert found.IsValid() is True
    assert int(found) == 11637164011240732996


def test_entity_create_with_position_and_parent_does_setparent(fake_azlmbr):
    """The position+parent combo path: CreateNewEntityAtPosition uses the
    pos arg, and SetParent fallback fires for parent — both live."""
    out = entity_create({
        "name": "PosChild", "parent_id": "100", "position": [5.0, 0.0, 0.0],
    })
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert "CreateNewEntityAtPosition" in methods
    assert "SetParent" in methods
    set_parent_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetParent"][0]
    parent_arg = set_parent_call[2][1]
    assert int(parent_arg) == 100
    assert out["parent_id"] == "100"


def test_entity_create_with_position_uses_at_position_variant(fake_azlmbr):
    """When position is given, CreateNewEntityAtPosition is used — atomic
    (no separate SetWorldTranslation needed). Saves a bus round-trip."""
    out = entity_create({"name": "Cube", "position": [1.0, 2.0, 3.0]})
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert "CreateNewEntityAtPosition" in methods
    assert "CreateNewEntity" not in methods   # mutually exclusive
    create_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "CreateNewEntityAtPosition"][0]
    pos_arg = create_call[2][0]
    assert (pos_arg.x, pos_arg.y, pos_arg.z) == (1.0, 2.0, 3.0)


def test_entity_destroy_passes_eid_to_delete_call(fake_azlmbr):
    out = entity_destroy({"entity_id": "42"})
    assert out == {"entity_id": "42", "deleted": True}
    delete_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "DeleteEntityById"][0]
    eid_arg = delete_call[2][0]
    assert int(eid_arg) == 42


def test_entity_set_parent_passes_both_ids(fake_azlmbr):
    out = entity_set_parent({"entity_id": "10", "parent_id": "20"})
    assert out == {"entity_id": "10", "parent_id": "20"}
    set_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetParent"][0]
    eid_arg, parent_arg = set_call[2]
    assert int(eid_arg) == 10
    assert int(parent_arg) == 20


def test_entity_set_parent_with_empty_parent_detaches(fake_azlmbr):
    """Detach = parent set to invalid EntityId (engine convention)."""
    out = entity_set_parent({"entity_id": "10", "parent_id": ""})
    assert out["parent_id"] == ""
    set_call = [c for c in fake_azlmbr.recorder.calls if c[1] == "SetParent"][0]
    parent_arg = set_call[2][1]
    assert parent_arg.IsValid() is False


def test_entity_set_transform_position_only(fake_azlmbr):
    out = entity_set_transform({"entity_id": "5", "position": [10, 20, 30]})
    assert out == {"entity_id": "5", "applied": True}
    methods = [c[1] for c in fake_azlmbr.recorder.calls]
    assert methods.count("SetWorldTranslation") == 1


def test_entity_find_by_name_walks_hierarchy(fake_azlmbr):
    """Default fake: GetCurrentLevelEntityId returns root id=1, GetChildren
    returns []. So the walk visits only the root; root's name is 'fake_name'
    so a search for 'fake_name' matches it."""
    out = entity_find_by_name({"name": "fake_name"})
    assert out["name"] == "fake_name"
    assert out["entity_ids"] == ["1"]   # the synthetic root


def test_entity_find_by_name_no_match(fake_azlmbr):
    out = entity_find_by_name({"name": "DoesNotExist"})
    assert out["entity_ids"] == []


def test_entity_list_returns_root_when_no_children(fake_azlmbr):
    """Default fake: just the root entity."""
    out = entity_list({})
    assert out["count"] == 1
    assert out["entities"][0]["entity_id"] == "1"


def test_entity_list_walks_recursive_children(fake_azlmbr, monkeypatch):
    """Custom GetChildren returning a tree → all descendants get listed."""
    real = fake_azlmbr.recorder._record
    EID = fake_azlmbr.entity.EntityId
    children_map = {
        1: [EID(2), EID(3)],
        2: [EID(4)],
    }
    def patched(bus, dispatch, method, *args):
        if method == "GetChildren":
            parent = args[0]
            return children_map.get(int(parent), [])
        return real(bus, dispatch, method, *args)
    monkeypatch.setattr(fake_azlmbr.recorder, "_record", patched)

    out = entity_list({})
    ids = sorted(int(e["entity_id"]) for e in out["entities"])
    assert ids == [1, 2, 3, 4]   # root + 2 + 4 (depth 2) + 3


def test_vec3_wrong_length_raises(fake_azlmbr):
    """[x,y,z] is the only legal vector shape on the wire."""
    import pytest
    with pytest.raises(ValueError):
        entity_create({"name": "x", "position": [1, 2]})


# --- V10.4: cross-tool entity-id cache ---


def test_eid_cache_stores_on_entity_create(fake_azlmbr):
    """entity_create remembers the EntityId object in the cache so
    follow-up tools can recover it by string lookup without going
    through the int() round-trip path."""
    _entity_mod._EID_CACHE.clear()
    out = entity_create({"name": "X"})
    eid_str = out["entity_id"]
    assert eid_str in _entity_mod._EID_CACHE
    cached = _entity_mod._EID_CACHE[eid_str]
    # The cached value is the actual EntityId object, not a fresh
    # construction -- proves identity is preserved.
    assert _eid_from_str(eid_str) is cached


def test_eid_cache_lookup_skips_walk_fallback(fake_azlmbr, monkeypatch):
    """When the cache has the id, _eid_from_str must NOT call into
    _find_eid_by_id_string (the slow walk-hierarchy path that fails
    on fresh sandbox levels)."""
    _entity_mod._EID_CACHE.clear()
    out = entity_create({"name": "Cached"})
    eid_str = out["entity_id"]

    walk_called = {"n": 0}
    def _spy(*a, **k):
        walk_called["n"] += 1
        return None
    monkeypatch.setattr("xxproject_mcp.tools.entity._find_eid_by_id_string", _spy)
    _eid_from_str(eid_str)
    assert walk_called["n"] == 0, "cache hit should bypass walk fallback"


def test_eid_cache_dropped_on_destroy(fake_azlmbr):
    """entity_destroy clears the cache so subsequent lookups don't
    return a stale EntityId pointing at a deleted entity."""
    _entity_mod._EID_CACHE.clear()
    out = entity_create({"name": "Doomed"})
    eid_str = out["entity_id"]
    assert eid_str in _entity_mod._EID_CACHE
    entity_destroy({"entity_id": eid_str})
    assert eid_str not in _entity_mod._EID_CACHE


def test_eid_cache_remember_and_forget_helpers(fake_azlmbr):
    """The helpers are public-by-convention; tools can use them when
    they need to register an externally-obtained EntityId object."""
    _entity_mod._EID_CACHE.clear()
    fake_eid = fake_azlmbr.entity.EntityId(42)
    _entity_mod._remember_eid("42", fake_eid)
    assert _entity_mod._EID_CACHE["42"] is fake_eid
    _entity_mod._forget_eid("42")
    assert "42" not in _entity_mod._EID_CACHE


def test_eid_cache_strips_brackets_for_lookup(fake_azlmbr):
    """ToString() returns "[N]"; the cache should normalize so callers
    can lookup by either form."""
    _entity_mod._EID_CACHE.clear()
    fake_eid = fake_azlmbr.entity.EntityId(42)
    _entity_mod._remember_eid("[42]", fake_eid)
    assert _eid_from_str("42") is fake_eid
    assert _eid_from_str("[42]") is fake_eid
