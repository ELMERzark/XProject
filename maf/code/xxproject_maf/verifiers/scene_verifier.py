"""Verifier for scene-construction (level_designer) tasks.

After ``GitApplyLayer._apply_mcp_batch`` ships an LLM's mcp_batch through
the live Editor + saves the level, this verifier double-checks that the
entities the spec claimed to create actually exist in the scene.

Strategy:
  - Parse the spec's mcp_batch for each ``entity_create`` op
  - Collect their ``name`` arguments (the user-visible names)
  - Query live Editor via ``mcp_entity_list`` for the current scene tree
  - Cross-check: every claimed name must appear in the scene

If MCP server isn't reachable (Editor closed) OR no level loaded, the
verifier returns ok=False with an actionable message — same vocabulary
as the apply layer's preflight, so the user sees one consistent
"start the Editor" / "open a level" hint regardless of where they hit it.

Limitations (intentional, V8 scope):
  - Only validates ``entity_create`` op presence by name. Doesn't check
    that components were attached, transforms set, or hierarchy parented
    correctly. v9 can extend this with per-op result validation.
  - Doesn't fail when extra entities exist (the scene legitimately
    has unrelated entities); only fails on MISSING claimed entities.
  - If the LLM submitted a duplicate name across multiple ops, we just
    require the count to match (n claimed → at least n in scene).
"""
from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from ..memory import VerifyKind
from ..tools.scene import McpAvailability, mcp_entity_list, require_mcp_alive
from .base import VerifyContext, VerifyOutcome, Verifier, trim_errors


def _expected_entity_names(mcp_batch: Iterable[dict]) -> Counter[str]:
    """Count ``entity_create`` ops by their requested ``name``.

    Used by both the verifier and tests. Anything other than entity_create
    is ignored — extra ops (component_add, level_save, batch_run nesting,
    etc.) aren't part of the entity-presence check.
    """
    counts: Counter[str] = Counter()
    for op in mcp_batch:
        if not isinstance(op, dict):
            continue
        if op.get("tool") != "entity_create":
            continue
        args = op.get("args") or {}
        if not isinstance(args, dict):
            continue
        name = args.get("name")
        if isinstance(name, str) and name:
            counts[name] += 1
    return counts


@dataclass
class SceneVerifier(Verifier):
    """Asserts every entity_create in a spec actually landed in the live scene."""

    KIND = VerifyKind.MCP

    def __post_init__(self) -> None:
        super().__init__(store=None)

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        """Reads ``ctx.mcp_batch`` (populated by TaskController from the
        just-applied SpecialistResult). Empty batch → trivial pass (nothing
        to verify; this verifier in the deterministic loop is a no-op for
        non-level tasks)."""
        started = time.monotonic()
        mcp_batch = ctx.mcp_batch

        if not mcp_batch:
            verify_run = self.store.record_verify_run(
                task_id=ctx.task_id, kind=self.KIND, ok=True,
                errors=[], artifacts_dir=None,
            )
            return VerifyOutcome(
                ok=True, kind=self.KIND, verify_run_id=verify_run.id,
                errors=(), artifacts_dir=None,
                summary="[scene] no mcp_batch in spec — nothing to verify",
                elapsed_sec=time.monotonic() - started,
            )

        avail: McpAvailability = require_mcp_alive()
        if not avail.alive or avail.refusal_reason is not None:
            errs = (avail.refusal_reason or "MCP unavailable",)
            verify_run = self.store.record_verify_run(
                task_id=ctx.task_id, kind=self.KIND, ok=False,
                errors=list(errs), artifacts_dir=None,
            )
            return VerifyOutcome(
                ok=False, kind=self.KIND, verify_run_id=verify_run.id,
                errors=errs, artifacts_dir=None,
                summary=f"[scene] FAIL: {errs[0]}",
                elapsed_sec=time.monotonic() - started,
            )

        expected = _expected_entity_names(mcp_batch)
        if not expected:
            verify_run = self.store.record_verify_run(
                task_id=ctx.task_id, kind=self.KIND, ok=True,
                errors=[], artifacts_dir=None,
            )
            return VerifyOutcome(
                ok=True, kind=self.KIND, verify_run_id=verify_run.id,
                errors=(), artifacts_dir=None,
                summary="[scene] no entity_create ops in batch — pass by default",
                elapsed_sec=time.monotonic() - started,
            )

        scene = mcp_entity_list()
        scene_counts: Counter[str] = Counter(
            e.get("name", "") for e in scene if isinstance(e, dict)
        )

        missing: list[str] = []
        for name, want in expected.items():
            have = scene_counts.get(name, 0)
            if have < want:
                missing.append(f"{name}: spec wants {want}, scene has {have}")

        if missing:
            errs = trim_errors(missing, limit=10)
            verify_run = self.store.record_verify_run(
                task_id=ctx.task_id, kind=self.KIND, ok=False,
                errors=list(errs), artifacts_dir=None,
            )
            return VerifyOutcome(
                ok=False, kind=self.KIND, verify_run_id=verify_run.id,
                errors=errs, artifacts_dir=None,
                summary=f"[scene] FAIL: {len(missing)} entity name(s) missing in level {avail.level_name!r}",
                elapsed_sec=time.monotonic() - started,
            )

        verify_run = self.store.record_verify_run(
            task_id=ctx.task_id, kind=self.KIND, ok=True,
            errors=[], artifacts_dir=None,
        )
        return VerifyOutcome(
            ok=True, kind=self.KIND, verify_run_id=verify_run.id,
            errors=(), artifacts_dir=None,
            summary=f"[scene] PASS: all {sum(expected.values())} expected entities present in level {avail.level_name!r}",
            elapsed_sec=time.monotonic() - started,
        )
