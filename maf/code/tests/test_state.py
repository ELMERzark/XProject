"""Tests for tools.state (agent-facing wrappers + human gate doc plumbing)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory.schema import HumanGateState, IssueSeverity, TaskState, VerifyKind
from xxproject_maf.tools import state as state_tool


@pytest.fixture(autouse=True)
def isolated_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Redirect paths.MEMORY_FILE / REPORTS_DIR into tmp_path so tests don't
    touch the real maf/memory or maf/reports trees."""
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    # Ensure dirs exist so write_file's parent-create works on first call.
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    # Restore default path resolution for subsequent tests.
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _seed_feature_and_task() -> tuple[str, str]:
    """Helper: seed one feature + one task, return (feature_id, task_id)."""
    from xxproject_maf.memory.store import ProjectStateStore
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("做一个 cube 主角")
    t = s.add_task(f.id, title="实现移动")
    return f.id, t.id


# --- read wrappers ---


def test_get_feature_queue_empty():
    assert state_tool.get_feature_queue() == []


def test_get_feature_queue_populated():
    _seed_feature_and_task()
    assert len(state_tool.get_feature_queue()) == 1


def test_get_open_issues_filters_closed():
    _, task_id = _seed_feature_and_task()
    iss1 = state_tool.record_issue("BuildVerifier", IssueSeverity.ERROR, "i1", task_id=task_id)
    iss2 = state_tool.record_issue("BuildVerifier", IssueSeverity.WARNING, "i2", task_id=task_id)
    # Close the first one via raw store call.
    from xxproject_maf.memory.store import ProjectStateStore
    ProjectStateStore(_paths.MEMORY_FILE).close_issue(iss1.id)

    open_issues = state_tool.get_open_issues()
    open_ids = {i.id for i in open_issues}
    assert iss2.id in open_ids
    assert iss1.id not in open_ids


def test_get_pending_human_gates_excludes_answered():
    _, task_id = _seed_feature_and_task()
    g1 = state_tool.request_human_gate(task_id, "q1?", write_evidence_doc=False)
    g2 = state_tool.request_human_gate(task_id, "q2?", write_evidence_doc=False)
    state_tool.answer_human_gate(g1.id, "yes")
    pending = state_tool.get_pending_human_gates()
    pending_ids = {g.id for g in pending}
    assert g2.id in pending_ids
    assert g1.id not in pending_ids


# --- write wrappers ---


def test_record_issue_accepts_string_severity():
    _, task_id = _seed_feature_and_task()
    iss = state_tool.record_issue("X", "error", "from string severity", task_id=task_id)
    assert iss.severity is IssueSeverity.ERROR


def test_update_task_state_accepts_string_state():
    _, task_id = _seed_feature_and_task()
    t = state_tool.update_task_state(task_id, "failing", last_error="cmake C2039", increment_attempts=True)
    assert t.state is TaskState.FAILING
    assert t.attempts == 1
    assert t.last_error == "cmake C2039"


def test_record_verify_run_accepts_string_kind():
    _, task_id = _seed_feature_and_task()
    v = state_tool.record_verify_run(task_id, "build", ok=False, errors=["C2039"])
    assert v.kind is VerifyKind.BUILD
    assert v.ok is False
    assert v.errors == ["C2039"]


# --- human gate doc plumbing ---


def test_request_human_gate_writes_evidence_doc():
    _, task_id = _seed_feature_and_task()
    gate = state_tool.request_human_gate(
        task_id,
        "手感是否符合 soulslike 期待？",
        options=["yes", "no", "需要调整"],
        evidence_paths=["maf/reports/editor_boot/T_1/full.log"],
    )
    doc = state_tool._human_gate_doc_path(gate.id)
    assert doc.exists()
    text = doc.read_text(encoding="utf-8-sig")
    assert "Human Gate" in text
    assert "手感是否符合 soulslike 期待？" in text
    assert "需要调整" in text
    assert "maf/reports/editor_boot/T_1/full.log" in text
    # Doc on disk must be CRLF + no BOM.
    data = doc.read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")


def test_request_human_gate_skip_doc_with_flag():
    _, task_id = _seed_feature_and_task()
    gate = state_tool.request_human_gate(task_id, "q?", write_evidence_doc=False)
    assert not state_tool._human_gate_doc_path(gate.id).exists()


def test_answer_human_gate_via_cli_path():
    _, task_id = _seed_feature_and_task()
    gate = state_tool.request_human_gate(task_id, "ok?", write_evidence_doc=False)
    answered = state_tool.answer_human_gate(gate.id, "yes")
    assert answered.state is HumanGateState.ANSWERED
    assert answered.answer == "yes"


def test_sync_human_gate_from_doc_pulls_user_answer(tmp_path: Path):
    _, task_id = _seed_feature_and_task()
    gate = state_tool.request_human_gate(task_id, "OK?")
    doc = state_tool._human_gate_doc_path(gate.id)

    # User edits the file: replace "(empty)" with their actual answer.
    text = doc.read_text(encoding="utf-8-sig")
    edited = text.replace("(empty)", "yes — 节奏可以")
    doc.write_text(edited, encoding="utf-8")

    answered = state_tool.sync_human_gate_from_doc(gate.id)
    assert answered.state is HumanGateState.ANSWERED
    assert "yes — 节奏可以" in (answered.answer or "")


def test_sync_human_gate_blank_keeps_pending():
    _, task_id = _seed_feature_and_task()
    gate = state_tool.request_human_gate(task_id, "OK?")
    # Don't edit the doc — placeholder "(empty)" remains.
    result = state_tool.sync_human_gate_from_doc(gate.id)
    assert result.state is HumanGateState.PENDING


def test_sync_human_gate_missing_doc_raises():
    with pytest.raises(FileNotFoundError):
        state_tool.sync_human_gate_from_doc("G_nonexistent")


# --- _extract_answer pure-function ---


def test_extract_answer_strips_runbook_hints():
    text = (
        "# Human Gate Gabc\n"
        "## 问题 (Question)\n"
        "ok?\n"
        "## 用户答复\n"
        "\n"
        "> 在此行下方填写你的答复（保留这一空行可被工具识别）。\n"
        "> 填好后跑 maf gate sync ...\n"
        "\n"
        "yes 同意\n"
    )
    assert state_tool._extract_answer(text) == "yes 同意"


def test_extract_answer_returns_empty_when_placeholder_present():
    text = "## 用户答复\n\n(empty)\n"
    assert state_tool._extract_answer(text) == ""


def test_extract_answer_stops_at_next_h2():
    text = "## 用户答复\nyes\n## next section\nblah\n"
    assert state_tool._extract_answer(text) == "yes"


def test_extract_answer_missing_marker_returns_empty():
    text = "no relevant heading here\n"
    assert state_tool._extract_answer(text) == ""
