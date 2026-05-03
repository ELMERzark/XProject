"""End-to-end CLI tests using ``cli.main.main(argv)`` in-process.

Why not subprocess? Subprocess tests are slow + brittle on Windows because
of console code page issues. ``cli.main.main`` returns the exit code instead
of calling ``sys.exit``, so we can drive it directly. Each test redirects
the project root via ``MAF_PROJECT_ROOT`` so memory writes land in tmp_path.
"""
from __future__ import annotations

import io
import json
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.cli.main import main as cli_main


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Redirect MAF_PROJECT_ROOT into tmp_path so the CLI writes memory there."""
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _run(argv: list[str]) -> tuple[int, str, str]:
    """Run ``cli_main(argv)``; return (exit_code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli_main(argv)
    return code, out.getvalue(), err.getvalue()


# --- top-level dispatcher ---


def test_no_subcommand_prints_help_and_returns_2():
    # argparse with required=True on the subparsers raises SystemExit(2).
    with pytest.raises(SystemExit) as exc_info:
        cli_main([])
    assert exc_info.value.code == 2


def test_unknown_verb_returns_2():
    with pytest.raises(SystemExit):
        cli_main(["bogus"])


# --- status ---


def test_status_on_empty_state(capsys):
    code, out, err = _run(["status"])
    assert code == 0, err
    assert "Memory" in out
    assert "Features" in out
    assert "(no features yet" in out


def test_status_json_mode_returns_counts():
    code, out, _ = _run(["--mode", "json", "status"])
    assert code == 0
    payload = json.loads(out)
    assert payload["version"] == 2
    assert payload["features"]["total"] == 0
    assert payload["tasks"]["total"] == 0
    assert payload["pending_gates"] == 0


# --- add ---


def test_add_appends_feature_and_persists():
    code, out, _ = _run(["add", "做一个 cube 主角"])
    assert code == 0
    assert "Queued feature" in out
    # Memory file landed.
    assert _paths.MEMORY_FILE.exists()
    raw = _paths.MEMORY_FILE.read_text(encoding="utf-8")
    assert "做一个 cube 主角" in raw


def test_add_empty_text_rejected():
    code, _, err = _run(["add", "   "])
    assert code == 2
    assert "must not be empty" in err


def test_add_json_mode_returns_feature_payload():
    code, out, _ = _run(["--mode", "json", "add", "feature-A"])
    assert code == 0
    payload = json.loads(out)
    assert payload["state"] == "pending"
    assert payload["text"] == "feature-A"
    assert payload["id"].startswith("F")


# --- feature list ---


def test_feature_list_empty():
    code, out, _ = _run(["feature", "list"])
    assert code == 0
    assert "(no features)" in out


def test_feature_list_after_add():
    _run(["add", "feat-1"])
    _run(["add", "feat-2"])
    code, out, _ = _run(["feature", "list"])
    assert code == 0
    assert "feat-1" in out
    assert "feat-2" in out


def test_feature_list_json():
    _run(["add", "feat-1"])
    code, out, _ = _run(["--mode", "json", "feature", "list"])
    assert code == 0
    items = json.loads(out)
    assert len(items) == 1
    assert items[0]["text"] == "feat-1"


# --- task list ---


def test_task_list_empty():
    code, out, _ = _run(["task", "list"])
    assert code == 0


def test_task_list_filter_by_feature():
    # Seed a feature + tasks via store API directly (CLI does not yet expose `task add`).
    from xxproject_maf.memory import ProjectStateStore
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f1 = s.append_feature("F1")
    f2 = s.append_feature("F2")
    s.add_task(f1.id, title="t in F1")
    s.add_task(f2.id, title="t in F2")

    code, out, _ = _run(["task", "list", "--feature", f1.id])
    assert code == 0
    assert "t in F1" in out
    assert "t in F2" not in out


def test_task_list_filter_by_state():
    from xxproject_maf.memory import ProjectStateStore, TaskState
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("F")
    t1 = s.add_task(f.id, title="alpha")
    s.add_task(f.id, title="beta")
    s.update_task_state(t1.id, TaskState.VERIFIED)

    code, out, _ = _run(["task", "list", "--state", "verified"])
    assert code == 0
    assert "alpha" in out
    assert "beta" not in out


# --- gate list / show / answer / sync ---


def _seed_gate() -> tuple[str, str]:
    """Helper: feature + task + pending gate. Returns (task_id, gate_id)."""
    from xxproject_maf.memory import ProjectStateStore
    from xxproject_maf.tools import state as state_tool
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("F")
    t = s.add_task(f.id, title="T")
    g = state_tool.request_human_gate(t.id, "Is this fine?")
    return t.id, g.id


def test_gate_list_pending():
    _, gate_id = _seed_gate()
    code, out, _ = _run(["gate", "list"])
    assert code == 0
    assert gate_id in out


def test_gate_list_all_includes_answered():
    _, gate_id = _seed_gate()
    _run(["gate", "answer", gate_id, "yes"])
    # default `gate list` excludes answered
    _, out_default, _ = _run(["gate", "list"])
    assert gate_id not in out_default
    # `--all` includes them
    _, out_all, _ = _run(["gate", "list", "--all"])
    assert gate_id in out_all


def test_gate_show_existing():
    task_id, gate_id = _seed_gate()
    code, out, _ = _run(["gate", "show", gate_id])
    assert code == 0
    assert gate_id in out
    assert task_id in out
    assert "Is this fine?" in out


def test_gate_show_unknown_returns_1():
    code, _, err = _run(["gate", "show", "G_DNE"])
    assert code == 1
    assert "not found" in err


def test_gate_answer_marks_answered():
    _, gate_id = _seed_gate()
    code, out, _ = _run(["gate", "answer", gate_id, "yes — looks good"])
    assert code == 0
    assert "answered" in out
    # Verify state in memory.
    from xxproject_maf.memory import HumanGateState, ProjectStateStore
    gates = ProjectStateStore(_paths.MEMORY_FILE).load().human_gate_pending
    answered = next(g for g in gates if g.id == gate_id)
    assert answered.state is HumanGateState.ANSWERED
    assert answered.answer == "yes — looks good"


def test_gate_answer_empty_rejected():
    _, gate_id = _seed_gate()
    code, _, err = _run(["gate", "answer", gate_id, "   "])
    assert code == 2
    assert "must not be empty" in err


def test_gate_answer_double_returns_1():
    _, gate_id = _seed_gate()
    _run(["gate", "answer", gate_id, "yes"])
    code, _, err = _run(["gate", "answer", gate_id, "yes again"])
    assert code == 1
    assert "cannot answer again" in err


def test_gate_sync_from_doc():
    _, gate_id = _seed_gate()
    # User edits the doc.
    from xxproject_maf.tools import state as state_tool
    doc = state_tool._human_gate_doc_path(gate_id)
    text = doc.read_text(encoding="utf-8-sig").replace("(empty)", "yes — synced")
    doc.write_text(text, encoding="utf-8")

    code, out, _ = _run(["gate", "sync", gate_id])
    assert code == 0
    assert "synced from doc" in out


def test_gate_sync_blank_doc_returns_1():
    _, gate_id = _seed_gate()
    code, _, err = _run(["gate", "sync", gate_id])
    assert code == 1
    assert "still pending" in err


# --- tool grep ---


def test_tool_grep_finds_matches(tmp_path: Path):
    src = tmp_path / "src.py"
    src.write_text("def hello(): pass\nclass Goodbye: pass\n", encoding="utf-8")
    code, out, _ = _run(["tool", "grep", r"def \w+", "--root", str(tmp_path), "--glob", "*.py"])
    assert code == 0
    # tmp_path on Windows can exceed the 60-char column width and truncate the
    # filename in the table view; assert on match text + line number instead.
    assert "def hello(): pass" in out
    assert "1" in out  # line number column


def test_tool_grep_json_mode(tmp_path: Path):
    src = tmp_path / "x.md"
    src.write_text("# 设计\nhello world\n", encoding="utf-8")
    code, out, _ = _run([
        "--mode", "json", "tool", "grep", r"hello",
        "--root", str(tmp_path), "--glob", "*.md",
    ])
    assert code == 0
    items = json.loads(out)
    assert len(items) == 1
    assert items[0]["match"] == "hello"


# --- tool commit (uses real git, gated on git availability) ---


def test_tool_commit_with_real_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import shutil
    if not shutil.which("git"):
        pytest.skip("git not on PATH")
    import subprocess
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "x@x"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "x"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=tmp_path, check=True)
    f = tmp_path / "a.txt"
    f.write_text("hello", encoding="utf-8")
    # Re-point project root to this repo so tool.commit runs git in the right place.
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()

    code, out, _ = _run([
        "tool", "commit",
        "-m", "first feature",
        "--task", "T_TEST",
        "--attempt", "1", "--max-attempts", "5",
        "--kind", "work",
        "a.txt",
    ])
    assert code == 0, out
    assert "[maf-task: T_TEST attempt 1/5]" in out


# --- run command (γ.6) ---


def test_run_with_empty_queue_dry_run_succeeds():
    """No queued features + --dry-run: loop returns 0 with empty summary."""
    # Need at least one prompt for build_domain_lead to succeed.
    prompts_dir = _paths.PROMPTS_DIR
    prompts_dir.mkdir(parents=True, exist_ok=True)
    (prompts_dir / "generic.md").write_text(
        "you are a generic specialist for tests",
        encoding="utf-8",
    )
    code, out, _ = _run(["run", "--dry-run"])
    assert code == 0
    assert "features=0" in out
    assert "DRY-RUN" in out


def test_run_dry_run_with_inline_feature_text_queues_and_runs():
    """`maf run "text" --dry-run` should queue the feature, then dry-run loop."""
    prompts_dir = _paths.PROMPTS_DIR
    prompts_dir.mkdir(parents=True, exist_ok=True)
    (prompts_dir / "generic.md").write_text(
        "you are a generic specialist", encoding="utf-8",
    )
    # FeatureSupervisor will fail (no LLM) → fallback to 1-task.
    # FakeApplyLayer + no verifiers → task fails at specialist (no LLM key) → escalates.
    # In --dry-run the specialist is also a real LLMSpecialist that needs a key.
    # We DON'T have one, so the specialist refuses. Controller records 5 refusals → escalation.
    code, _, _ = _run([
        "--mode", "json", "run", "smoke feature",
        "--dry-run",
        "--max-attempts", "2",
    ])
    payload = json.loads(_run([
        "--mode", "json", "status",
    ])[1])
    # The feature was queued (visible in status).
    assert payload["features"]["total"] >= 1


def test_run_empty_prompts_dir_returns_3(tmp_path: Path):
    """If prompts_dir has no .md files, run errors out (exit 3)."""
    empty_dir = tmp_path / "empty_prompts"
    empty_dir.mkdir()
    code, _, err = _run([
        "run", "--prompts-dir", str(empty_dir), "--dry-run",
    ])
    assert code == 3
    assert "prompt library is empty" in err


def test_run_empty_text_arg_rejected():
    code, _, err = _run(["run", "   "])
    assert code == 2
    assert "must not be empty" in err


def test_run_json_mode_emits_summary_payload():
    prompts_dir = _paths.PROMPTS_DIR
    prompts_dir.mkdir(parents=True, exist_ok=True)
    (prompts_dir / "generic.md").write_text("test persona", encoding="utf-8")
    code, out, _ = _run(["--mode", "json", "run", "--dry-run"])
    assert code == 0
    payload = json.loads(out)
    assert payload["dry_run"] is True
    assert "features_seen" in payload
    assert "tasks_executed" in payload
    assert "elapsed_sec" in payload


# --- V9.3 #6: clean stuck ---


def _seed_stuck_task(state_value, attempts: int = 0):
    """Add one feature + one task in the given state. Returns (feature, task)."""
    from xxproject_maf.memory import ProjectStateStore, TaskState
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("test feature")
    t = s.add_task(f.id, title="stuck task", specialist_role="level_designer")
    s.update_task_state(t.id, state_value)
    if attempts > 0:
        # Bump attempts via the public mutator.
        for _ in range(attempts):
            s.update_task_state(t.id, state_value, increment_attempts=True)
    return f.id, t.id


def _drop_result_file(task_id: str, attempt: int, ok: bool):
    """Write a fake result file at the queue path the cleaner scans."""
    qdir = _paths.MAF_ROOT / "mcp_queue"
    qdir.mkdir(parents=True, exist_ok=True)
    p = qdir / f"{task_id}.attempt{attempt}.result.json"
    p.write_text(json.dumps({
        "version": 1, "task_id": task_id, "attempt": attempt, "ok": ok,
    }), encoding="utf-8")


def test_clean_stuck_no_candidates_prints_friendly_msg():
    code, out, _ = _run(["clean", "stuck"])
    assert code == 0
    assert "no stuck tasks" in out


def test_clean_stuck_marks_task_verified_when_result_ok(monkeypatch):
    from xxproject_maf.memory import ProjectStateStore, TaskState, FeatureState
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result_file(tid, 1, ok=True)
    code, out, _ = _run(["clean", "stuck"])
    assert code == 0
    assert "VERIFIED" in out
    s = ProjectStateStore(_paths.MEMORY_FILE)
    state = s.load()
    task = next(t for t in state.tasks if t.id == tid)
    assert task.state is TaskState.VERIFIED
    # Single-task feature should also propagate.
    feat = next(f for f in state.features if f.id == fid)
    assert feat.state is FeatureState.VERIFIED


def test_clean_stuck_skips_when_result_says_ok_false():
    from xxproject_maf.memory import ProjectStateStore, TaskState
    fid, tid = _seed_stuck_task(TaskState.FAILING)
    _drop_result_file(tid, 1, ok=False)
    code, out, _ = _run(["clean", "stuck"])
    assert code == 0
    assert "skipped" in out
    assert "ok=false" in out
    s = ProjectStateStore(_paths.MEMORY_FILE)
    task = next(t for t in s.load().tasks if t.id == tid)
    assert task.state is TaskState.FAILING    # untouched


def test_clean_stuck_skips_when_no_result_file():
    from xxproject_maf.memory import ProjectStateStore, TaskState
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    code, out, _ = _run(["clean", "stuck"])
    assert code == 0
    assert "no result file" in out
    s = ProjectStateStore(_paths.MEMORY_FILE)
    task = next(t for t in s.load().tasks if t.id == tid)
    assert task.state is TaskState.IN_PROGRESS    # untouched


def test_clean_stuck_dry_run_does_not_mutate():
    from xxproject_maf.memory import ProjectStateStore, TaskState
    fid, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result_file(tid, 1, ok=True)
    code, out, _ = _run(["clean", "stuck", "--dry-run"])
    assert code == 0
    assert "WOULD-VERIFY" in out
    s = ProjectStateStore(_paths.MEMORY_FILE)
    task = next(t for t in s.load().tasks if t.id == tid)
    assert task.state is TaskState.IN_PROGRESS    # NOT mutated


def test_clean_stuck_targeted_to_one_task():
    """``--task <id>`` restricts cleanup to that one task."""
    from xxproject_maf.memory import ProjectStateStore, TaskState
    _, tid_a = _seed_stuck_task(TaskState.IN_PROGRESS)
    _, tid_b = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result_file(tid_a, 1, ok=True)
    _drop_result_file(tid_b, 1, ok=True)

    code, _, _ = _run(["clean", "stuck", "--task", tid_a])
    assert code == 0
    s = ProjectStateStore(_paths.MEMORY_FILE)
    state = s.load()
    a = next(t for t in state.tasks if t.id == tid_a)
    b = next(t for t in state.tasks if t.id == tid_b)
    assert a.state is TaskState.VERIFIED
    assert b.state is TaskState.IN_PROGRESS    # not touched


def test_clean_stuck_unknown_task_returns_1():
    code, _, err = _run(["clean", "stuck", "--task", "Tnope"])
    assert code == 1
    assert "Tnope" in err


def test_clean_stuck_uses_latest_attempt_result_file():
    """If multiple attempt files exist, the cleaner uses the highest N."""
    from xxproject_maf.memory import ProjectStateStore, TaskState
    fid, tid = _seed_stuck_task(TaskState.FAILING)
    # Attempt 1 says fail, attempt 2 says ok → cleaner should look at attempt 2.
    _drop_result_file(tid, 1, ok=False)
    _drop_result_file(tid, 2, ok=True)
    code, out, _ = _run(["clean", "stuck"])
    assert code == 0
    assert "VERIFIED" in out
    s = ProjectStateStore(_paths.MEMORY_FILE)
    task = next(t for t in s.load().tasks if t.id == tid)
    assert task.state is TaskState.VERIFIED


def test_clean_stuck_json_mode_payload():
    from xxproject_maf.memory import TaskState
    _, tid = _seed_stuck_task(TaskState.IN_PROGRESS)
    _drop_result_file(tid, 1, ok=True)
    code, out, _ = _run(["--mode", "json", "clean", "stuck"])
    assert code == 0
    payload = json.loads(out)
    assert payload["dry_run"] is False
    assert tid in payload["cleaned"]
    assert payload["skipped"] == []
