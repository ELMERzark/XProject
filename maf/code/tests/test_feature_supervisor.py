"""Tests for FeatureSupervisor (LLM feature → task decomposition)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import Feature, FeatureState, ProjectStateStore
from xxproject_maf.supervisors import (
    DecomposeResult,
    FeatureSupervisor,
    TaskBlueprint,
)


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


# --- mock LLM client (same shape as elsewhere) ---


@dataclass
class _Msg:
    content: str


@dataclass
class _Choice:
    message: _Msg
    finish_reason: str = "stop"


@dataclass
class _Resp:
    choices: list[_Choice]
    usage: Any = None


class _Completions:
    def __init__(self, *, response=None, exc=None, capture=None):
        self._response = response
        self._exc = exc
        self.capture = capture if capture is not None else {}

    def create(self, **kwargs):
        self.capture.update(kwargs)
        if self._exc is not None:
            raise self._exc
        return self._response


def _client(*, content: str = "", exc: Exception | None = None) -> Any:
    response = _Resp(choices=[_Choice(message=_Msg(content=content))])
    capture: dict = {}
    return type("C", (), {
        "chat": type("Chat", (), {
            "completions": _Completions(response=response, exc=exc, capture=capture),
        })(),
        "_capture": capture,
    })()


def _seed_feature(text: str = "做一个 cube 主角") -> Feature:
    s = ProjectStateStore(_paths.MEMORY_FILE)
    return s.append_feature(text)


# --- happy path ---


def test_decompose_returns_parsed_blueprints():
    payload = {
        "summary": "split into 3 tasks",
        "tasks": [
            {"title": "implement Player.h skeleton", "description": "...",
             "specialist_role": "gameplay_programmer"},
            {"title": "implement Player.cpp", "description": "...",
             "specialist_role": "gameplay_programmer"},
            {"title": "design balance table", "description": "...",
             "specialist_role": "system_designer"},
        ],
    }
    feature = _seed_feature()
    sup = FeatureSupervisor(llm_client=_client(content="```json\n" + json.dumps(payload) + "\n```"))
    out = sup.decompose(feature)
    assert isinstance(out, DecomposeResult)
    assert out.used_fallback is False
    assert len(out.blueprints) == 3
    assert out.blueprints[0].specialist_role == "gameplay_programmer"
    assert out.summary.startswith("split")


def test_decompose_caps_at_max_tasks():
    payload = {"summary": "many", "tasks": [
        {"title": f"task {i}", "description": "x", "specialist_role": "generic"} for i in range(20)
    ]}
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)), max_tasks=4)
    out = sup.decompose(_seed_feature())
    assert len(out.blueprints) == 4


def test_decompose_truncates_long_titles():
    payload = {
        "summary": "x",
        "tasks": [{"title": "X" * 200, "description": "...", "specialist_role": "generic"}],
    }
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)))
    out = sup.decompose(_seed_feature())
    assert len(out.blueprints[0].title) <= 120
    assert out.blueprints[0].title.endswith("...")


def test_decompose_normalizes_role_to_generic_for_garbage():
    payload = {"summary": "x", "tasks": [
        {"title": "t", "description": "d", "specialist_role": "weird role!@#"},
    ]}
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)))
    out = sup.decompose(_seed_feature())
    assert out.blueprints[0].specialist_role == "generic"


def test_decompose_drops_entries_without_title():
    payload = {"summary": "x", "tasks": [
        {"description": "no title here", "specialist_role": "generic"},
        {"title": "real one", "description": "d", "specialist_role": "generic"},
    ]}
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)))
    out = sup.decompose(_seed_feature())
    assert len(out.blueprints) == 1
    assert out.blueprints[0].title == "real one"


def test_decompose_human_gate_flag_passes_through():
    payload = {"summary": "x", "tasks": [
        {"title": "ship M1", "description": "d", "specialist_role": "generic",
         "requires_human_gate": True},
    ]}
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)))
    out = sup.decompose(_seed_feature())
    assert out.blueprints[0].requires_human_gate is True


# --- fallback paths (degrade to 1-task) ---


def test_fallback_when_llm_transport_fails():
    import socket
    sup = FeatureSupervisor(llm_client=_client(exc=socket.timeout("net down")))
    out = sup.decompose(_seed_feature("做一个 cube 主角"))
    assert out.used_fallback is True
    assert out.error and "net down" in out.error
    assert len(out.blueprints) == 1
    assert out.blueprints[0].title == "做一个 cube 主角"


def test_fallback_when_response_is_not_json():
    sup = FeatureSupervisor(llm_client=_client(content="prose, not json"))
    out = sup.decompose(_seed_feature())
    assert out.used_fallback is True
    assert "JSON decode error" in (out.error or "")


def test_fallback_when_top_level_not_dict():
    sup = FeatureSupervisor(llm_client=_client(content="[1, 2, 3]"))
    out = sup.decompose(_seed_feature())
    assert out.used_fallback is True
    assert "object" in (out.error or "")


def test_fallback_when_tasks_field_missing():
    sup = FeatureSupervisor(llm_client=_client(content='{"summary": "x"}'))
    out = sup.decompose(_seed_feature())
    assert out.used_fallback is True


def test_fallback_when_tasks_field_empty():
    sup = FeatureSupervisor(llm_client=_client(content='{"summary": "x", "tasks": []}'))
    out = sup.decompose(_seed_feature())
    assert out.used_fallback is True


def test_fallback_when_all_task_entries_invalid():
    payload = {"summary": "x", "tasks": [
        {"description": "no title"},
        "not a dict",
        {"title": "   "},
    ]}
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)))
    out = sup.decompose(_seed_feature())
    assert out.used_fallback is True


def test_fallback_truncates_long_feature_text():
    long_text = "X" * 200
    sup = FeatureSupervisor(llm_client=_client(content="not json"))
    out = sup.decompose(_seed_feature(long_text))
    assert out.used_fallback
    assert len(out.blueprints[0].title) <= 120
    assert out.blueprints[0].title.endswith("...")


# --- decompose_into_store (idempotent) ---


def test_decompose_into_store_creates_tasks_and_links_them():
    feature = _seed_feature("F1")
    payload = {"summary": "x", "tasks": [
        {"title": "T1 title", "description": "T1 desc", "specialist_role": "gameplay_programmer"},
        {"title": "T2 title", "description": "T2 desc", "specialist_role": "test_writer"},
    ]}
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)))
    s = ProjectStateStore(_paths.MEMORY_FILE)
    tasks = sup.decompose_into_store(feature.id, s)
    assert len(tasks) == 2
    assert tasks[0].title == "T1 title"
    assert tasks[1].specialist_role == "test_writer"
    state = s.load()
    feat = next(f for f in state.features if f.id == feature.id)
    assert len(feat.task_ids) == 2
    assert feat.state is FeatureState.IN_PROGRESS


def test_decompose_into_store_is_idempotent():
    feature = _seed_feature()
    payload = {"summary": "x", "tasks": [
        {"title": "T1", "description": "d", "specialist_role": "generic"},
    ]}
    client = _client(content=json.dumps(payload))
    sup = FeatureSupervisor(llm_client=client)
    s = ProjectStateStore(_paths.MEMORY_FILE)

    first = sup.decompose_into_store(feature.id, s)
    second = sup.decompose_into_store(feature.id, s)
    assert [t.id for t in first] == [t.id for t in second]
    # Second call must NOT have invoked the LLM again.
    # Mock client only has one capture; if create() ran twice the dict would
    # still hold the same keys but the "calls" notion isn't tracked. Instead
    # we assert by counting tasks in store: only 1.
    state = s.load()
    feat = next(f for f in state.features if f.id == feature.id)
    assert len(feat.task_ids) == 1


def test_decompose_into_store_unknown_feature_raises():
    s = ProjectStateStore(_paths.MEMORY_FILE)
    payload = {"summary": "x", "tasks": [{"title": "T", "description": "d"}]}
    sup = FeatureSupervisor(llm_client=_client(content=json.dumps(payload)))
    with pytest.raises(KeyError):
        sup.decompose_into_store("F_DNE", s)


# --- prompt content ---


def test_user_prompt_includes_feature_text():
    payload = {"summary": "s", "tasks": [{"title": "T", "description": "d"}]}
    client = _client(content=json.dumps(payload))
    feature = _seed_feature("做一个 soulslike 原型")
    FeatureSupervisor(llm_client=client).decompose(feature)
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "做一个 soulslike 原型" in user_msg["content"]
    assert feature.id in user_msg["content"]


def test_system_prompt_includes_role_and_format():
    payload = {"summary": "s", "tasks": [{"title": "T", "description": "d"}]}
    client = _client(content=json.dumps(payload))
    FeatureSupervisor(
        role="You are a TEST DECOMPOSER who only outputs 1 task.",
        llm_client=client,
    ).decompose(_seed_feature())
    sys_msg = next(m for m in client._capture["messages"] if m["role"] == "system")
    assert "TEST DECOMPOSER" in sys_msg["content"]
    assert "fenced ```json block" in sys_msg["content"]
    assert "tasks" in sys_msg["content"]


def test_max_tokens_and_model_forwarded():
    payload = {"summary": "s", "tasks": [{"title": "T", "description": "d"}]}
    client = _client(content=json.dumps(payload))
    FeatureSupervisor(
        model="deepseek-chat", max_tokens=1024, temperature=0.3, llm_client=client,
    ).decompose(_seed_feature())
    sent = client._capture
    assert sent["model"] == "deepseek-chat"
    assert sent["max_tokens"] == 1024
    assert sent["temperature"] == 0.3


# --- audit dump ---


def test_audit_doc_landed_for_happy_path():
    payload = {"summary": "x", "tasks": [
        {"title": "T1", "description": "d", "specialist_role": "gameplay_programmer"},
    ]}
    feature = _seed_feature()
    FeatureSupervisor(llm_client=_client(content=json.dumps(payload))).decompose(feature)
    audit_root = _paths.REPORTS_DIR / "feature_supervisor" / feature.id
    assert audit_root.exists()
    md_files = list(audit_root.rglob("decompose.md"))
    assert len(md_files) == 1
    text = md_files[0].read_text(encoding="utf-8-sig")
    assert "FeatureSupervisor Audit" in text
    assert "tasks_returned: `1`" in text
    assert "used_fallback: `False`" in text
    assert "T1" in text
    data = md_files[0].read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")


def test_audit_doc_records_fallback():
    feature = _seed_feature()
    FeatureSupervisor(llm_client=_client(content="not json")).decompose(feature)
    audit_root = _paths.REPORTS_DIR / "feature_supervisor" / feature.id
    md_files = list(audit_root.rglob("decompose.md"))
    text = md_files[0].read_text(encoding="utf-8-sig")
    assert "used_fallback: `True`" in text
    assert "JSON decode error" in text


# --- default-role prompt anti-overdecomposition guidance ---


def test_default_role_carries_sizing_rule():
    """The default role must explicitly enumerate sizing buckets — this is
    the lesson from smoke 2 where the supervisor expanded one simple feature
    into 11 tasks."""
    from xxproject_maf.supervisors.feature_supervisor import _DEFAULT_ROLE
    # Sizing buckets explicitly named.
    assert "Simple feature" in _DEFAULT_ROLE
    assert "Medium feature" in _DEFAULT_ROLE
    assert "Complex feature" in _DEFAULT_ROLE
    # Concrete number anchors for the simple case.
    assert "1-3 tasks" in _DEFAULT_ROLE


def test_default_role_lists_anti_patterns():
    """Anti-patterns must be enumerated so the LLM knows what NOT to emit."""
    from xxproject_maf.supervisors.feature_supervisor import _DEFAULT_ROLE
    # The four named anti-patterns.
    role_lower = _DEFAULT_ROLE.lower()
    assert "per-method work" in role_lower
    assert "bag-of-getters" in role_lower
    assert "multiple test files" in role_lower
    # The anti-pattern section uses bold MERGE / DO NOT to emphasize.
    assert "MERGE" in _DEFAULT_ROLE
    assert "DO NOT" in _DEFAULT_ROLE


def test_default_role_includes_worked_example():
    """A concrete WRONG vs RIGHT example anchors the abstract rules.
    Specifically we use the smoke 2 feature to drive it home."""
    from xxproject_maf.supervisors.feature_supervisor import _DEFAULT_ROLE
    assert "PlayerControllerComponent" in _DEFAULT_ROLE
    assert "WRONG" in _DEFAULT_ROLE
    assert "RIGHT" in _DEFAULT_ROLE
    # Numerical anchor: 11 tasks is the exact smoke 2 over-decomposition.
    assert "11 tasks" in _DEFAULT_ROLE


def test_default_role_caps_complexity_at_10_with_split_advice():
    """At the upper bound, the role tells the supervisor to push the
    complexity back to the user instead of decomposing further."""
    from xxproject_maf.supervisors.feature_supervisor import _DEFAULT_ROLE
    assert "10 tasks max" in _DEFAULT_ROLE
    assert "user" in _DEFAULT_ROLE.lower()
    # Hints at user-driven splitting.
    assert "maf add" in _DEFAULT_ROLE
