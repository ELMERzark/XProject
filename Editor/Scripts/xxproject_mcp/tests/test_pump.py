"""Tests for maf_pump — Editor-side spec processor.

Strategy:
  - Use the existing ``isolate_registry`` autouse fixture from conftest.py
    so each test gets a clean tool registry
  - Each test registers fake @mcp_tool implementations that record calls
  - Spec files are written via ``json.dumps`` directly (NOT via MAF-side
    builder) to keep these tests self-contained inside xxproject_mcp/
  - One cross-sync test imports ``xxproject_maf.tools.scene_spec`` to
    assert the schemas line up; this requires xxproject_maf on sys.path
    which the maf_venv test runner provides
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from xxproject_mcp import maf_pump
from xxproject_mcp.maf_pump import (
    SCHEMA_VERSION,
    _find_pending,
    _process_one,
    list_pending,
    pump,
)
from xxproject_mcp.registry import mcp_tool


# --- spec helpers ---


def _spec(
    *,
    task_id: str = "T1",
    attempt: int = 1,
    summary: str = "test build",
    mcp_batch: list = None,
    expected_names: list | None = None,
    level_save: bool = True,
    version: int = SCHEMA_VERSION,
    created_at: str = "2026-01-01T00:00:00Z",
) -> dict:
    if mcp_batch is None:
        mcp_batch = []
    if expected_names is None:
        expected_names = [
            op["args"]["name"]
            for op in mcp_batch
            if isinstance(op, dict)
            and op.get("tool") == "entity_create"
            and isinstance(op.get("args"), dict)
            and isinstance(op["args"].get("name"), str)
            and op["args"]["name"]
        ]
    return {
        "version": version,
        "task_id": task_id,
        "feature_id": "F1",
        "attempt": attempt,
        "max_attempts": 1,
        "specialist_role": "level_designer",
        "summary": summary,
        "created_at": created_at,
        "mcp_batch": mcp_batch,
        "post_apply": {
            "level_save": level_save,
            "self_verify": {
                "kind": "entity_names_present",
                "expected_entity_names": expected_names,
            },
        },
    }


def _write_spec(qdir: Path, name: str, spec: dict) -> Path:
    qdir.mkdir(parents=True, exist_ok=True)
    p = qdir / name
    p.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    return p


def _read_result(qdir: Path, spec_name: str) -> dict:
    rp = qdir / spec_name.replace(".spec.json", ".result.json")
    return json.loads(rp.read_text(encoding="utf-8"))


def _register_fake_scene_tools(*, captured_entities: list = None):
    """Register synthetic entity_create / level_save / level_info /
    entity_list tools so the pump has something to call without azlmbr."""
    if captured_entities is None:
        captured_entities = []
    state = {
        "entities": captured_entities,   # mutated by entity_create
        "next_id": 1000,
        "level_saved": False,
    }

    @mcp_tool("entity_create")
    def entity_create(args: dict):
        state["next_id"] += 1
        eid = str(state["next_id"])
        name = args.get("name", "Unnamed")
        state["entities"].append({"entity_id": eid, "name": name})
        return {"entity_id": eid, "name": name}

    @mcp_tool("level_save")
    def level_save(args: dict):
        state["level_saved"] = True
        return None

    @mcp_tool("level_info")
    def level_info(args: dict):
        return {"loaded": True, "name": "FakeLevel", "path": "Levels/FakeLevel", "via": "test"}

    @mcp_tool("entity_list")
    def entity_list(args: dict):
        return {"count": len(state["entities"]), "entities": list(state["entities"])}

    return state


# --- _find_pending ---


def test_find_pending_returns_specs_without_results(tmp_path):
    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec())
    # Already-processed: spec + result both present
    _write_spec(tmp_path, "Tb.attempt1.spec.json", _spec(task_id="Tb"))
    (tmp_path / "Tb.attempt1.result.json").write_text("{}", encoding="utf-8")

    pending = _find_pending(tmp_path)
    names = [p.name for p in pending]
    assert names == ["Ta.attempt1.spec.json"]


def test_find_pending_sorts_by_created_at(tmp_path):
    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec(task_id="Ta", created_at="2026-01-02T00:00:00Z"))
    _write_spec(tmp_path, "Tb.attempt1.spec.json", _spec(task_id="Tb", created_at="2026-01-01T00:00:00Z"))
    _write_spec(tmp_path, "Tc.attempt1.spec.json", _spec(task_id="Tc", created_at="2026-01-03T00:00:00Z"))
    pending = _find_pending(tmp_path)
    assert [p.name for p in pending] == [
        "Tb.attempt1.spec.json",
        "Ta.attempt1.spec.json",
        "Tc.attempt1.spec.json",
    ]


def test_find_pending_skips_tmp_files(tmp_path):
    """Atomic-write residue (.tmp) must not be picked up as a real spec."""
    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec())
    (tmp_path / "Tb.attempt1.spec.json.tmp").write_text("{}", encoding="utf-8")
    pending = _find_pending(tmp_path)
    assert len(pending) == 1
    assert pending[0].name == "Ta.attempt1.spec.json"


# --- _process_one happy path ---


def test_process_one_happy_path_writes_ok_result(tmp_path):
    _register_fake_scene_tools()
    spec = _spec(
        task_id="Tabc",
        mcp_batch=[
            {"tool": "entity_create", "args": {"name": "Spawn"}},
            {"tool": "entity_create", "args": {"name": "Wall_A"}},
        ],
    )
    sp = _write_spec(tmp_path, "Tabc.attempt1.spec.json", spec)

    ok = _process_one(sp)
    assert ok is True

    result = _read_result(tmp_path, sp.name)
    assert result["ok"] is True
    assert result["error"] is None
    assert result["batch"]["count"] == 2
    assert result["batch"]["failed_at"] is None
    assert len(result["batch"]["results"]) == 2
    assert result["batch"]["results"][0]["ok"] is True
    assert result["level_save"]["attempted"] is True
    assert result["level_save"]["ok"] is True
    assert result["level_save"]["level_name"] == "FakeLevel"
    assert result["self_verify"]["ok"] is True
    assert result["self_verify"]["expected_count"] == 2
    assert result["self_verify"]["found_count"] == 2
    assert result["self_verify"]["missing"] == []
    assert len(result["self_verify"]["scene_snapshot"]) == 2


def test_process_one_op_index_in_results(tmp_path):
    """Each batch result entry must carry op_index matching spec.mcp_batch position."""
    _register_fake_scene_tools()
    spec = _spec(mcp_batch=[
        {"tool": "entity_create", "args": {"name": "A"}},
        {"tool": "entity_create", "args": {"name": "B"}},
        {"tool": "entity_create", "args": {"name": "C"}},
    ])
    sp = _write_spec(tmp_path, "Tx.attempt1.spec.json", spec)
    _process_one(sp)
    result = _read_result(tmp_path, sp.name)
    indices = [r["op_index"] for r in result["batch"]["results"]]
    assert indices == [0, 1, 2]


# --- _process_one schema rejection ---


def test_process_one_unparseable_spec_writes_failure(tmp_path):
    """Garbage JSON → result with ok=false + error."""
    sp = tmp_path / "Tbad.attempt1.spec.json"
    sp.write_text("{not valid json", encoding="utf-8")
    ok = _process_one(sp)
    assert ok is False
    result = _read_result(tmp_path, sp.name)
    assert result["ok"] is False
    assert "unparseable" in result["error"]
    assert result["task_id"] == "Tbad"
    assert result["attempt"] == 1


def test_process_one_wrong_version_writes_failure(tmp_path):
    spec = _spec(version=99)
    sp = _write_spec(tmp_path, "Tv.attempt1.spec.json", spec)
    _process_one(sp)
    result = _read_result(tmp_path, sp.name)
    assert result["ok"] is False
    assert "version" in result["error"]


def test_process_one_non_list_mcp_batch_writes_failure(tmp_path):
    spec = _spec()
    spec["mcp_batch"] = "not a list"
    sp = _write_spec(tmp_path, "Tlist.attempt1.spec.json", spec)
    _process_one(sp)
    result = _read_result(tmp_path, sp.name)
    assert result["ok"] is False
    assert "mcp_batch" in result["error"]


# --- batch failure paths ---


def test_process_one_batch_op_raises_records_failed_at(tmp_path):
    @mcp_tool("entity_create")
    def entity_create(args: dict):
        if args.get("name") == "BAD":
            raise ValueError("simulated bad name")
        return {"entity_id": "1", "name": args.get("name")}

    @mcp_tool("level_save")
    def level_save(args: dict): return None

    @mcp_tool("entity_list")
    def entity_list(args: dict): return {"count": 0, "entities": []}

    spec = _spec(mcp_batch=[
        {"tool": "entity_create", "args": {"name": "OK1"}},
        {"tool": "entity_create", "args": {"name": "BAD"}},
        {"tool": "entity_create", "args": {"name": "NEVER"}},
    ])
    sp = _write_spec(tmp_path, "Tf.attempt1.spec.json", spec)
    ok = _process_one(sp)
    assert ok is False
    result = _read_result(tmp_path, sp.name)
    assert result["batch"]["failed_at"] == 1
    assert "simulated bad name" in result["batch"]["results"][1]["error"]
    # We stop on first failure; op[2] should NOT have run.
    assert len(result["batch"]["results"]) == 2
    # level_save skipped because batch failed.
    assert result["level_save"]["attempted"] is False
    assert result["level_save"]["error"] == "skipped due to batch failure"
    # Top-level error mentions op[1].
    assert "op[1]" in result["error"]


def test_process_one_unknown_tool_writes_failure(tmp_path):
    @mcp_tool("entity_list")
    def entity_list(args: dict): return {"count": 0, "entities": []}

    spec = _spec(mcp_batch=[
        {"tool": "nonexistent_tool", "args": {}},
    ])
    sp = _write_spec(tmp_path, "Tu.attempt1.spec.json", spec)
    ok = _process_one(sp)
    assert ok is False
    result = _read_result(tmp_path, sp.name)
    assert result["batch"]["failed_at"] == 0
    assert "no such tool" in result["batch"]["results"][0]["error"]


# --- level_save failure ---


def test_process_one_level_save_failure(tmp_path):
    @mcp_tool("entity_create")
    def entity_create(args: dict):
        return {"entity_id": "1", "name": args.get("name")}

    @mcp_tool("level_save")
    def level_save(args: dict):
        raise RuntimeError("disk full or whatever")

    @mcp_tool("entity_list")
    def entity_list(args: dict):
        return {"count": 1, "entities": [{"entity_id": "1", "name": "X"}]}

    spec = _spec(mcp_batch=[{"tool": "entity_create", "args": {"name": "X"}}])
    sp = _write_spec(tmp_path, "Tls.attempt1.spec.json", spec)
    ok = _process_one(sp)
    assert ok is False
    result = _read_result(tmp_path, sp.name)
    assert result["batch"]["failed_at"] is None    # batch was fine
    assert result["level_save"]["attempted"] is True
    assert result["level_save"]["ok"] is False
    assert "disk full" in result["level_save"]["error"]
    assert "level_save" in result["error"]


# --- self_verify ---


def test_process_one_self_verify_missing_entity(tmp_path):
    """LLM expected V8_Spawn but the fake creator doesn't add it to scene
    (simulating engine ate the call). self_verify should report the gap."""

    @mcp_tool("entity_create")
    def entity_create(args: dict):
        # Lie: claim success but don't actually add to "scene"
        return {"entity_id": "999", "name": args.get("name")}

    @mcp_tool("level_save")
    def level_save(args: dict): return None

    @mcp_tool("entity_list")
    def entity_list(args: dict):
        # Scene is empty
        return {"count": 0, "entities": []}

    spec = _spec(mcp_batch=[
        {"tool": "entity_create", "args": {"name": "V8_Spawn"}},
        {"tool": "entity_create", "args": {"name": "V8_Wall"}},
    ])
    sp = _write_spec(tmp_path, "Tsv.attempt1.spec.json", spec)
    ok = _process_one(sp)
    assert ok is False
    result = _read_result(tmp_path, sp.name)
    assert result["batch"]["failed_at"] is None
    assert result["level_save"]["ok"] is True
    assert result["self_verify"]["ok"] is False
    assert result["self_verify"]["expected_count"] == 2
    assert result["self_verify"]["found_count"] == 0
    assert sorted(result["self_verify"]["missing"]) == ["V8_Spawn", "V8_Wall"]
    assert "self_verify" in result["error"]


def test_process_one_self_verify_duplicate_count(tmp_path):
    """Spec wants 3 'Wall' entities, scene has 1 → missing list has 2 'Wall'."""
    state = _register_fake_scene_tools()
    state["entities"].append({"entity_id": "5", "name": "Wall"})    # pre-existing
    # Override entity_create so it does NOT add to scene (simulates 2 silent fails)
    from xxproject_mcp.registry import _reset_for_tests
    _reset_for_tests()
    captured_creates: list = []

    @mcp_tool("entity_create")
    def entity_create(args: dict):
        captured_creates.append(args.get("name"))
        return {"entity_id": "999", "name": args.get("name")}

    @mcp_tool("level_save")
    def level_save(args: dict): return None

    @mcp_tool("entity_list")
    def entity_list(args: dict):
        return {"count": 1, "entities": [{"entity_id": "5", "name": "Wall"}]}

    spec = _spec(mcp_batch=[
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
    ])
    sp = _write_spec(tmp_path, "Tdup.attempt1.spec.json", spec)
    _process_one(sp)
    result = _read_result(tmp_path, sp.name)
    assert result["self_verify"]["expected_count"] == 3
    assert result["self_verify"]["found_count"] == 1   # only the 1 pre-existing
    assert result["self_verify"]["missing"] == ["Wall", "Wall"]   # short by 2


def test_process_one_self_verify_passes_with_extras_in_scene(tmp_path):
    """Scene legitimately has unrelated entities; only MISSING claimed names matter."""
    @mcp_tool("entity_create")
    def entity_create(args: dict): return {"entity_id": "1", "name": args.get("name")}
    @mcp_tool("level_save")
    def level_save(args: dict): return None
    @mcp_tool("entity_list")
    def entity_list(args: dict):
        return {"count": 3, "entities": [
            {"entity_id": "1", "name": "MyNew"},
            {"entity_id": "2", "name": "PreExisting1"},
            {"entity_id": "3", "name": "PreExisting2"},
        ]}

    spec = _spec(mcp_batch=[{"tool": "entity_create", "args": {"name": "MyNew"}}])
    sp = _write_spec(tmp_path, "Te.attempt1.spec.json", spec)
    ok = _process_one(sp)
    assert ok is True


def test_process_one_self_verify_skipped_when_no_expected_names(tmp_path):
    """A spec with empty mcp_batch (or all non-create ops) → no expected names →
    self_verify is trivially OK."""
    @mcp_tool("level_save")
    def level_save(args: dict): return None
    @mcp_tool("entity_list")
    def entity_list(args: dict): return {"count": 0, "entities": []}

    spec = _spec(mcp_batch=[], expected_names=[])
    sp = _write_spec(tmp_path, "Tnone.attempt1.spec.json", spec)
    ok = _process_one(sp)
    assert ok is True
    result = _read_result(tmp_path, sp.name)
    assert result["self_verify"]["ok"] is True
    assert result["self_verify"]["expected_count"] == 0


# --- pump() top-level orchestration ---


def test_pump_no_queue_dir_returns_empty_summary(tmp_path):
    summary = pump(queue_dir=tmp_path / "does_not_exist")
    assert summary["found"] == 0
    assert summary["processed"] == 0


def test_pump_processes_multiple_specs_in_order(tmp_path):
    _register_fake_scene_tools()
    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec(
        task_id="Ta", created_at="2026-01-02T00:00:00Z",
        mcp_batch=[{"tool": "entity_create", "args": {"name": "A"}}],
    ))
    _write_spec(tmp_path, "Tb.attempt1.spec.json", _spec(
        task_id="Tb", created_at="2026-01-01T00:00:00Z",   # earlier
        mcp_batch=[{"tool": "entity_create", "args": {"name": "B"}}],
    ))
    summary = pump(queue_dir=tmp_path)
    assert summary["found"] == 2
    assert summary["succeeded"] == 2
    assert summary["failed"] == 0
    # Both result files written.
    assert (tmp_path / "Ta.attempt1.result.json").exists()
    assert (tmp_path / "Tb.attempt1.result.json").exists()


def test_pump_skips_already_processed(tmp_path):
    _register_fake_scene_tools()
    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec(task_id="Ta"))
    # Pre-existing result file
    (tmp_path / "Ta.attempt1.result.json").write_text("{}", encoding="utf-8")
    summary = pump(queue_dir=tmp_path)
    assert summary["found"] == 0


def test_pump_one_failure_doesnt_block_next(tmp_path):
    """Mixed batch: first task fails (unknown tool), second succeeds.
    pump() must continue, write both results, summary reports 1+1."""
    @mcp_tool("entity_create")
    def entity_create(args: dict): return {"entity_id": "1", "name": args.get("name")}
    @mcp_tool("level_save")
    def level_save(args: dict): return None
    @mcp_tool("entity_list")
    def entity_list(args: dict):
        return {"count": 1, "entities": [{"entity_id": "1", "name": "B"}]}

    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec(
        task_id="Ta", created_at="2026-01-01T00:00:00Z",
        mcp_batch=[{"tool": "no_such_tool", "args": {}}],
        expected_names=[],
    ))
    _write_spec(tmp_path, "Tb.attempt1.spec.json", _spec(
        task_id="Tb", created_at="2026-01-02T00:00:00Z",
        mcp_batch=[{"tool": "entity_create", "args": {"name": "B"}}],
    ))
    summary = pump(queue_dir=tmp_path)
    assert summary["found"] == 2
    assert summary["succeeded"] == 1
    assert summary["failed"] == 1


def test_pump_atomic_no_tmp_residue(tmp_path):
    _register_fake_scene_tools()
    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec(
        mcp_batch=[{"tool": "entity_create", "args": {"name": "A"}}],
    ))
    pump(queue_dir=tmp_path)
    leftover_tmp = list(tmp_path.glob("*.tmp"))
    assert leftover_tmp == [], f"unexpected .tmp residue: {leftover_tmp}"


# --- list_pending ---


def test_list_pending_returns_metadata(tmp_path):
    _write_spec(tmp_path, "Ta.attempt1.spec.json", _spec(task_id="Ta", summary="task A"))
    _write_spec(tmp_path, "Tb.attempt2.spec.json", _spec(task_id="Tb", attempt=2, summary="task B retry"))
    out = list_pending(queue_dir=tmp_path)
    assert len(out) == 2
    by_task = {d["task_id"]: d for d in out}
    assert by_task["Ta"]["attempt"] == 1
    assert by_task["Ta"]["summary"] == "task A"
    assert by_task["Tb"]["attempt"] == 2


def test_list_pending_no_queue_dir(tmp_path):
    assert list_pending(queue_dir=tmp_path / "missing") == []


def test_pump_loads_tool_registry_when_empty(tmp_path):
    """M6 smoke caught a real bug: user calls ``xxproject_mcp.pump()``
    without ever calling ``start()`` first → registry was empty →
    every batch op got 'no such tool: entity_create'.

    Fix: ``pump()`` calls ``_ensure_tools_registered()`` at start,
    which re-imports tool submodules if the registry doesn't even
    have ``ping``. Regression guard."""
    from xxproject_mcp.registry import _reset_for_tests, get_tool
    _reset_for_tests()
    assert get_tool("entity_create") is None    # confirm cleared

    # No specs to process — pump returns immediately, but ensure_registered
    # MUST still run before the early return so a follow-up call has tools.
    pump(queue_dir=tmp_path)
    for name in ("entity_create", "entity_destroy", "level_save", "entity_list", "ping"):
        assert get_tool(name) is not None, f"{name} missing from registry after pump()"


# --- cross-sync with MAF-side scene_spec ---


def test_schema_version_matches_maf_side():
    """If you bump SCHEMA_VERSION here, you must bump it in
    xxproject_maf/tools/scene_spec.py too. This test wires both sides
    so a mismatch fails CI loudly."""
    from xxproject_maf.tools.scene_spec import SCHEMA_VERSION as MAF_SCHEMA
    assert SCHEMA_VERSION == MAF_SCHEMA


def test_maf_built_spec_parseable_by_pump(tmp_path):
    """Round-trip: MAF builds a spec → pump consumes it. Catches drift
    in spec field names / shape."""
    from xxproject_maf.tools.scene_spec import build_spec_dict
    spec = build_spec_dict(
        task_id="Tcross", feature_id="Fcross",
        attempt=1, max_attempts=2,
        summary="cross-sync test",
        mcp_batch=[{"tool": "entity_create", "args": {"name": "X"}}],
        created_at="2026-05-03T00:00:00Z",
    )
    _register_fake_scene_tools()
    sp = tmp_path / "Tcross.attempt1.spec.json"
    sp.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    ok = _process_one(sp)
    assert ok is True


def test_pump_built_result_parseable_by_maf(tmp_path):
    """Round-trip the other direction: pump writes result → MAF parses it."""
    from xxproject_maf.tools.scene_spec import parse_result_dict
    _register_fake_scene_tools()
    spec = _spec(task_id="Tcross2", mcp_batch=[{"tool": "entity_create", "args": {"name": "Y"}}])
    sp = _write_spec(tmp_path, "Tcross2.attempt1.spec.json", spec)
    _process_one(sp)
    rp = tmp_path / "Tcross2.attempt1.result.json"
    raw = json.loads(rp.read_text(encoding="utf-8"))
    parsed = parse_result_dict(raw)
    assert parsed.task_id == "Tcross2"
    assert parsed.ok is True
    assert parsed.batch_failed_at is None
