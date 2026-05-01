"""Tests for SceneVerifier (V8: scene-state cross-check)."""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import ProjectStateStore, VerifyKind
from xxproject_maf.verifiers import SceneVerifier, VerifyContext
from xxproject_maf.verifiers.scene_verifier import _expected_entity_names


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _seed_task() -> str:
    """Seed a feature + task in store; return the task_id."""
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("test feature")
    t = s.add_task(f.id, title="t", description="d", owner_layer="x")
    return t.id


# --- _expected_entity_names ---


def test_expected_extracts_entity_create_names_only():
    batch = (
        {"tool": "entity_create", "args": {"name": "Alpha"}},
        {"tool": "entity_create", "args": {"name": "Beta"}},
        {"tool": "component_add",  "args": {"entity_id": "x"}},   # not counted
        {"tool": "entity_destroy", "args": {"entity_id": "x"}},   # not counted
        {"tool": "level_save", "args": {}},                        # not counted
    )
    out = _expected_entity_names(batch)
    assert out == {"Alpha": 1, "Beta": 1}


def test_expected_counts_duplicates():
    batch = (
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
    )
    out = _expected_entity_names(batch)
    assert out == {"Wall": 3}


def test_expected_skips_malformed_ops():
    batch = (
        "not a dict",
        {"tool": "entity_create"},                 # missing args
        {"tool": "entity_create", "args": "x"},     # args not dict
        {"tool": "entity_create", "args": {}},      # no name
        {"tool": "entity_create", "args": {"name": ""}},  # empty name
        {"tool": "entity_create", "args": {"name": "Real"}},
    )
    out = _expected_entity_names(batch)
    assert out == {"Real": 1}


# --- SceneVerifier.verify ---


def test_verify_empty_batch_passes_trivially():
    """Verifier in deterministic loop is no-op for non-level tasks."""
    tid = _seed_task()
    v = SceneVerifier()
    out = v.verify(VerifyContext(task_id=tid))
    assert out.ok is True
    assert out.kind is VerifyKind.MCP
    assert "nothing to verify" in out.summary


def test_verify_no_entity_create_ops_passes(monkeypatch):
    """Batch without entity_create (just a level_save?) passes by default."""
    tid = _seed_task()
    # Stub out the MCP availability check so we don't hit network.
    import xxproject_maf.verifiers.scene_verifier as sv
    from xxproject_maf.tools.scene import McpAvailability
    monkeypatch.setattr(
        sv, "require_mcp_alive",
        lambda: McpAvailability(alive=True, level_loaded=True, level_name="L", refusal_reason=None),
    )

    v = SceneVerifier()
    ctx = VerifyContext(task_id=tid, mcp_batch=({"tool": "level_save", "args": {}},))
    out = v.verify(ctx)
    assert out.ok is True
    assert "no entity_create" in out.summary


def test_verify_fails_when_mcp_server_dead(monkeypatch):
    tid = _seed_task()
    import xxproject_maf.verifiers.scene_verifier as sv
    from xxproject_maf.tools.scene import McpAvailability
    monkeypatch.setattr(
        sv, "require_mcp_alive",
        lambda: McpAvailability(
            alive=False, level_loaded=False, level_name="",
            refusal_reason="MCP server is not running on http://127.0.0.1:18722",
        ),
    )

    v = SceneVerifier()
    ctx = VerifyContext(task_id=tid, mcp_batch=({"tool": "entity_create", "args": {"name": "X"}},))
    out = v.verify(ctx)
    assert out.ok is False
    assert "MCP server is not running" in out.errors[0]


def test_verify_pass_when_all_expected_entities_present(monkeypatch):
    tid = _seed_task()
    import xxproject_maf.verifiers.scene_verifier as sv
    from xxproject_maf.tools.scene import McpAvailability
    monkeypatch.setattr(sv, "require_mcp_alive", lambda: McpAvailability(
        alive=True, level_loaded=True, level_name="First", refusal_reason=None,
    ))
    monkeypatch.setattr(sv, "mcp_entity_list", lambda: [
        {"entity_id": "1", "name": "Alpha"},
        {"entity_id": "2", "name": "Beta"},
        {"entity_id": "3", "name": "PreExistingThing"},
    ])

    v = SceneVerifier()
    ctx = VerifyContext(task_id=tid, mcp_batch=(
        {"tool": "entity_create", "args": {"name": "Alpha"}},
        {"tool": "entity_create", "args": {"name": "Beta"}},
    ))
    out = v.verify(ctx)
    assert out.ok is True
    assert "PASS" in out.summary
    assert "First" in out.summary


def test_verify_fail_when_expected_entity_missing(monkeypatch):
    tid = _seed_task()
    import xxproject_maf.verifiers.scene_verifier as sv
    from xxproject_maf.tools.scene import McpAvailability
    monkeypatch.setattr(sv, "require_mcp_alive", lambda: McpAvailability(
        alive=True, level_loaded=True, level_name="First", refusal_reason=None,
    ))
    monkeypatch.setattr(sv, "mcp_entity_list", lambda: [
        {"entity_id": "1", "name": "Alpha"},
        # Beta missing
    ])

    v = SceneVerifier()
    ctx = VerifyContext(task_id=tid, mcp_batch=(
        {"tool": "entity_create", "args": {"name": "Alpha"}},
        {"tool": "entity_create", "args": {"name": "Beta"}},
    ))
    out = v.verify(ctx)
    assert out.ok is False
    assert any("Beta" in e for e in out.errors)


def test_verify_fail_when_count_too_low(monkeypatch):
    """Spec wants 3 walls, scene only has 1 → FAIL with count details."""
    tid = _seed_task()
    import xxproject_maf.verifiers.scene_verifier as sv
    from xxproject_maf.tools.scene import McpAvailability
    monkeypatch.setattr(sv, "require_mcp_alive", lambda: McpAvailability(
        alive=True, level_loaded=True, level_name="First", refusal_reason=None,
    ))
    monkeypatch.setattr(sv, "mcp_entity_list", lambda: [
        {"entity_id": "1", "name": "Wall"},
    ])

    v = SceneVerifier()
    ctx = VerifyContext(task_id=tid, mcp_batch=(
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
    ))
    out = v.verify(ctx)
    assert out.ok is False
    err = out.errors[0]
    assert "Wall" in err
    assert "spec wants 3" in err
    assert "scene has 1" in err


def test_verify_pass_when_extra_entities_in_scene(monkeypatch):
    """Scene legitimately has unrelated entities; only MISSING claimed
    entities count as failure. Extras shouldn't trip us up."""
    tid = _seed_task()
    import xxproject_maf.verifiers.scene_verifier as sv
    from xxproject_maf.tools.scene import McpAvailability
    monkeypatch.setattr(sv, "require_mcp_alive", lambda: McpAvailability(
        alive=True, level_loaded=True, level_name="First", refusal_reason=None,
    ))
    monkeypatch.setattr(sv, "mcp_entity_list", lambda: [
        {"entity_id": "1", "name": "Spawn"},
        {"entity_id": "2", "name": "Camera"},
        {"entity_id": "3", "name": "MyNew"},
    ])

    v = SceneVerifier()
    ctx = VerifyContext(task_id=tid, mcp_batch=(
        {"tool": "entity_create", "args": {"name": "MyNew"}},
    ))
    out = v.verify(ctx)
    assert out.ok is True
