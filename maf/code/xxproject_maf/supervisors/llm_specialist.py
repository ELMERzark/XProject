"""First real :class:`Specialist` implementation, backed by DeepSeek.

The LLM speaks C++. We hand it the task description, the feature it belongs
to, and any prior-attempt errors, and ask for a JSON reply with files[] +
a summary. The reply gets parsed into a :class:`SpecialistResult` the
TaskController can apply.

Design notes:
  - ``role`` is a free-form prompt fragment ("you are a C++ gameplay
    programmer; you write components for an O3DE Gem..."). γ.5 will
    populate this from ``maf/code/prompts/<role>.md`` files; γ.2 just lets
    the caller pass any string. Default role is intentionally minimal so
    the verifier-targeted failure tests don't depend on prompt detail.
  - We require the LLM to output *exactly* a fenced ```json block`` with
    a strict schema. ``extract_json_block`` from tools.llm handles fence
    + balanced-brace fallback. Anything else → ``ok=False`` with a clear
    refusal reason; the controller treats that like any other attempt
    failure.
  - Audit dump goes to ``maf/reports/specialist/<task_id>/<ts>/llm.md``
    with the prompt + raw response + parsed verdict. Same shape the
    DesignConsistencyVerifier uses, so reports/ is uniform.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from .. import paths as _paths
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
from .specialist import AttemptContext, Specialist, SpecialistResult


_DEFAULT_ROLE = """\
You are a senior C++ programmer working on an O3DE game project.
Output complete, compilable .h / .cpp files. Match O3DE's component model:
  - AZ_COMPONENT macros, namespaces XXProject {}, AzCore types.
  - Files live under Gem/Source/<Module>/ or Gem/Include/XXProject/.
  - Keep dependencies minimal; never invent third-party headers.
""".strip()


_OUTPUT_FORMAT = """\
You MUST reply with EXACTLY one fenced ```json block in this schema:

```json
{
  "summary": "one short sentence describing the change (<= 80 chars)",
  "ok": true,
  "files": [
    {"path": "Gem/Source/CoreLoop/Foo.h",   "content": "...full file body..."},
    {"path": "Gem/Source/CoreLoop/Foo.cpp", "content": "...full file body..."}
  ]
}
```

Strict rules:
- ``files[].path`` MUST be relative to the project root, with forward slashes.
- ``files[].content`` MUST be the complete file body (do NOT abbreviate).
- ``files`` MAY be empty but the field must be present.
- If the task cannot be done, output ``{"ok": false, "summary": "<why>",
  "refusal_reason": "<short>", "files": []}``.
- Output the JSON BLOCK ONLY. No prose before or after.
""".strip()


@dataclass
class LLMSpecialist(Specialist):
    """Specialist that produces a SpecialistResult by calling an LLM.

    Constructor params:
      - ``role``       prompt fragment describing this specialist's persona.
      - ``model``      LLM model name; defaults to ``deepseek-chat``.
      - ``llm_client`` injectable for tests; production leaves None.
      - ``max_tokens`` per-call generation cap. 4096 is plenty for one .h+.cpp
        pair at typical sizes; raise for longer specs.
      - ``audit_dir``  override for where to dump prompts/responses; default
        ``maf/reports/specialist/``.
    """

    role: str = _DEFAULT_ROLE
    model: str = DEFAULT_MODEL
    max_tokens: int = DEFAULT_MAX_TOKENS
    temperature: float = DEFAULT_TEMPERATURE
    timeout_sec: float = 120.0
    llm_client: Any = None
    audit_dir: Optional[Path] = None
    # V9.1: when True, this specialist reads
    # ``user/log/xxproject_scene_snapshot.json`` and injects a compact
    # text rendering of current scene state into the user prompt. Set
    # by build_specialist_registry for the level_designer role only —
    # cpp-writer / test_writer / doc_writer ignore it (scene state has
    # no bearing on those).
    inject_scene_snapshot: bool = False

    def produce_spec(self, ctx: AttemptContext) -> SpecialistResult:
        prompt = self._build_user_prompt(ctx)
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
        spec, parse_error = self._parse_to_spec(result)
        self._dump_audit(ctx, prompt, result, spec, parse_error)
        return spec

    # --- prompt assembly ---

    def _system_prompt(self) -> str:
        return f"{self.role}\n\n{_OUTPUT_FORMAT}"

    def _build_user_prompt(self, ctx: AttemptContext) -> str:
        sections: list[str] = []
        sections.append(f"Task ID: {ctx.task_id}")
        sections.append(f"Task title: {ctx.task_title}")
        if ctx.task_description and ctx.task_description != ctx.task_title:
            sections.append(f"Task description:\n{ctx.task_description}")
        if ctx.feature_text:
            sections.append(f"Parent feature ({ctx.feature_id}):\n{ctx.feature_text}")
        sections.append(f"Attempt {ctx.attempt} of {ctx.max_attempts}")

        # v6: cross-task context. If earlier tasks in this (or any prior)
        # feature already committed public EBus headers, the snapshot lets
        # this task see those signatures verbatim instead of guessing.
        # ``collect_public_api_context`` returns "" when nothing's there yet.
        if ctx.public_api_snapshot:
            sections.append("\n" + ctx.public_api_snapshot.rstrip())

        # V9.1: scene context injection for level_designer (and any other
        # role whose specialist was built with inject_scene_snapshot=True).
        # Reads the snapshot Editor wrote at last pump; renders to compact
        # text. None / empty = silent fallback to "blind" prompt — no
        # error or stub text, the LLM simply sees nothing about the scene.
        if self.inject_scene_snapshot:
            scene_text = self._scene_context_text()
            if scene_text:
                sections.append("\n" + scene_text)

        if ctx.prior_errors:
            sections.append(
                "\nThe previous attempt FAILED. Errors to fix in this round:\n"
                + "\n".join(f"  - {e}" for e in ctx.prior_errors)
            )
        if ctx.prior_outcomes:
            sections.append(
                "\nVerifier verdicts from prior attempt:\n"
                + "\n".join(
                    f"  - {vo.kind.value}: {'PASS' if vo.ok else 'FAIL'}"
                    for vo in ctx.prior_outcomes
                )
            )

        sections.append(
            "\nProduce the JSON block now. Remember:\n"
            "  - complete file bodies (no '...' / '<rest unchanged>')\n"
            "  - paths relative to project root, forward slashes\n"
            "  - call into existing public API headers (above) by their"
            " *exact* names + signatures — do not invent methods\n"
            "  - reply with the JSON block ONLY"
        )
        return "\n".join(sections)

    def _scene_context_text(self) -> str:
        """Read scene snapshot + render for prompt. Returns "" on any
        error so injection silently degrades to no-context.

        V9.9: uses ``summarize_with_diff`` so the LLM sees a delta
        instead of the full snapshot when prior call already showed
        the baseline. Cuts repeat-render token cost dramatically on
        multi-task features. Auto fall-back to full render when:
          - no cache exists (first-ever level_designer call)
          - cache is stale / corrupt
          - more than 30% of entities changed (diff bigger than full)"""
        try:
            from ..tools.scene_snapshot import (
                is_snapshot_stale,
                read_snapshot,
                summarize_with_diff,
            )
            snap = read_snapshot()
            if snap is None:
                return ""
            text = summarize_with_diff(snap)
            if not text:
                return ""
            stale_hint = ""
            try:
                if is_snapshot_stale(snap):
                    stale_hint = (
                        " (NOTE: snapshot is older than 1 hour — scene may "
                        "have changed; treat positions as approximate)"
                    )
            except Exception:    # noqa: BLE001
                pass
            return text + stale_hint
        except Exception:    # noqa: BLE001
            return ""

    # --- parsing ---

    def _parse_to_spec(
        self,
        result: LLMCallResult,
    ) -> tuple[SpecialistResult, Optional[str]]:
        """Convert ``LLMCallResult`` to ``SpecialistResult`` + parse-error string."""
        if not result.ok or not result.text:
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason=f"LLM call failed: {result.error or 'no text'}",
                ),
                result.error or "no text",
            )

        # V7: ``finish_reason == "length"`` means the model hit max_tokens before
        # closing its JSON block. The remaining text is structurally truncated
        # (string mid-quote, dict missing closing brace, etc.) and lenient-parse
        # cannot reconstruct it. Return refusal early so the next attempt's
        # prior_errors gets a clear "truncated" signal — TaskController can then
        # tell the LLM to shrink output rather than re-parsing the same garbage.
        if result.finish_reason == "length":
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason=(
                        f"LLM output truncated at max_tokens={self.max_tokens} "
                        "(finish_reason=length). Reduce scope: write fewer files "
                        "per task, shorten comments, drop verbose examples."
                    ),
                ),
                "output truncated at max_tokens",
            )

        raw = extract_json_block(result.text) or result.text.strip()
        # Strict ``json.loads`` first; on failure, ``parse_json_lenient``
        # will iteratively escape stray double quotes inside string values
        # (the most common LLM output bug — C++ ``#include "Foo.h"`` written
        # without escaping the inner quotes). Returns None when even the
        # tolerant pass can't recover the structure.
        payload = parse_json_lenient(raw)
        if payload is None:
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason="LLM output was not valid JSON (even after leniency)",
                ),
                "lenient json parse failed",
            )

        if not isinstance(payload, dict):
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason="LLM JSON top-level was not an object",
                ),
                f"top-level type: {type(payload).__name__}",
            )

        # Optional fast path: explicit ok=False refusal.
        ok_field = payload.get("ok")
        if ok_field is False:
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason=str(payload.get("refusal_reason") or payload.get("summary") or "(no reason)"),
                    summary=str(payload.get("summary") or ""),
                ),
                None,
            )

        # ok must be True (not absent, not a non-bool value).
        if ok_field is not True:
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason=f"missing or non-bool 'ok' field: {ok_field!r}",
                ),
                "ok-field-shape",
            )

        # V8-hybrid: a level_designer-style specialist outputs ``mcp_batch``
        # instead of ``files``. Apply layer detects which payload shape and
        # routes accordingly. The two are mutually exclusive — either source
        # files OR Editor scene mutations, never both in one task.
        mcp_batch_raw = payload.get("mcp_batch")
        if mcp_batch_raw is not None:
            if not isinstance(mcp_batch_raw, list):
                return (
                    SpecialistResult(
                        ok=False,
                        refusal_reason="'mcp_batch' must be a list of {tool, args} ops",
                    ),
                    "mcp_batch-not-list",
                )
            ops: list[dict] = []
            bad_ops: list[str] = []
            for item in mcp_batch_raw:
                if not isinstance(item, dict):
                    bad_ops.append("non-dict op")
                    continue
                tool_name = item.get("tool")
                args_dict = item.get("args") or {}
                if not isinstance(tool_name, str) or not tool_name:
                    bad_ops.append(f"missing 'tool': {item!r}"[:80])
                    continue
                if not isinstance(args_dict, dict):
                    bad_ops.append(f"args not a dict: {item!r}"[:80])
                    continue
                ops.append({"tool": tool_name, "args": args_dict})
            if bad_ops and not ops:
                return (
                    SpecialistResult(
                        ok=False,
                        refusal_reason=f"all mcp_batch[] entries invalid: {'; '.join(bad_ops[:3])}",
                    ),
                    "all-mcp_batch-invalid",
                )
            summary = str(payload.get("summary") or "").strip()
            return (
                SpecialistResult(
                    mcp_batch=tuple(ops),
                    summary=summary,
                    ok=True,
                ),
                None,
            )

        files_raw = payload.get("files")
        if not isinstance(files_raw, list):
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason="'files' must be a list (or use 'mcp_batch' for level_designer tasks)",
                ),
                "files-not-list",
            )

        files: list[tuple[str, str]] = []
        skipped: list[str] = []
        for item in files_raw:
            if not isinstance(item, dict):
                skipped.append("non-dict file entry")
                continue
            path = str(item.get("path", "")).strip()
            content = item.get("content")
            if not path or not isinstance(content, str):
                skipped.append(f"bad file entry: {item!r}"[:80])
                continue
            normalized = path.replace("\\", "/").lstrip("./")
            files.append((normalized, content))

        if skipped and not files:
            # All files invalid — refuse rather than apply nothing useful.
            return (
                SpecialistResult(
                    ok=False,
                    refusal_reason=f"all files[] entries invalid: {'; '.join(skipped[:3])}",
                ),
                "all-files-invalid",
            )

        summary = str(payload.get("summary") or "").strip()
        return (
            SpecialistResult(
                files=tuple(files),
                summary=summary,
                ok=True,
            ),
            None,
        )

    # --- audit ---

    def _dump_audit(
        self,
        ctx: AttemptContext,
        user_prompt: str,
        result: LLMCallResult,
        spec: SpecialistResult,
        parse_error: Optional[str],
    ) -> None:
        target_root = self.audit_dir or (_paths.REPORTS_DIR / "specialist")
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        doc = target_root / (ctx.task_id or "no_task") / ts / "llm.md"
        body = (
            f"# LLMSpecialist Audit\n\n"
            f"- task_id: `{ctx.task_id}`\n"
            f"- attempt: {ctx.attempt} / {ctx.max_attempts}\n"
            f"- model: `{result.model}`\n"
            f"- llm_ok: `{result.ok}`\n"
            f"- elapsed_sec: `{result.elapsed_sec:.2f}`\n"
            f"- finish_reason: `{result.finish_reason}`\n"
            f"- prompt_tokens: `{result.prompt_tokens}`\n"
            f"- completion_tokens: `{result.completion_tokens}`\n"
            f"- spec_ok: `{spec.ok}`\n"
            f"- file_count: `{spec.file_count}`\n"
            f"- parse_error: `{parse_error or '(none)'}`\n\n"
            f"## System Prompt\n\n```\n{self._system_prompt()}\n```\n\n"
            f"## User Prompt\n\n```\n{user_prompt}\n```\n\n"
            f"## Raw LLM Response\n\n```\n{result.text or '(empty)'}\n```\n"
        )
        if result.error:
            body += f"\n## LLM Error\n\n{result.error}\n"
        if not spec.ok:
            body += f"\n## Refusal Reason\n\n{spec.refusal_reason}\n"
        write_file(doc, body)
