"""Tests for memory.store (load/save/transaction/locking + ergonomic mutators)."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

import pytest

from xxproject_maf.memory.schema import (
    FeatureState,
    HumanGateState,
    IssueSeverity,
    ProjectState,
    TaskState,
    VerifyKind,
)
from xxproject_maf.memory.store import (
    ProjectStateStore,
    StateConflictError,
    StateLockError,
)


@pytest.fixture
def store(tmp_path: Path) -> ProjectStateStore:
    """A fresh store anchored at a tmp dir; no preexisting file."""
    return ProjectStateStore(tmp_path / "memory" / "project_state.json")


# --- load on missing / clean ---


def test_load_returns_empty_state_when_file_missing(store: ProjectStateStore):
    s = store.load()
    assert s.version == 2
    assert s.features == [] and s.tasks == []


def test_save_then_load_round_trip(store: ProjectStateStore):
    s = ProjectState()
    s.covered_modules.append("core_loop")
    store.save(s)
    re = store.load()
    assert re.covered_modules == ["core_loop"]


def test_save_writes_utf8_crlf_no_bom(store: ProjectStateStore):
    store.save(ProjectState())
    data = store.path.read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in data
    # No bare LFs.
    for i, b in enumerate(data):
        if b == 0x0A:
            assert i > 0 and data[i - 1] == 0x0D


def test_load_rejects_unsupported_version(store: ProjectStateStore):
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text(json.dumps({"version": 1, "runs": []}), encoding="utf-8")
    with pytest.raises(StateConflictError, match="version 1 not supported"):
        store.load()


def test_load_rejects_corrupt_json(store: ProjectStateStore):
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("{not json", encoding="utf-8")
    with pytest.raises(StateConflictError, match="corrupt"):
        store.load()


def test_load_rejects_non_object_root(store: ProjectStateStore):
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(StateConflictError, match="must be an object"):
        store.load()


def test_load_rejects_extra_fields(store: ProjectStateStore):
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text(
        json.dumps({"version": 2, "totally_made_up_field": True}), encoding="utf-8"
    )
    with pytest.raises(StateConflictError, match="schema validation"):
        store.load()


# --- transaction ---


def test_transaction_commits_on_clean_exit(store: ProjectStateStore):
    with store.transaction() as state:
        state.covered_modules.append("stats_balance")
    assert store.load().covered_modules == ["stats_balance"]


def test_transaction_does_not_save_on_exception(store: ProjectStateStore):
    store.save(ProjectState())  # baseline empty
    with pytest.raises(RuntimeError, match="boom"):
        with store.transaction() as state:
            state.covered_modules.append("ghost")
            raise RuntimeError("boom")
    # Disk untouched.
    assert store.load().covered_modules == []


def test_transaction_releases_lock_on_exception(store: ProjectStateStore):
    with pytest.raises(RuntimeError):
        with store.transaction():
            raise RuntimeError("fail")
    # Lock file should NOT linger.
    assert not store.lock_path.exists()
    # And we should immediately be able to take a new transaction.
    with store.transaction() as state:
        state.covered_modules.append("x")
    assert store.load().covered_modules == ["x"]


# --- locking ---


def test_lock_blocks_concurrent_writers(store: ProjectStateStore):
    """Hold the lock manually, confirm a second transaction times out fast."""
    store.path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(store.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        # Pretend another live process holds it.
        os.write(fd, str(os.getpid()).encode("utf-8"))
        with pytest.raises(StateLockError, match="could not acquire"):
            with store.transaction(timeout_sec=0.2):
                pass
    finally:
        os.close(fd)
        store.lock_path.unlink()


def test_stale_lock_is_reaped(store: ProjectStateStore):
    """A lock file pointing at a dead PID should be cleaned up automatically."""
    store.path.parent.mkdir(parents=True, exist_ok=True)
    # Use PID that's astronomically unlikely to be live.
    store.lock_path.write_text("999999999", encoding="utf-8")
    # Should succeed quickly because the holder is dead.
    with store.transaction(timeout_sec=2.0) as state:
        state.covered_modules.append("ok")
    assert not store.lock_path.exists()


def test_threaded_serialization(store: ProjectStateStore):
    """Two threads each appending a feature should serialize and both land."""
    errors: list[BaseException] = []
    barrier = threading.Barrier(2)

    def worker(text: str) -> None:
        try:
            barrier.wait()
            store.append_feature(text)
        except BaseException as exc:  # capture for assertion outside thread
            errors.append(exc)

    t1 = threading.Thread(target=worker, args=("alpha",))
    t2 = threading.Thread(target=worker, args=("beta",))
    t1.start(); t2.start(); t1.join(timeout=5); t2.join(timeout=5)

    assert not errors, errors
    texts = sorted(f.text for f in store.load().features)
    assert texts == ["alpha", "beta"]


# --- ergonomic mutators ---


def test_append_feature_state_default_is_pending(store: ProjectStateStore):
    f = store.append_feature("第三人称 soulslike")
    assert f.state is FeatureState.PENDING
    loaded = store.load()
    assert len(loaded.features) == 1
    assert loaded.features[0].text == "第三人称 soulslike"


def test_get_open_features_excludes_verified(store: ProjectStateStore):
    f1 = store.append_feature("a")
    f2 = store.append_feature("b")
    with store.transaction() as state:
        state.features[0].state = FeatureState.VERIFIED
    open_ids = {f.id for f in store.get_open_features()}
    assert open_ids == {f2.id}


def test_add_task_links_back_to_feature_and_advances_state(store: ProjectStateStore):
    f = store.append_feature("f1")
    assert f.state is FeatureState.PENDING
    t = store.add_task(f.id, title="implement player")
    loaded = store.load()
    feat = next(x for x in loaded.features if x.id == f.id)
    assert feat.state is FeatureState.IN_PROGRESS
    assert t.id in feat.task_ids
    assert any(x.id == t.id for x in loaded.tasks)


def test_add_task_unknown_feature_raises(store: ProjectStateStore):
    with pytest.raises(StateConflictError, match="feature not found"):
        store.add_task("F_DOES_NOT_EXIST", title="x")


def test_update_task_state_increments_attempts(store: ProjectStateStore):
    f = store.append_feature("f")
    t = store.add_task(f.id, title="t")
    store.update_task_state(t.id, TaskState.FAILING, last_error="cmake C2039", increment_attempts=True)
    store.update_task_state(t.id, TaskState.FAILING, increment_attempts=True)
    loaded = next(x for x in store.load().tasks if x.id == t.id)
    assert loaded.state is TaskState.FAILING
    assert loaded.attempts == 2
    assert loaded.last_error == "cmake C2039"


def test_record_verify_run_links_to_task(store: ProjectStateStore):
    f = store.append_feature("f")
    t = store.add_task(f.id, title="t")
    run = store.record_verify_run(t.id, VerifyKind.BUILD, ok=False, errors=["C2039", "C4819"])
    loaded = store.load()
    task = next(x for x in loaded.tasks if x.id == t.id)
    assert task.verify_run_ids == [run.id]
    saved_run = next(r for r in loaded.verify_runs if r.id == run.id)
    assert saved_run.errors == ["C2039", "C4819"]
    assert saved_run.ok is False


def test_open_and_close_issue(store: ProjectStateStore):
    f = store.append_feature("f")
    t = store.add_task(f.id, title="t")
    issue = store.open_issue(
        source="BuildVerifier",
        severity=IssueSeverity.ERROR,
        summary="missing include AzCore/Math/Vector3.h",
        task_id=t.id,
    )
    assert issue.open is True
    closed = store.close_issue(issue.id)
    assert closed.open is False
    assert closed.closed_at is not None


def test_human_gate_lifecycle(store: ProjectStateStore):
    f = store.append_feature("f")
    t = store.add_task(f.id, title="t")
    gate = store.queue_human_gate(
        t.id,
        question="手感是否符合 soulslike 期待？",
        options=["yes", "no", "需要调整"],
        evidence_paths=["maf/reports/editor_boot/T1/full.log"],
    )
    assert gate.state is HumanGateState.PENDING
    answered = store.answer_human_gate(gate.id, "yes")
    assert answered.state is HumanGateState.ANSWERED
    assert answered.answer == "yes"
    assert answered.answered_at is not None


def test_double_answer_is_rejected(store: ProjectStateStore):
    f = store.append_feature("f")
    t = store.add_task(f.id, title="t")
    g = store.queue_human_gate(t.id, question="?")
    store.answer_human_gate(g.id, "first")
    with pytest.raises(StateConflictError, match="cannot answer again"):
        store.answer_human_gate(g.id, "second")


def test_queue_human_gate_unknown_task(store: ProjectStateStore):
    with pytest.raises(StateConflictError, match="task not found"):
        store.queue_human_gate("T_DNE", question="?")


def test_update_component_state_first_time_requires_paths(store: ProjectStateStore):
    with pytest.raises(StateConflictError, match="requires"):
        store.update_component_state("PlayerControllerComponent")


def test_update_component_state_round_trip(store: ProjectStateStore):
    cs = store.update_component_state(
        "PlayerControllerComponent",
        module_id="core_loop",
        h_path="Gem/Source/CoreLoop/PlayerControllerComponent.h",
        cpp_path="Gem/Source/CoreLoop/PlayerControllerComponent.cpp",
    )
    assert cs.passes_completed == 0
    cs2 = store.update_component_state(
        "PlayerControllerComponent",
        last_verify_ok=True,
        increment_passes=True,
    )
    assert cs2.passes_completed == 1
    assert cs2.last_verify_ok is True
    assert cs2.last_verified_at is not None
    assert cs2.module_id == "core_loop"  # carried through


def test_save_human_gate_chinese_round_trip(store: ProjectStateStore):
    f = store.append_feature("做一个 soulslike 原型")
    t = store.add_task(f.id, title="实现 cube 移动")
    store.queue_human_gate(t.id, question="移动手感是否需要更紧凑？", options=["紧凑", "保持当前"])
    raw = store.path.read_text(encoding="utf-8")
    assert "做一个 soulslike 原型" in raw
    assert "移动手感是否需要更紧凑？" in raw
    assert "\\u" not in raw  # ensure_ascii=False worked


def test_path_lock_filename(store: ProjectStateStore):
    assert store.lock_path.name == "project_state.json.lock"
