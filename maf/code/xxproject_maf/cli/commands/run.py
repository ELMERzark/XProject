"""``maf run`` — outer autonomous loop entry point (Phase γ.6).

Wires every Phase α/β/γ component together:

    feature queue            (memory store / `maf add` cli)
    │
    └─ FeatureSupervisor     (γ.3, LLM, decompose feature → task tree)
       │
       └─ MainLoop
          ├─ per task: TaskController (γ.1, 5-attempt loop)
          │   ├─ DomainLead (γ.4, route by specialist_role)
          │   │   └─ LLMSpecialist per role  (γ.2 + γ.5 prompt library)
          │   ├─ ApplyLayer (GitApplyLayer real git, FakeApplyLayer for --dry-run)
          │   ├─ BuildVerifier   (β.1, deterministic cmake)
          │   └─ TestVerifier    (β.1, optional via --with-test)
          └─ per feature-end: feature_end_verifiers
              └─ EditorBootVerifier (β.2, smoke, cpp-gated)

Design notes:
  - DesignConsistencyVerifier is NOT auto-attached in γ.6 because it needs
    per-task design_doc_paths + code_paths the supervisor doesn't yet
    surface. Phase γ.7+ adds the wiring.
  - HumanGateVerifier is NOT auto-attached either; humans answer queued
    gates via ``maf gate ...``. Escalation (5 attempts exhausted) still
    queues a gate via TaskController._escalate.
  - --dry-run uses FakeApplyLayer + skips all verifiers so the operator can
    eyeball what tasks WOULD have been produced before paying for build/LLM
    cycles.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Optional

from ... import paths as _paths
from ...memory import ProjectStateStore
from ...supervisors import (
    ApplyLayer,
    FakeApplyLayer,
    FeatureSupervisor,
    GitApplyLayer,
    MainLoop,
    MainLoopSummary,
    TaskController,
    build_domain_lead,
)
from ...tools.llm import DEFAULT_MAX_TOKENS, DEFAULT_MODEL, DEFAULT_TEMPERATURE
from ...verifiers import (
    BuildVerifier,
    EditorBootVerifier,
    TestVerifier,
    Verifier,
)
from ..output import OutputMode, format_table, to_json


def register(subparsers: argparse._SubParsersAction) -> None:
    p_run = subparsers.add_parser(
        "run",
        help="Drive the autonomous loop on the feature queue (γ.6).",
    )
    p_run.add_argument(
        "text",
        nargs="?",
        default=None,
        help="Optional feature text. If given, equivalent to `maf add <text>` then `maf run`.",
    )
    p_run.add_argument("--max-attempts", type=int, default=5,
                       help="Max attempts per task before escalation (ADR-005). Default: 5.")
    p_run.add_argument("--max-features-per-run", type=int, default=None,
                       help="Cap on features processed per invocation. Default: process all open.")
    p_run.add_argument("--dry-run", action="store_true",
                       help="Use FakeApplyLayer + skip verifiers. No git, no build, no Editor.")
    p_run.add_argument("--no-build", action="store_true",
                       help="Skip BuildVerifier even outside --dry-run.")
    p_run.add_argument("--no-editor-boot", action="store_true",
                       help="Skip EditorBootVerifier even outside --dry-run.")
    p_run.add_argument("--with-test", action="store_true",
                       help="Enable TestVerifier (default: off; only useful when project has pytest tests).")
    p_run.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS,
                       help=f"LLM max_tokens per call. Default: {DEFAULT_MAX_TOKENS}.")
    p_run.add_argument("--model", default=DEFAULT_MODEL,
                       help=f"LLM model. Default: {DEFAULT_MODEL}.")
    p_run.add_argument("--prompts-dir", default=None,
                       help="Override path to prompts library. Default: maf/code/prompts/.")
    p_run.set_defaults(handler=_cmd_run)


def _cmd_run(args: argparse.Namespace) -> int:
    store = ProjectStateStore(_paths.MEMORY_FILE)

    # 0. If a positional `text` was given, queue it first.
    if args.text:
        text = args.text.strip()
        if not text:
            print("error: feature text must not be empty", file=sys.stderr)
            return 2
        feature = store.append_feature(text)
        if args.mode != OutputMode.JSON.value:
            print(f"Queued feature {feature.id}: {feature.text}")

    # 1. Build the dispatcher (γ.4 + γ.5 prompt library).
    prompts_dir = Path(args.prompts_dir) if args.prompts_dir else None
    domain_lead = build_domain_lead(
        prompts_dir=prompts_dir,
        default_role="generic",
        model=args.model,
        max_tokens=args.max_tokens,
        temperature=DEFAULT_TEMPERATURE,
    )
    if not domain_lead.known_roles():
        print(
            f"error: prompt library is empty (looked in "
            f"{prompts_dir or _paths.PROMPTS_DIR}). Add at least a generic.md.",
            file=sys.stderr,
        )
        return 3

    # 2. ApplyLayer: real git or fake.
    apply_layer: ApplyLayer
    if args.dry_run:
        apply_layer = FakeApplyLayer(track_disk_writes=False)
    else:
        apply_layer = GitApplyLayer()

    # 3. Verifier lists. Per-task (Build / Test) run inside TaskController;
    # feature-end (EditorBoot) runs once after all tasks of a feature
    # complete, so a 9-task feature with cpp changes only burns one ~30s
    # Editor boot instead of nine.
    per_task_verifiers: list[Verifier] = _build_per_task_verifiers(args)
    feature_end_verifiers: list[Verifier] = _build_feature_end_verifiers(args)

    # 4. TaskController (5-attempt loop).
    controller = TaskController(
        specialist=domain_lead,
        apply=apply_layer,
        deterministic_verifiers=per_task_verifiers,
        design_verifier=None,        # γ.7 will wire this
        human_gate_verifier=None,    # answered via `maf gate` CLI
        max_attempts=args.max_attempts,
        store=store,
    )

    # 5. FeatureSupervisor (γ.3, LLM-driven feature decomposition).
    feature_supervisor = FeatureSupervisor(
        model=args.model,
        max_tokens=args.max_tokens,
        temperature=DEFAULT_TEMPERATURE,
    )

    # 6. MainLoop.
    loop = MainLoop(
        task_controller=controller,
        store=store,
        feature_supervisor=feature_supervisor,
        max_features_per_run=args.max_features_per_run,
        feature_end_verifiers=feature_end_verifiers,
    )

    summary = loop.run_until_idle()
    return _emit_summary(summary, args, dry_run=args.dry_run)


# --- helpers ---


def _build_per_task_verifiers(args: argparse.Namespace) -> list[Verifier]:
    """Per-task verifiers run inside TaskController on every task attempt.
    Build + Test belong here because they're cheap relative to Editor boot
    and per-task feedback helps the 5-attempt retry loop."""
    if args.dry_run:
        return []
    out: list[Verifier] = []
    if not args.no_build:
        out.append(BuildVerifier())
    if args.with_test:
        out.append(TestVerifier())
    return out


def _build_feature_end_verifiers(args: argparse.Namespace) -> list[Verifier]:
    """Feature-end verifiers run once after every task of a feature
    completes successfully. EditorBootVerifier lives here so a 9-task
    feature only pays for one ~30s smoke (and skips it entirely when no
    boot-affecting file changed across the feature, via cpp-gate)."""
    if args.dry_run:
        return []
    out: list[Verifier] = []
    if not args.no_editor_boot:
        out.append(EditorBootVerifier())
    return out


def _emit_summary(summary: MainLoopSummary, args: argparse.Namespace, *, dry_run: bool) -> int:
    """Print the loop summary and choose an exit code.

    Exit codes:
      0  all features verified
      1  some tasks blocked / escalated (expected when human review needed)
    """
    if args.mode == OutputMode.JSON.value:
        payload = {
            "dry_run": dry_run,
            "features_seen": summary.features_seen,
            "tasks_executed": summary.tasks_executed,
            "tasks_verified": summary.tasks_verified,
            "tasks_blocked": summary.tasks_blocked,
            "elapsed_sec": round(summary.elapsed_sec, 2),
            "task_results": [
                {
                    "task_id": r.task_id,
                    "verified": r.verified,
                    "attempts": len(r.attempts),
                    "blocked_by": r.blocked_by,
                    "final_state": r.final_state.value if r.final_state else None,
                }
                for r in summary.task_results
            ],
        }
        print(to_json(payload))
        return 0 if summary.tasks_blocked == 0 else 1

    mode_tag = "DRY-RUN " if dry_run else ""
    print(
        f"\n{mode_tag}MainLoop done. features={summary.features_seen} "
        f"tasks={summary.tasks_executed} "
        f"verified={summary.tasks_verified} "
        f"blocked={summary.tasks_blocked} "
        f"elapsed={summary.elapsed_sec:.1f}s"
    )
    if summary.task_results:
        rows = [
            [
                r.task_id,
                "verified" if r.verified else (r.final_state.value if r.final_state else r.blocked_by),
                str(len(r.attempts)),
                r.blocked_by or "-",
            ]
            for r in summary.task_results
        ]
        print(format_table(["task_id", "state", "attempts", "blocked_by"], rows))

    if summary.tasks_blocked:
        print(
            f"\n{summary.tasks_blocked} task(s) blocked. Run `maf gate list` "
            f"to see queued reviews; `maf status` for full state.",
            file=sys.stderr,
        )
        return 1
    return 0
