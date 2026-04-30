"""Tests for memory.schema (pure pydantic, no I/O)."""
from __future__ import annotations

import json
import re

import pytest
from pydantic import ValidationError

from xxproject_maf.memory.schema import (
    ComponentState,
    Feature,
    FeatureState,
    HumanGate,
    HumanGateState,
    Issue,
    IssueSeverity,
    ProjectState,
    Task,
    TaskState,
    VerifyKind,
    VerifyRun,
    new_id,
)


# --- new_id ---


def test_new_id_returns_prefixed_short_string():
    fid = new_id("feature")
    assert fid.startswith("F")
    assert len(fid) == 7  # "F" + 6 chars


def test_new_id_each_kind_has_distinct_prefix():
    prefixes = {new_id(k)[0] for k in ("feature", "task", "verify", "issue", "gate")}
    assert prefixes == {"F", "T", "V", "I", "G"}


def test_new_id_uniqueness_across_many_calls():
    ids = {new_id("task") for _ in range(2000)}
    assert len(ids) == 2000  # collision rate must be near zero at this scale


def test_new_id_rejects_unknown_kind():
    with pytest.raises(ValueError, match="unknown id kind"):
        new_id("widget")


def test_new_id_chars_are_alphanumeric():
    pattern = re.compile(r"^[A-Z][A-Za-z0-9]{6}$")
    for kind in ("feature", "task", "verify", "issue", "gate"):
        assert pattern.match(new_id(kind))


# --- defaults ---


def test_project_state_defaults_to_v2_empty():
    s = ProjectState()
    assert s.version == 2
    assert s.features == []
    assert s.tasks == []
    assert s.verify_runs == []
    assert s.issues == []
    assert s.human_gate_pending == []
    assert s.component_state == {}
    assert s.covered_modules == []


def test_feature_default_state_is_pending():
    f = Feature(text="做一个 cube")
    assert f.state is FeatureState.PENDING
    assert f.task_ids == []
    assert f.id.startswith("F")
    assert f.created_at  # ISO string


def test_task_defaults():
    t = Task(feature_id="F1", title="t")
    assert t.state is TaskState.PENDING
    assert t.attempts == 0
    assert t.requires_human_gate is False
    assert t.last_error is None
    assert t.commit_shas == []


def test_human_gate_default_state_is_pending():
    g = HumanGate(task_id="T1", question="q?")
    assert g.state is HumanGateState.PENDING
    assert g.options == []
    assert g.evidence_paths == []
    assert g.answer is None


# --- enum string round-trip ---


def test_enums_serialize_as_strings_in_json():
    s = ProjectState()
    s.features.append(Feature(text="x", state=FeatureState.IN_PROGRESS))
    s.tasks.append(Task(feature_id=s.features[0].id, title="y", state=TaskState.HUMAN_GATE))
    s.verify_runs.append(
        VerifyRun(task_id=s.tasks[0].id, kind=VerifyKind.BUILD, ok=False, errors=["e"])
    )
    dumped = s.model_dump(mode="json")
    j = json.dumps(dumped, ensure_ascii=False)
    assert '"in_progress"' in j
    assert '"human_gate"' in j
    assert '"build"' in j


def test_enum_round_trip_json():
    s = ProjectState()
    f = Feature(text="t", state=FeatureState.BLOCKED)
    s.features.append(f)
    s.issues.append(Issue(source="X", severity=IssueSeverity.CRITICAL, summary="bad"))
    dumped = s.model_dump(mode="json")
    rehydrated = ProjectState.model_validate(dumped)
    assert rehydrated.features[0].state is FeatureState.BLOCKED
    assert rehydrated.issues[0].severity is IssueSeverity.CRITICAL


# --- forbid extras ---


def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        Feature(text="x", typo_field=1)


def test_extra_fields_rejected_at_root():
    with pytest.raises(ValidationError):
        ProjectState.model_validate({"version": 2, "unknown_top": 1})


# --- component state ---


def test_component_state_minimal_construction():
    cs = ComponentState(
        class_name="PlayerControllerComponent",
        module_id="core_loop",
        h_path="Gem/Source/CoreLoop/PlayerControllerComponent.h",
        cpp_path="Gem/Source/CoreLoop/PlayerControllerComponent.cpp",
    )
    assert cs.passes_completed == 0
    assert cs.last_verified_at is None
    assert cs.last_verify_ok is None


# --- whole state JSON round-trip ---


def test_whole_state_json_round_trip_unicode():
    s = ProjectState()
    f = s.features
    f.append(Feature(text="第三人称 soulslike 原型"))
    f.append(Feature(text="补充技能系统", state=FeatureState.IN_PROGRESS))
    s.tasks.append(Task(feature_id=f[0].id, title="实现 cube 主角移动", description="WASD + roll"))

    dumped_text = json.dumps(s.model_dump(mode="json"), ensure_ascii=False, indent=2)
    rehydrated = ProjectState.model_validate(json.loads(dumped_text))
    assert rehydrated.features[0].text == "第三人称 soulslike 原型"
    assert rehydrated.tasks[0].title == "实现 cube 主角移动"


# --- validate_assignment behavior ---


def test_validate_assignment_catches_bad_state():
    f = Feature(text="x")
    with pytest.raises(ValidationError):
        f.state = "not_a_real_state"  # type: ignore[assignment]
