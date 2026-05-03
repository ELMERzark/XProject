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

    # V9.10 C: queue file cleanup (separate from stuck-task recovery).
    p_clean_queue = clean_sub.add_parser(
        "queue",
        help="Delete old mcp_queue/*.spec.json + *.result.json files "
             "from disk (the .gitignore hides them but they accumulate).",
    )
    p_clean_queue.add_argument(
        "--older-than-days", type=int, default=7,
        help="Files modified more than N days ago are deleted (default: 7). "
             "Pass 0 to delete everything.",
    )
    p_clean_queue.add_argument(
        "--dry-run", action="store_true",
        help="List what would be deleted without removing files.",
    )
    p_clean_queue.set_defaults(handler=_cmd_clean_queue)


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
# V9.6: core logic moved to xxproject_maf.tools.recovery so MainLoop can
# also call it on entry. This module is the CLI shim.


_STUCK_STATES = (TaskState.IN_PROGRESS, TaskState.FAILING)


def _cmd_clean_stuck(args: argparse.Namespace) -> int:
    """CLI wrapper around :func:`xxproject_maf.tools.recovery.clean_stuck`.

    The pain it solves: TaskStop kills MAF between "git auto-commit
    of pump result" and "TaskController marks task verified". Disk
    state is correct (entity created), but project_state.json shows
    task IN_PROGRESS forever, so the next ``maf run`` re-runs the
    same task → duplicate entities, attempt counter wedge.

    V9.6 also calls this from MainLoop.run_until_idle's entry, so
    auto-recovery happens on the next maf run without needing the
    CLI explicitly.
    """
    from ...tools.recovery import clean_stuck as _clean_stuck

    store = _store()

    # When the user gave --task, we want exit 1 if the id isn't actually
    # in a stuck state — preserved from the V9.3 CLI behavior. recovery's
    # ``clean_stuck(target_task_id=X)`` returns {candidates_seen=0} when X
    # isn't stuck, which we map here.
    if args.task is not None:
        state = store.load()
        in_stuck = any(
            t.state in _STUCK_STATES and t.id == args.task for t in state.tasks
        )
        if not in_stuck:
            print(f"task {args.task!r} is not in a stuck state (or doesn't exist).",
                  file=sys.stderr)
            return 1

    report = _clean_stuck(
        store=store,
        target_task_id=args.task,
        dry_run=args.dry_run,
    )

    if report["candidates_seen"] == 0 and not report["would_clean"]:
        if args.mode == OutputMode.JSON.value:
            print(to_json({"dry_run": args.dry_run, "would_clean": [], "cleaned": [], "skipped": []}))
        else:
            print("no stuck tasks (none in IN_PROGRESS / FAILING).")
        return 0

    if args.mode == OutputMode.JSON.value:
        print(to_json({
            "dry_run": args.dry_run,
            "would_clean": report["would_clean"],
            "cleaned": report["cleaned"],
            "skipped": report["skipped"],
        }))
        return 0

    # Human mode: show per-task action.
    for tid in report["would_clean"]:
        tag = "WOULD-VERIFY" if args.dry_run else "VERIFIED"
        print(f"  [{tid}] {tag}: matched ok=true result file")
    for skip_entry in report["skipped"]:
        print(f"  [{skip_entry['task_id']}] skipped: {skip_entry['reason']}")
    if args.dry_run:
        print(f"\ndry-run: would verify {len(report['would_clean'])} task(s). Re-run without --dry-run.")
    else:
        print(f"\ncleaned {len(report['cleaned'])} task(s).")
    return 0


# --- V9.10 C: clean queue ---


def _cmd_clean_queue(args: argparse.Namespace) -> int:
    """CLI wrapper around :func:`xxproject_maf.tools.recovery.clean_queue`."""
    from ...tools.recovery import clean_queue as _clean_queue

    report = _clean_queue(
        older_than_days=args.older_than_days,
        dry_run=args.dry_run,
    )

    if args.mode == OutputMode.JSON.value:
        print(to_json(report))
        return 0

    print(f"queue dir: {report['queue_dir']}")
    print(f"scanned: {report['scanned']} queue file(s); "
          f"cutoff: older than {report['older_than_days']} day(s)")
    if args.dry_run:
        print(f"would delete: {len(report['would_delete'])}; "
              f"would keep: {len(report['kept'])}")
        for name in report["would_delete"]:
            print(f"  WOULD-DELETE  {name}")
    else:
        print(f"deleted: {len(report['deleted'])}; kept: {len(report['kept'])}")
        for name in report["deleted"]:
            print(f"  DELETED  {name}")
    if report["skipped"]:
        for entry in report["skipped"]:
            print(f"  skipped {entry['name']}: {entry['reason']}")
    return 0
