"""Subcommands that read or mutate the project state machine.

Subcommands:
  - status             one-shot dump of features / tasks / issues / gates
  - add "<text>"       enqueue a new feature
  - feature list       list all features (any state)
  - task list          list tasks, optional --feature / --state filters
"""
from __future__ import annotations

import argparse
import sys

from ... import paths as _paths
from ...memory import (
    FeatureState,
    HumanGateState,
    IssueSeverity,
    ProjectStateStore,
    TaskState,
)
from ..output import OutputMode, format_table, section, to_json


def register(subparsers: argparse._SubParsersAction) -> None:
    # status
    p_status = subparsers.add_parser("status", help="Show current project state summary.")
    p_status.set_defaults(handler=_cmd_status)

    # add
    p_add = subparsers.add_parser("add", help="Queue a new feature into the project.")
    p_add.add_argument("text", help="Feature description (free-form).")
    p_add.set_defaults(handler=_cmd_add)

    # feature
    p_feature = subparsers.add_parser("feature", help="Feature operations.")
    feature_sub = p_feature.add_subparsers(dest="noun", required=True, metavar="<noun>")
    p_feature_list = feature_sub.add_parser("list", help="List all features.")
    p_feature_list.set_defaults(handler=_cmd_feature_list)

    # task
    p_task = subparsers.add_parser("task", help="Task operations.")
    task_sub = p_task.add_subparsers(dest="noun", required=True, metavar="<noun>")
    p_task_list = task_sub.add_parser("list", help="List tasks.")
    p_task_list.add_argument("--feature", help="Filter to one feature id.")
    p_task_list.add_argument(
        "--state",
        choices=[s.value for s in TaskState],
        help="Filter to tasks in one state.",
    )
    p_task_list.set_defaults(handler=_cmd_task_list)

    # clean (V9.3 #6 — stuck-task recovery)
    p_clean = subparsers.add_parser("clean", help="State cleanup helpers.")
    clean_sub = p_clean.add_subparsers(dest="noun", required=True, metavar="<noun>")
    p_clean_stuck = clean_sub.add_parser(
        "stuck",
        help="Mark IN_PROGRESS / FAILING tasks as VERIFIED when a successful "
             "result.json exists in the mcp_queue (recovery for tasks where "
             "MAF was killed between auto-commit and state save).",
    )
    p_clean_stuck.add_argument(
        "--task", default=None,
        help="Restrict cleanup to one task_id (default: all stuck tasks).",
    )
    p_clean_stuck.add_argument(
        "--dry-run", action="store_true",
        help="List what would be cleaned without mutating state.",
    )
    p_clean_stuck.set_defaults(handler=_cmd_clean_stuck)


# --- handlers ---


def _store() -> ProjectStateStore:
    return ProjectStateStore(_paths.MEMORY_FILE)


def _cmd_status(args: argparse.Namespace) -> int:
    state = _store().load()

    if args.mode == OutputMode.JSON.value:
        # JSON dump: counts only — full payloads available via dedicated commands.
        payload = {
            "memory_file": str(_paths.MEMORY_FILE),
            "version": state.version,
            "features": {
                "total": len(state.features),
                "by_state": _counts_by(state.features, "state"),
            },
            "tasks": {
                "total": len(state.tasks),
                "by_state": _counts_by(state.tasks, "state"),
            },
            "open_issues": sum(1 for i in state.issues if i.open),
            "pending_gates": sum(
                1 for g in state.human_gate_pending if g.state is HumanGateState.PENDING
            ),
            "covered_modules": list(state.covered_modules),
            "applied_components": sorted(state.component_state.keys()),
        }
        print(to_json(payload))
        return 0

    # Human-readable mode.
    parts: list[str] = []
    parts.append(section("Memory", f"{_paths.MEMORY_FILE}\nschema version: {state.version}"))

    feat_rows = [
        [f.id, f.state.value, _truncate(f.text, 70)]
        for f in state.features
    ]
    parts.append(section(
        "Features",
        format_table(["id", "state", "text"], feat_rows, empty_text="(no features yet — try `maf add \"...\"`)"),
    ))

    task_rows = [
        [t.id, t.feature_id, t.state.value, str(t.attempts), _truncate(t.title, 60)]
        for t in state.tasks
    ]
    parts.append(section(
        "Tasks",
        format_table(["id", "feature", "state", "attempts", "title"], task_rows),
    ))

    issue_rows = [
        [i.id, i.severity.value, i.source, _truncate(i.summary, 60)]
        for i in state.issues if i.open
    ]
    parts.append(section(
        "Open Issues",
        format_table(["id", "severity", "source", "summary"], issue_rows),
    ))

    gate_rows = [
        [g.id, g.task_id, _truncate(g.question, 60)]
        for g in state.human_gate_pending if g.state is HumanGateState.PENDING
    ]
    parts.append(section(
        "Pending Human Gates",
        format_table(["id", "task", "question"], gate_rows),
    ))

    print("\n\n".join(parts))
    return 0


def _cmd_add(args: argparse.Namespace) -> int:
    text = args.text.strip()
    if not text:
        print("error: feature text must not be empty", file=sys.stderr)
        return 2
    feature = _store().append_feature(text)

    if args.mode == OutputMode.JSON.value:
        print(to_json(feature))
    else:
        print(f"Queued feature {feature.id}: {feature.text}")
        print(f"State: {feature.state.value}")
        print(f"Memory: {_paths.MEMORY_FILE}")
    return 0


def _cmd_feature_list(args: argparse.Namespace) -> int:
    state = _store().load()
    if args.mode == OutputMode.JSON.value:
        print(to_json(state.features))
        return 0
    rows = [
        [f.id, f.state.value, str(len(f.task_ids)), _truncate(f.text, 80)]
        for f in state.features
    ]
    print(format_table(["id", "state", "tasks", "text"], rows, empty_text="(no features)"))
    return 0


def _cmd_task_list(args: argparse.Namespace) -> int:
    state = _store().load()
    tasks = list(state.tasks)
    if args.feature:
        tasks = [t for t in tasks if t.feature_id == args.feature]
    if args.state:
        tasks = [t for t in tasks if t.state.value == args.state]

    if args.mode == OutputMode.JSON.value:
        print(to_json(tasks))
        return 0
    rows = [
        [t.id, t.feature_id, t.state.value, str(t.attempts), _truncate(t.title, 60)]
        for t in tasks
    ]
    print(format_table(["id", "feature", "state", "attempts", "title"], rows))
    return 0


def _counts_by(items, attr: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for it in items:
        v = getattr(it, attr)
        key = v.value if hasattr(v, "value") else str(v)
        out[key] = out.get(key, 0) + 1
    return out


def _truncate(s: str, max_chars: int) -> str:
    if len(s) <= max_chars:
        return s
    return s[: max_chars - 3] + "..."


# --- V9.3 #6: clean stuck ---


_STUCK_STATES = (TaskState.IN_PROGRESS, TaskState.FAILING)


def _find_latest_result_for_task(task_id: str, queue_dir):
    """Return the latest ``{task_id}.attempt{N}.result.json`` in
    ``queue_dir`` (highest N), or None if none exists."""
    import re as _re
    pattern = _re.compile(rf"^{_re.escape(task_id)}\.attempt(\d+)\.result\.json$")
    best_n = -1
    best_path = None
    if not queue_dir.exists():
        return None
    for p in queue_dir.iterdir():
        m = pattern.match(p.name)
        if m:
            n = int(m.group(1))
            if n > best_n:
                best_n = n
                best_path = p
    return best_path


def _result_says_ok(result_path) -> bool:
    """``True`` iff the file parses as JSON dict with ``ok: true``."""
    import json as _json
    try:
        data = _json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    return bool(data.get("ok"))


def _cmd_clean_stuck(args: argparse.Namespace) -> int:
    """Find tasks in IN_PROGRESS / FAILING state whose mcp_queue result
    file says ok=true, mark them VERIFIED. Propagate feature state if
    all sibling tasks are now verified.

    The pain this solves: TaskStop kills MAF between "git auto-commit
    of pump result" and "TaskController marks task verified". Disk
    state is correct (entity created), but project_state.json shows
    task IN_PROGRESS forever, so the next ``maf run`` re-runs the
    same task → duplicate entities, attempt counter wedge.
    """
    import json as _json
    queue_dir = _paths.MAF_ROOT / "mcp_queue"
    store = _store()
    state = store.load()

    candidates = [t for t in state.tasks if t.state in _STUCK_STATES]
    if args.task is not None:
        candidates = [t for t in candidates if t.id == args.task]
        if not candidates:
            print(f"task {args.task!r} is not in a stuck state (or doesn't exist).",
                  file=sys.stderr)
            return 1

    if not candidates:
        if args.mode == OutputMode.JSON.value:
            print(to_json({"would_clean": [], "cleaned": []}))
        else:
            print("no stuck tasks (none in IN_PROGRESS / FAILING).")
        return 0

    # Inspect each candidate.
    plan: list[tuple] = []   # (task, action, reason)
    for t in candidates:
        result_path = _find_latest_result_for_task(t.id, queue_dir)
        if result_path is None:
            plan.append((t, "skip", "no result file in mcp_queue"))
            continue
        if not _result_says_ok(result_path):
            plan.append((t, "skip", f"result {result_path.name} says ok=false"))
            continue
        plan.append((t, "verify", f"result {result_path.name} ok=true"))

    cleaned_ids: list[str] = []
    if not args.dry_run:
        # Mutate inside one transaction so partial failures don't leave
        # state half-updated.
        with store.transaction() as st:
            for task, action, _reason in plan:
                if action != "verify":
                    continue
                live_t = next((x for x in st.tasks if x.id == task.id), None)
                if live_t is None:
                    continue
                live_t.state = TaskState.VERIFIED
                cleaned_ids.append(live_t.id)
            # Cascade: any feature whose tasks are ALL verified → feature VERIFIED
            for feat in st.features:
                if feat.state is FeatureState.VERIFIED:
                    continue
                feat_task_ids = set(feat.task_ids)
                feat_tasks = [t for t in st.tasks if t.id in feat_task_ids]
                if feat_tasks and all(t.state is TaskState.VERIFIED for t in feat_tasks):
                    feat.state = FeatureState.VERIFIED

    if args.mode == OutputMode.JSON.value:
        print(to_json({
            "dry_run": args.dry_run,
            "would_clean": [t.id for t, a, _ in plan if a == "verify"],
            "cleaned": cleaned_ids,
            "skipped": [
                {"task_id": t.id, "reason": r}
                for t, a, r in plan if a == "skip"
            ],
        }))
    else:
        for t, action, reason in plan:
            tag = "WOULD-VERIFY" if (args.dry_run and action == "verify") else (
                "VERIFIED" if action == "verify" else "skipped"
            )
            print(f"  [{t.id}] {tag}: {reason}")
        if args.dry_run:
            verify_count = sum(1 for _, a, _ in plan if a == "verify")
            print(f"\ndry-run: would verify {verify_count} task(s). Re-run without --dry-run.")
        else:
            print(f"\ncleaned {len(cleaned_ids)} task(s).")
    return 0
