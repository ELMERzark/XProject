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
