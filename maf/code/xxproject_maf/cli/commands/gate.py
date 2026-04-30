"""HumanGate subcommands: list / show / answer / sync.

Per ADR-004, the user can answer a gate by either:
  - ``maf gate answer <id> "<text>"``  (CLI)
  - editing ``maf/reports/human_gate/<id>.md`` then ``maf gate sync <id>`` (file)
"""
from __future__ import annotations

import argparse
import sys

from ... import paths as _paths
from ...memory import HumanGateState, ProjectStateStore
from ...memory.store import StateConflictError
from ...tools import state as state_tool
from ..output import OutputMode, format_table, to_json


def register(subparsers: argparse._SubParsersAction) -> None:
    p_gate = subparsers.add_parser("gate", help="Human gate operations.")
    gate_sub = p_gate.add_subparsers(dest="noun", required=True, metavar="<noun>")

    p_list = gate_sub.add_parser("list", help="List pending human gates.")
    p_list.add_argument("--all", action="store_true", help="Include answered / timeout gates.")
    p_list.set_defaults(handler=_cmd_list)

    p_show = gate_sub.add_parser("show", help="Show a single gate (question + evidence).")
    p_show.add_argument("gate_id")
    p_show.set_defaults(handler=_cmd_show)

    p_answer = gate_sub.add_parser("answer", help="Answer a pending gate via CLI.")
    p_answer.add_argument("gate_id")
    p_answer.add_argument("answer", help="Free-form answer text.")
    p_answer.set_defaults(handler=_cmd_answer)

    p_sync = gate_sub.add_parser(
        "sync",
        help="Read the user's edit to maf/reports/human_gate/<id>.md and write the answer to memory.",
    )
    p_sync.add_argument("gate_id")
    p_sync.set_defaults(handler=_cmd_sync)


def _store() -> ProjectStateStore:
    return ProjectStateStore(_paths.MEMORY_FILE)


def _cmd_list(args: argparse.Namespace) -> int:
    gates = _store().load().human_gate_pending
    if not args.all:
        gates = [g for g in gates if g.state is HumanGateState.PENDING]

    if args.mode == OutputMode.JSON.value:
        print(to_json(gates))
        return 0
    rows = [
        [g.id, g.task_id, g.state.value, _truncate(g.question, 60)]
        for g in gates
    ]
    print(format_table(["id", "task", "state", "question"], rows, empty_text="(no gates)"))
    return 0


def _cmd_show(args: argparse.Namespace) -> int:
    gates = _store().load().human_gate_pending
    gate = next((g for g in gates if g.id == args.gate_id), None)
    if gate is None:
        print(f"error: gate not found: {args.gate_id}", file=sys.stderr)
        return 1

    if args.mode == OutputMode.JSON.value:
        print(to_json(gate))
        return 0

    print(f"Gate {gate.id}")
    print(f"  task     : {gate.task_id}")
    print(f"  state    : {gate.state.value}")
    print(f"  created  : {gate.created_at}")
    print(f"  question : {gate.question}")
    if gate.options:
        print("  options  :")
        for o in gate.options:
            print(f"    - {o}")
    if gate.evidence_paths:
        print("  evidence :")
        for ep in gate.evidence_paths:
            print(f"    - {ep}")
    if gate.answer:
        print(f"  answer   : {gate.answer}")
    doc = state_tool._human_gate_doc_path(gate.id)
    if doc.exists():
        print(f"  doc      : {doc}")
    return 0


def _cmd_answer(args: argparse.Namespace) -> int:
    if not args.answer.strip():
        print("error: answer must not be empty", file=sys.stderr)
        return 2
    try:
        gate = state_tool.answer_human_gate(args.gate_id, args.answer)
    except StateConflictError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.mode == OutputMode.JSON.value:
        print(to_json(gate))
    else:
        print(f"Gate {gate.id} answered: {gate.answer}")
    return 0


def _cmd_sync(args: argparse.Namespace) -> int:
    try:
        gate = state_tool.sync_human_gate_from_doc(args.gate_id)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except StateConflictError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.mode == OutputMode.JSON.value:
        print(to_json(gate))
        return 0
    if gate.state is HumanGateState.PENDING:
        print(
            f"Gate {gate.id} still pending — no answer found in the doc. "
            f"Edit the '## 用户答复' section, replace '(empty)' with your answer, then re-run.",
            file=sys.stderr,
        )
        return 1
    print(f"Gate {gate.id} answered (synced from doc): {gate.answer}")
    return 0


def _truncate(s: str, max_chars: int) -> str:
    if len(s) <= max_chars:
        return s
    return s[: max_chars - 3] + "..."
