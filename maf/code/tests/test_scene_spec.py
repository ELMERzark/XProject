"""Tests for tools.scene_spec — schema layer for hybrid mode (V8 redo)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from xxproject_maf.tools.scene_spec import (
    SCHEMA_VERSION,
    ParsedResult,
    ParsedSpec,
    ResultParseError,
    SpecParseError,
    atomic_write_json,
    build_result_dict,
    build_spec_dict,
    derive_expected_entity_names,
    parse_result_dict,
    parse_spec_dict,
    queue_dir,
    result_filename,
    spec_filename,
)


# --- filename helpers ---


def test_spec_filename_includes_attempt():
    assert spec_filename("Tabc123", 1) == "Tabc123.attempt1.spec.json"
    assert spec_filename("Tabc123", 7) == "Tabc123.attempt7.spec.json"


def test_result_filename_includes_attempt():
    assert result_filename("Tabc123", 2) == "Tabc123.attempt2.result.json"


def test_filename_helpers_reject_empty_task_id():
    with pytest.raises(ValueError, match="non-empty"):
        spec_filename("", 1)
    with pytest.raises(ValueError, match="non-empty"):
        result_filename("", 1)


def test_filename_helpers_reject_zero_or_negative_attempt():
    with pytest.raises(ValueError, match=">= 1"):
        spec_filename("T", 0)
    with pytest.raises(ValueError, match=">= 1"):
        result_filename("T", -1)


def test_queue_dir_override(tmp_path: Path):
    assert queue_dir(root=tmp_path) == tmp_path


# --- derive_expected_entity_names ---


def test_derive_simple():
    batch = [
        {"tool": "entity_create", "args": {"name": "A"}},
        {"tool": "entity_create", "args": {"name": "B"}},
    ]
    assert derive_expected_entity_names(batch) == ["A", "B"]


def test_derive_preserves_duplicates_in_order():
    """Same name appearing N times → list contains it N times. The pump
    cross-checks via Counter so 3 'Wall' entries means 'expect ≥ 3 walls'."""
    batch = [
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Spawn"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
        {"tool": "entity_create", "args": {"name": "Wall"}},
    ]
    assert derive_expected_entity_names(batch) == ["Wall", "Spawn", "Wall", "Wall"]


def test_derive_skips_non_entity_create_ops():
    batch = [
        {"tool": "entity_create", "args": {"name": "A"}},
        {"tool": "component_add", "args": {"entity_id": "1", "component_type": "X"}},
        {"tool": "entity_destroy", "args": {"entity_id": "1"}},
        {"tool": "level_save", "args": {}},
    ]
    assert derive_expected_entity_names(batch) == ["A"]


def test_derive_skips_malformed_entries():
    batch = [
        "not a dict",                                       # skip
        {"tool": "entity_create"},                          # missing args
        {"tool": "entity_create", "args": "no"},            # args not dict
        {"tool": "entity_create", "args": {}},              # no name
        {"tool": "entity_create", "args": {"name": ""}},    # empty name
        {"tool": "entity_create", "args": {"name": 42}},    # name not str
        {"tool": "entity_create", "args": {"name": "Real"}},
    ]
    assert derive_expected_entity_names(batch) == ["Real"]


def test_derive_empty_batch_returns_empty():
    assert derive_expected_entity_names([]) == []


# --- build_spec_dict ---


def test_build_spec_dict_round_trips_through_parser():
    spec = build_spec_dict(
        task_id="Tabc",
        feature_id="Fdef",
        attempt=1,
        max_attempts=3,
        summary="build a thing",
        mcp_batch=[
            {"tool": "entity_create", "args": {"name": "Spawn"}},
            {"tool": "entity_create", "args": {"name": "Wall"}},
        ],
        created_at="2026-05-03T01:00:00Z",
    )
    parsed = parse_spec_dict(spec)
    assert parsed.task_id == "Tabc"
    assert parsed.feature_id == "Fdef"
    assert parsed.attempt == 1
    assert parsed.max_attempts == 3
    assert parsed.summary == "build a thing"
    assert parsed.specialist_role == "level_designer"
    assert parsed.expected_entity_names == ("Spawn", "Wall")
    assert parsed.level_save_requested is True
    assert parsed.self_verify_kind == "entity_names_present"
    assert len(parsed.mcp_batch) == 2


def test_build_spec_auto_derives_expected_names():
    """Caller doesn't pass expected_entity_names — it's pulled from batch."""
    spec = build_spec_dict(
        task_id="T", feature_id="F", attempt=1, max_attempts=1,
        summary="x", created_at="t",
        mcp_batch=[
            {"tool": "entity_create", "args": {"name": "X"}},
            {"tool": "entity_create", "args": {"name": "Y"}},
            {"tool": "entity_destroy", "args": {"entity_id": "1"}},   # ignored
        ],
    )
    assert spec["post_apply"]["self_verify"]["expected_entity_names"] == ["X", "Y"]


def test_build_spec_level_save_can_be_disabled():
    spec = build_spec_dict(
        task_id="T", feature_id="F", attempt=1, max_attempts=1,
        summary="x", created_at="t", mcp_batch=[],
        level_save=False,
    )
    assert spec["post_apply"]["level_save"] is False


def test_build_spec_version_matches_schema_constant():
    spec = build_spec_dict(
        task_id="T", feature_id="F", attempt=1, max_attempts=1,
        summary="x", created_at="t", mcp_batch=[],
    )
    assert spec["version"] == SCHEMA_VERSION


# --- parse_spec_dict (validation) ---


def _good_spec() -> dict:
    return build_spec_dict(
        task_id="T", feature_id="F", attempt=1, max_attempts=1,
        summary="x", created_at="2026-01-01T00:00:00Z",
        mcp_batch=[{"tool": "entity_create", "args": {"name": "A"}}],
    )


def test_parse_rejects_non_dict():
    with pytest.raises(SpecParseError, match="JSON object"):
        parse_spec_dict([1, 2, 3])


def test_parse_rejects_wrong_version():
    spec = _good_spec()
    spec["version"] = 999
    with pytest.raises(SpecParseError, match="version"):
        parse_spec_dict(spec)


def test_parse_rejects_missing_task_id():
    spec = _good_spec()
    spec["task_id"] = ""
    with pytest.raises(SpecParseError, match="task_id"):
        parse_spec_dict(spec)


def test_parse_rejects_zero_attempt():
    spec = _good_spec()
    spec["attempt"] = 0
    with pytest.raises(SpecParseError, match="attempt"):
        parse_spec_dict(spec)


def test_parse_rejects_attempt_as_bool():
    """Python's True == 1; bool subclass int — but spec.attempt should be a real int."""
    spec = _good_spec()
    spec["attempt"] = True
    with pytest.raises(SpecParseError, match="positive int"):
        parse_spec_dict(spec)


def test_parse_rejects_non_list_mcp_batch():
    spec = _good_spec()
    spec["mcp_batch"] = "not a list"
    with pytest.raises(SpecParseError, match="mcp_batch"):
        parse_spec_dict(spec)


def test_parse_rejects_op_missing_tool():
    spec = _good_spec()
    spec["mcp_batch"] = [{"args": {}}]
    with pytest.raises(SpecParseError, match="mcp_batch\\[0\\].tool"):
        parse_spec_dict(spec)


def test_parse_rejects_op_args_wrong_type():
    spec = _good_spec()
    spec["mcp_batch"] = [{"tool": "x", "args": "wrong"}]
    with pytest.raises(SpecParseError, match="mcp_batch\\[0\\].args"):
        parse_spec_dict(spec)


def test_parse_rejects_unknown_self_verify_kind():
    spec = _good_spec()
    spec["post_apply"]["self_verify"]["kind"] = "future_kind_v9"
    with pytest.raises(SpecParseError, match="self_verify.kind"):
        parse_spec_dict(spec)


def test_parse_rejects_expected_names_non_list():
    spec = _good_spec()
    spec["post_apply"]["self_verify"]["expected_entity_names"] = "Spawn"
    with pytest.raises(SpecParseError, match="expected_entity_names"):
        parse_spec_dict(spec)


def test_parse_rejects_empty_string_in_expected_names():
    spec = _good_spec()
    spec["post_apply"]["self_verify"]["expected_entity_names"] = ["A", ""]
    with pytest.raises(SpecParseError, match="expected_entity_names\\[1\\]"):
        parse_spec_dict(spec)


def test_parse_accepts_empty_mcp_batch_and_empty_expected_names():
    """Edge case: a spec with no ops + no expectations is structurally legal
    (caller decides if that's semantically weird)."""
    spec = build_spec_dict(
        task_id="T", feature_id="F", attempt=1, max_attempts=1,
        summary="noop", created_at="t", mcp_batch=[],
    )
    parsed = parse_spec_dict(spec)
    assert parsed.mcp_batch == ()
    assert parsed.expected_entity_names == ()


# --- build_result_dict + parse_result_dict ---


def _good_result() -> dict:
    return build_result_dict(
        task_id="T", attempt=1, spec_file="T.attempt1.spec.json",
        started_at="2026-01-01T00:00:01Z",
        completed_at="2026-01-01T00:00:02Z",
        ok=True, error=None,
        batch_count=1, batch_failed_at=None,
        batch_op_results=[{"op_index": 0, "ok": True, "result": {"entity_id": "5", "name": "X"}}],
        level_save_attempted=True, level_save_ok=True,
        level_name="First", level_save_error=None,
        self_verify_ok=True, self_verify_expected_count=1, self_verify_found_count=1,
        self_verify_missing=[],
        scene_snapshot=[{"entity_id": "5", "name": "X"}],
        editor_pid=12345,
        xxproject_mcp_version="0.1.0",
    )


def test_result_round_trips():
    r = _good_result()
    parsed = parse_result_dict(r)
    assert parsed.ok is True
    assert parsed.batch_count == 1
    assert parsed.batch_failed_at is None
    assert parsed.level_save_ok is True
    assert parsed.level_name == "First"
    assert parsed.self_verify_ok is True
    assert parsed.self_verify_missing == ()
    assert len(parsed.scene_snapshot) == 1
    assert parsed.editor_pid == 12345


def test_result_failure_with_op_index():
    r = build_result_dict(
        task_id="T", attempt=1, spec_file="T.attempt1.spec.json",
        started_at="t", completed_at="t",
        ok=False, error="batch op[2] failed",
        batch_count=3, batch_failed_at=2,
        batch_op_results=[
            {"op_index": 0, "ok": True, "result": {}},
            {"op_index": 1, "ok": True, "result": {}},
            {"op_index": 2, "ok": False, "error": "ValueError: bad type"},
        ],
        level_save_attempted=False, level_save_ok=False,
        level_name=None, level_save_error="skipped due to batch failure",
        self_verify_ok=False, self_verify_expected_count=5, self_verify_found_count=2,
        self_verify_missing=["A", "B", "C"],
        scene_snapshot=[],
    )
    parsed = parse_result_dict(r)
    assert parsed.ok is False
    assert parsed.batch_failed_at == 2
    assert parsed.self_verify_missing == ("A", "B", "C")


def test_parse_result_rejects_wrong_version():
    r = _good_result()
    r["version"] = 99
    with pytest.raises(ResultParseError, match="version"):
        parse_result_dict(r)


def test_parse_result_rejects_non_bool_ok():
    r = _good_result()
    r["ok"] = "yes"
    with pytest.raises(ResultParseError, match="ok"):
        parse_result_dict(r)


def test_parse_result_rejects_negative_failed_at():
    r = _good_result()
    r["batch"]["failed_at"] = -1
    with pytest.raises(ResultParseError, match="failed_at"):
        parse_result_dict(r)


def test_parse_result_accepts_failed_at_zero():
    """failed_at == 0 is legal (first op failed). Must not trip 'falsy' bug."""
    r = _good_result()
    r["batch"]["failed_at"] = 0
    parsed = parse_result_dict(r)
    assert parsed.batch_failed_at == 0


def test_parse_result_rejects_level_name_non_string():
    r = _good_result()
    r["level_save"]["level_name"] = 42
    with pytest.raises(ResultParseError, match="level_name"):
        parse_result_dict(r)


def test_parse_result_allows_optional_pid_and_version_omitted():
    r = _good_result()
    r["editor_pid"] = None
    r["xxproject_mcp_version"] = None
    parsed = parse_result_dict(r)
    assert parsed.editor_pid is None
    assert parsed.xxproject_mcp_version is None


# --- atomic_write_json ---


def test_atomic_write_creates_file_with_content(tmp_path: Path):
    target = tmp_path / "out" / "x.json"
    atomic_write_json(target, {"hello": "world"})
    assert target.exists()
    assert json.loads(target.read_text(encoding="utf-8")) == {"hello": "world"}


def test_atomic_write_overwrites_existing(tmp_path: Path):
    target = tmp_path / "x.json"
    target.write_text('{"old": true}', encoding="utf-8")
    atomic_write_json(target, {"new": True})
    assert json.loads(target.read_text(encoding="utf-8")) == {"new": True}


def test_atomic_write_no_tmp_left_behind(tmp_path: Path):
    """After successful write, only the final file exists — no .tmp residue."""
    target = tmp_path / "x.json"
    atomic_write_json(target, {"a": 1})
    leftovers = sorted(p.name for p in tmp_path.iterdir())
    assert leftovers == ["x.json"]


def test_atomic_write_unicode_preserved(tmp_path: Path):
    target = tmp_path / "x.json"
    atomic_write_json(target, {"name": "玩家_出生点"})
    parsed = json.loads(target.read_text(encoding="utf-8"))
    assert parsed["name"] == "玩家_出生点"


def test_atomic_write_pretty_printed(tmp_path: Path):
    target = tmp_path / "x.json"
    atomic_write_json(target, {"a": 1, "b": [2, 3]})
    text = target.read_text(encoding="utf-8")
    # indent=2 → multi-line output with 2-space indents
    assert "\n  " in text
