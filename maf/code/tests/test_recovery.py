"""Tests for ``xxproject_maf.tools.recovery.clean_stuck`` — V9.6.

The CLI ``maf clean stuck`` is a thin wrapper around this; its tests
in ``test_cli.py`` exercise the wrapper. These tests cover the shared
helper directly + the MainLoop auto-recovery wiring."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import (
    FeatureState,
    ProjectStateStore,
    TaskState,
)
from xxproject_maf.tools.recovery import clean_stuck


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _seed_stuck_task(state: TaskState):
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("test feature")
    t = s.add_task(f.id, title="stuck task", specialist_role="level_designer")
    s.update_task_state(t.id, state)
    return f.id, t.id


def _drop_result(task_id: str, attempt: int, ok: bool):
    qdir = _paths.MAF_ROOT / "mcp_queue"
    qdir.mkdir(parents=True, exist_ok=True)
    p = qdir / f"{task_id}.attempt{attempt}.result.json"
    p.write_text(json.dumps({
        "version": 1, "task_id": task_id, "attempt": attempt, "ok": ok,
    }), encoding="utf-8")


# --- core helper ---


def test_no_candidates_returns_zero_counts():
    out = clean_stuck()
    assert out["candidates_seen"] == 0
    assert out["would_clean"] == []
    assert out["cleaned"] == []
    assert out["skipped"] == []
    assert out["features_cascaded"] == []


def test_in_progress_with_ok_result_gets_verified():
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result(tid, 1, ok=True)
    out = clean_stuck()
    assert out["candidates_seen"] == 1
    assert out["would_clean"] == [tid]
    assert out["cleaned"] == [tid]
    # State is now VERIFIED on disk.
    s = ProjectStateStore(_paths.MEMORY_FILE)
    task = next(t for t in s.load().tasks if t.id == tid)
    assert task.state is TaskState.VERIFIED


def test_failing_with_ok_result_gets_verified():
    """V9.6: FAILING state is in stuck states too — V9.x M4 hit this
    repeatedly when 5-attempt loop accumulated FAILING transitions."""
    fid, tid = _seed_stuck_task(TaskState.FAILING)
    _drop_result(tid, 3, ok=True)
    out = clean_stuck()
    assert tid in out["cleaned"]


def test_in_progress_with_no_result_gets_skipped():
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    out = clean_stuck()
    assert out["cleaned"] == []
    assert any(s["task_id"] == tid and "no result" in s["reason"] for s in out["skipped"])


def test_in_progress_with_ok_false_result_gets_skipped():
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result(tid, 1, ok=False)
    out = clean_stuck()
    assert out["cleaned"] == []
    assert any("ok=false" in s["reason"] for s in out["skipped"])


def test_picks_latest_attempt_result():
    """Multiple attempt result files → highest N wins."""
    fid, tid = _seed_stuck_task(TaskState.FAILING)
    _drop_result(tid, 1, ok=False)
    _drop_result(tid, 2, ok=True)
    out = clean_stuck()
    assert tid in out["cleaned"]


def test_dry_run_does_not_mutate():
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result(tid, 1, ok=True)
    out = clean_stuck(dry_run=True)
    assert out["would_clean"] == [tid]
    assert out["cleaned"] == []
    s = ProjectStateStore(_paths.MEMORY_FILE)
    task = next(t for t in s.load().tasks if t.id == tid)
    assert task.state is TaskState.IN_PROGRESS    # untouched


def test_target_task_id_restricts_scope():
    fid_a, tid_a = _seed_stuck_task(TaskState.IN_PROGRESS)
    fid_b, tid_b = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result(tid_a, 1, ok=True)
    _drop_result(tid_b, 1, ok=True)
    out = clean_stuck(target_task_id=tid_a)
    assert out["cleaned"] == [tid_a]
    assert out["candidates_seen"] == 1
    s = ProjectStateStore(_paths.MEMORY_FILE)
    states = {t.id: t.state for t in s.load().tasks}
    assert states[tid_a] is TaskState.VERIFIED
    assert states[tid_b] is TaskState.IN_PROGRESS    # untouched


def test_target_unknown_task_returns_zero_no_error():
    """Unknown / not-stuck target_task_id returns all-zero output (no
    raise). CLI surfaces 'task not found' separately if it cares."""
    out = clean_stuck(target_task_id="Tnope")
    assert out["candidates_seen"] == 0
    assert out["cleaned"] == []


def test_feature_cascade_when_all_tasks_verified():
    """If a feature's last stuck task gets verified by recovery, the
    feature should also be marked VERIFIED."""
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("multi-task feat")
    t1 = s.add_task(f.id, title="T1", specialist_role="level_designer")
    t2 = s.add_task(f.id, title="T2", specialist_role="level_designer")
    # T1 already verified; T2 stuck IN_PROGRESS but with successful result
    s.update_task_state(t1.id, TaskState.VERIFIED)
    s.update_task_state(t2.id, TaskState.IN_PROGRESS)
    _drop_result(t2.id, 1, ok=True)

    out = clean_stuck()
    assert t2.id in out["cleaned"]
    assert f.id in out["features_cascaded"]
    s2 = ProjectStateStore(_paths.MEMORY_FILE)
    feat = next(x for x in s2.load().features if x.id == f.id)
    assert feat.state is FeatureState.VERIFIED


def test_does_not_touch_human_gate_tasks():
    """V9.6 design choice: HUMAN_GATE means a real human decision is
    needed. Auto-recovery silently sweeping it would risk hiding a
    legitimate failure."""
    fid, tid = _seed_stuck_task(TaskState.HUMAN_GATE)
    _drop_result(tid, 5, ok=True)    # would be ok=true but we still skip
    out = clean_stuck()
    assert tid not in out["cleaned"]
    assert out["candidates_seen"] == 0    # HUMAN_GATE not in stuck-states
    s = ProjectStateStore(_paths.MEMORY_FILE)
    task = next(t for t in s.load().tasks if t.id == tid)
    assert task.state is TaskState.HUMAN_GATE


def test_no_queue_dir_returns_zero_no_error():
    """If maf/mcp_queue/ doesn't exist, recovery still works — every
    stuck task just gets the 'no result file' skip reason."""
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    # Don't create mcp_queue
    out = clean_stuck()
    assert out["cleaned"] == []
    assert any("no result file" in s["reason"] for s in out["skipped"])
