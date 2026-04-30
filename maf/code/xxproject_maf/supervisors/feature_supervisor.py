"""L1 FeatureSupervisor: decompose a user feature into atomic tasks.

A "feature" is a single user requirement ("做一个 cube 主角"). A "task" is
the smallest unit the TaskController can verify in one 5-attempt loop
("implement PlayerControllerComponent.h/.cpp"). The supervisor's job is
the translation between the two.

γ.3 ships:
  - LLM-driven decomposition (uses :mod:`tools.llm`)
  - Idempotent ``decompose_into_store`` — re-running on a feature that
    already has tasks reuses them, no double-add
  - Safe fallback: if LLM is unavailable / fails / produces unparseable
    output, fall back to the γ.1 1-feature-1-task path so MainLoop never
    deadlocks waiting on a network call

Each task carries ``specialist_role`` as a free-form hint; γ.4 DomainLead
will consume it to pick a prompt persona, and γ.5 will validate against
the prompt library. Phase γ.3 lets the LLM emit any string.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from .. import paths as _paths
from ..memory import (
    Feature,
    FeatureState,
    ProjectStateStore,
    Task,
)
from ..tools.files import write_file
from ..tools.llm import (
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_TEMPERATURE,
    ChatMessage,
    LLMCallResult,
    call_llm,
    extract_json_block,
    parse_json_lenient,
)


_DEFAULT_ROLE = """\
You are a senior product / engineering lead breaking a single user feature
into a SHORT ordered list of independently verifiable tasks. Match
decomposition to the feature's actual complexity — DO NOT over-decompose.

Sizing rule (this is the most important constraint):
- **Simple feature** (one component, one doc, one fix): aim for **1-3 tasks**.
  Default to 1 task unless splitting genuinely improves verification.
- **Medium feature** (small subsystem touching 2-4 files): 2-5 tasks.
- **Complex feature** (full subsystem with N components): up to 10 tasks max.
  If you feel the urge to emit more than 10 tasks, the USER should split
  the feature into multiple ``maf add`` calls — you should not over-decompose
  on their behalf.

Each task must:
- Produce ≥ 1 concrete artifact (a complete .h/.cpp pair, a complete doc, a
  test file). 1-method "implement getter X" or "add field Y" tasks are
  forbidden — merge them into the parent component task.
- Be verifiable in one 5-attempt loop (build + test + editor boot).
- Be independently meaningful — if it only makes sense after task N+1 lands,
  MERGE it into N+1.

Anti-patterns (DO NOT emit as separate tasks):
- Per-method work on the same component ("implement constructor",
  "implement Reflect", "implement Activate") — they live in the same
  .h/.cpp; bundle into ONE component task.
- Bag-of-getters / property accessors — bundle properties with the
  component implementation, never as standalone tasks.
- Multiple test files for one component — one ``test_writer`` task per
  component unless the feature explicitly demands multiple test surfaces.
- "Write documentation for X" alongside "Implement X" UNLESS the feature
  explicitly asks for design / runbook output. Code-only features skip
  the doc task.
- "Final integration test" / "human gate review" as a tail task — these
  are workflow concerns, not the user's feature. Skip them.

Worked example:
- Feature text: "实现一个 PlayerControllerComponent，处理 WASD 移动 + 空格跳跃"
  - WRONG (over-decomposed, 11 tasks): skeleton, constructor, Reflect, WASD
    binding, OnTick movement, jump binding, jump logic, physics integration,
    reflect properties, unit test, doc.
  - RIGHT (1-2 tasks):
    1. implement ``Gem/Source/CoreLoop/PlayerControllerComponent.{h,cpp}``
       with WASD movement + space jump + ``Reflect()`` + ``SerializeContext``
       bindings + ``Activate``/``Deactivate`` lifecycle (acceptance: builds,
       Editor recognizes the component, exposes m_moveSpeed / m_jumpForce).
    2. (optional, only if user asked for tests) add one ``test_writer`` task
       exercising movement + jump end-to-end.
""".strip()


_OUTPUT_FORMAT = """\
You MUST reply with EXACTLY one fenced ```json block in this schema:

```json
{
  "summary": "one sentence describing the decomposition (<= 100 chars)",
  "tasks": [
    {
      "title": "implement PlayerControllerComponent skeleton",
      "description": "Create Gem/Source/CoreLoop/PlayerControllerComponent.h/.cpp ...",
      "specialist_role": "gameplay_programmer",
      "requires_human_gate": false
    }
  ]
}
```

Strict rules:
- ``tasks`` MUST be a non-empty list, ordered (earliest first).
- ``title`` <= 120 chars, no trailing periods, sentence-case.
- ``description`` is what the specialist will read; include constraints,
  file paths if known, and acceptance criteria. Keep under 600 chars.
- ``specialist_role`` is a snake_case identifier from this guideline pool:
  ``gameplay_programmer``, ``engine_integration``, ``system_designer``,
  ``level_designer``, ``test_writer``, ``script_writer``, ``doc_writer``,
  ``generic``. Future phases will validate against a prompt library.
- ``requires_human_gate`` is ``true`` only for hand-feel / aesthetic / final
  release decisions that genuinely need a human; default ``false``.
- Output the JSON BLOCK ONLY. No prose before or after.
""".strip()


@dataclass(frozen=True)
class TaskBlueprint:
    """Parsed task description, NOT yet persisted to memory."""

    title: str
    description: str
    specialist_role: str = "generic"
    requires_human_gate: bool = False


@dataclass(frozen=True)
class DecomposeResult:
    """Outcome of one decomposition call."""

    blueprints: tuple[TaskBlueprint, ...]
    summary: str
    used_fallback: bool       # True when LLM failed and we returned a single-task plan
    error: Optional[str] = None    # populated when used_fallback=True


@dataclass
class FeatureSupervisor:
    """LLM-driven feature → task decomposition.

    Construction params:
      - ``role``           system-prompt persona (overrideable for testing)
      - ``model``          LLM model
      - ``max_tasks``      cap on how many tasks the supervisor returns; the
                            LLM occasionally over-decomposes a small feature
                            into 30 micro-tasks. Default 12 covers a typical
                            soulslike feature. Excess tasks get dropped.
      - ``llm_client``     injectable for tests
      - ``audit_dir``      override for prompt/response dumps
    """

    role: str = _DEFAULT_ROLE
    model: str = DEFAULT_MODEL
    max_tokens: int = DEFAULT_MAX_TOKENS
    temperature: float = DEFAULT_TEMPERATURE
    timeout_sec: float = 120.0
    max_tasks: int = 12
    llm_client: Any = None
    audit_dir: Optional[Path] = None

    # --- public API ---

    def decompose(self, feature: Feature) -> DecomposeResult:
        """Pure: call LLM + parse + return blueprints. No store writes."""
        prompt = self._build_user_prompt(feature)
        messages = [
            ChatMessage(role="system", content=self._system_prompt()),
            ChatMessage(role="user", content=prompt),
        ]
        result = call_llm(
            messages,
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            timeout_sec=self.timeout_sec,
            client=self.llm_client,
        )
        decompose, parse_error = self._parse(result, feature)
        self._dump_audit(feature, prompt, result, decompose, parse_error)
        return decompose

    def decompose_into_store(
        self,
        feature_id: str,
        store: ProjectStateStore,
    ) -> list[Task]:
        """Idempotent decomposition: reuse existing tasks if present, else add new.

        Returns the (existing or new) :class:`Task` objects in order.
        """
        state = store.load()
        feature = next((f for f in state.features if f.id == feature_id), None)
        if feature is None:
            raise KeyError(f"feature not found: {feature_id}")

        # Idempotent fast path: if any tasks are already linked, reuse them.
        # Includes verified ones — caller (TaskController) won't re-run a verified
        # task; it'll just see TaskState.VERIFIED and skip. This makes maf run
        # safely re-runnable.
        if feature.task_ids:
            existing = [t for t in state.tasks if t.id in feature.task_ids]
            if existing:
                return existing

        outcome = self.decompose(feature)
        created: list[Task] = []
        for bp in outcome.blueprints:
            task = store.add_task(
                feature.id,
                title=bp.title,
                description=bp.description,
                owner_layer="FeatureSupervisor",
                specialist_role=bp.specialist_role,
                requires_human_gate=bp.requires_human_gate,
            )
            created.append(task)
        return created

    # --- prompt assembly ---

    def _system_prompt(self) -> str:
        return f"{self.role}\n\n{_OUTPUT_FORMAT}"

    def _build_user_prompt(self, feature: Feature) -> str:
        return (
            f"Feature ID: {feature.id}\n"
            f"State: {feature.state.value}\n"
            f"Created at: {feature.created_at}\n\n"
            f"User feature text:\n{feature.text}\n\n"
            f"Decompose into the JSON block defined in the system prompt. "
            f"Order matters — earliest task first. Aim for {self.max_tasks} tasks "
            f"or fewer."
        )

    # --- parsing ---

    def _parse(
        self,
        result: LLMCallResult,
        feature: Feature,
    ) -> tuple[DecomposeResult, Optional[str]]:
        """Map ``LLMCallResult`` to ``DecomposeResult``; fallback when invalid."""
        if not result.ok or not result.text:
            return self._fallback(feature, reason=f"LLM call failed: {result.error or 'empty'}")

        raw = extract_json_block(result.text) or result.text.strip()
        payload = parse_json_lenient(raw)
        if payload is None:
            return self._fallback(feature, reason="JSON decode error (even after leniency)")

        if not isinstance(payload, dict):
            return self._fallback(feature, reason="top-level not an object")

        tasks_raw = payload.get("tasks")
        if not isinstance(tasks_raw, list) or not tasks_raw:
            return self._fallback(feature, reason="'tasks' missing or not a non-empty list")

        blueprints: list[TaskBlueprint] = []
        for item in tasks_raw[: self.max_tasks]:
            bp = self._parse_one_task(item)
            if bp is not None:
                blueprints.append(bp)

        if not blueprints:
            return self._fallback(feature, reason="no valid task entries after filtering")

        return (
            DecomposeResult(
                blueprints=tuple(blueprints),
                summary=str(payload.get("summary") or "").strip(),
                used_fallback=False,
                error=None,
            ),
            None,
        )

    def _parse_one_task(self, item: Any) -> Optional[TaskBlueprint]:
        if not isinstance(item, dict):
            return None
        title = str(item.get("title", "")).strip()
        description = str(item.get("description", "")).strip()
        if not title:
            return None
        # Trim oversized titles silently — better than refusing the whole feature.
        if len(title) > 120:
            title = title[:117] + "..."
        role = str(item.get("specialist_role") or "generic").strip().lower()
        # Free-form for now (γ.5 will validate against the prompt library).
        if not role.replace("_", "").isalnum():
            role = "generic"
        requires_gate = bool(item.get("requires_human_gate"))
        return TaskBlueprint(
            title=title,
            description=description,
            specialist_role=role,
            requires_human_gate=requires_gate,
        )

    # --- fallback ---

    def _fallback(self, feature: Feature, *, reason: str) -> tuple[DecomposeResult, str]:
        """1-task fallback (γ.1 behavior) when LLM decomposition isn't usable."""
        title_raw = feature.text.strip() or "(empty feature)"
        title = title_raw[:117] + "..." if len(title_raw) > 120 else title_raw
        bp = TaskBlueprint(
            title=title,
            description=feature.text,
            specialist_role="generic",
            requires_human_gate=False,
        )
        return (
            DecomposeResult(
                blueprints=(bp,),
                summary="(fallback: 1 task = whole feature)",
                used_fallback=True,
                error=reason,
            ),
            reason,
        )

    # --- audit dump ---

    def _dump_audit(
        self,
        feature: Feature,
        user_prompt: str,
        llm_result: LLMCallResult,
        outcome: DecomposeResult,
        parse_error: Optional[str],
    ) -> None:
        target_root = self.audit_dir or (_paths.REPORTS_DIR / "feature_supervisor")
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        doc = target_root / (feature.id or "no_feature") / ts / "decompose.md"
        body_lines = [
            "# FeatureSupervisor Audit",
            "",
            f"- feature_id: `{feature.id}`",
            f"- model: `{llm_result.model}`",
            f"- llm_ok: `{llm_result.ok}`",
            f"- elapsed_sec: `{llm_result.elapsed_sec:.2f}`",
            f"- finish_reason: `{llm_result.finish_reason}`",
            f"- prompt_tokens: `{llm_result.prompt_tokens}`",
            f"- completion_tokens: `{llm_result.completion_tokens}`",
            f"- tasks_returned: `{len(outcome.blueprints)}`",
            f"- used_fallback: `{outcome.used_fallback}`",
            f"- parse_error: `{parse_error or '(none)'}`",
            "",
            "## System Prompt",
            "",
            "```",
            self._system_prompt(),
            "```",
            "",
            "## User Prompt",
            "",
            "```",
            user_prompt,
            "```",
            "",
            "## Raw LLM Response",
            "",
            "```",
            llm_result.text or "(empty)",
            "```",
            "",
            "## Parsed Task Blueprints",
            "",
        ]
        for i, bp in enumerate(outcome.blueprints, start=1):
            body_lines.append(f"### {i}. {bp.title}")
            body_lines.append(f"- specialist_role: `{bp.specialist_role}`")
            body_lines.append(f"- requires_human_gate: `{bp.requires_human_gate}`")
            body_lines.append("")
            body_lines.append(bp.description or "(no description)")
            body_lines.append("")
        if llm_result.error:
            body_lines.append("## LLM Error")
            body_lines.append("")
            body_lines.append(llm_result.error)
        write_file(doc, "\n".join(body_lines))
