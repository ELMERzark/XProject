"""LLM verifier: does the implementation match what the design doc says?

This is the only β verifier with an LLM in its hot path. It bundles the
design markdown + the implementation source into a structured prompt,
asks the model to judge consistency, and parses the JSON reply back into
a :class:`VerifyOutcome` everybody else uses.

What "consistency" means here (operational definition for the prompt):
  - Every requirement stated in the design has a corresponding mention or
    implementation in the code.
  - Code does not introduce major systems / fields the design doesn't
    mention (silent scope creep).
  - Naming + EBus contract names line up between the two surfaces.

The verifier is deliberately conservative:
  - If the LLM refuses / can't be parsed / produces empty output → ok=False
    with an "unparseable verdict" issue (severity ERROR). Better to flag a
    weird-output case than silently let it through.
  - On a passing verdict but with non-empty issue list, ok stays True;
    issues get logged as WARNING severity for supervisors to weigh.

A full audit trail of (prompt, response, parsed verdict) is dumped to
``maf/reports/verify/<task_id>/<ts>/design.md`` so γ supervisors can
review the LLM's work after the fact.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Sequence

from .. import paths as _paths
from ..memory import IssueSeverity, VerifyKind
from ..tools.files import PathLike, read_file, write_file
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
from .base import VerifyContext, VerifyOutcome, Verifier, trim_errors


_SYSTEM_PROMPT = """\
You are a design-consistency verifier for a C++ game project (O3DE).
Read a design document and the corresponding C++ implementation files, then
return a JSON verdict in this EXACT shape:

```json
{
  "ok": true,
  "rationale": "one sentence explaining the overall judgement",
  "issues": [
    {"severity": "error" | "warning" | "info",
     "summary": "one short sentence per issue, English or Chinese, max 200 chars"}
  ]
}
```

Rules:
- ``ok`` is ``true`` only when the implementation covers what the design
  asks for, with no major silent scope creep.
- ``issues`` may be empty even when ``ok`` is ``true`` (e.g. minor naming
  drift you want to flag without failing).
- ``severity`` strings MUST be one of ``error / warning / info`` (lowercase).
- Output the JSON inside a fenced ```json``` block, nothing else outside it.
- Keep ``rationale`` to ONE sentence. Keep ``issues[*].summary`` short.
"""


@dataclass(frozen=True)
class _Verdict:
    """Parsed LLM verdict (internal use only)."""

    ok: bool
    rationale: str
    issues: tuple[dict[str, str], ...]


@dataclass
class DesignConsistencyVerifier(Verifier):
    """Compare a design doc against an implementation slice via LLM.

    Two configuration paths:
      - ``design_doc_paths`` + ``code_paths`` are the sources to compare.
      - ``module_id`` is purely descriptive (used in prompt + report title).

    Tests can inject ``llm_client`` to bypass the network. Real callers
    leave it as ``None`` and we'll build one from KEY.txt.
    """

    design_doc_paths: Sequence[PathLike] = field(default_factory=tuple)
    code_paths: Sequence[PathLike] = field(default_factory=tuple)
    module_id: str = ""
    model: str = DEFAULT_MODEL
    max_tokens: int = DEFAULT_MAX_TOKENS
    temperature: float = DEFAULT_TEMPERATURE
    timeout_sec: float = 120.0
    max_doc_chars: int = 8000              # cap each doc / file in the prompt
    max_issue_count: int = 5
    llm_client: Any = None                  # injectable for tests

    KIND = VerifyKind.DESIGN_CONSISTENCY

    def __post_init__(self) -> None:
        super().__init__(store=None)

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        started = time.monotonic()

        if not self.design_doc_paths or not self.code_paths:
            return self._abort(
                ctx,
                "no design_doc_paths or code_paths configured",
                started=started,
            )

        prompt_text, missing = self._build_prompt(ctx.project_root)
        if not prompt_text:
            return self._abort(
                ctx,
                f"could not assemble prompt; missing files: {', '.join(missing)}",
                started=started,
            )

        messages = [
            ChatMessage(role="system", content=_SYSTEM_PROMPT),
            ChatMessage(role="user", content=prompt_text),
        ]
        result = call_llm(
            messages,
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            timeout_sec=self.timeout_sec,
            client=self.llm_client,
        )

        artifacts_dir = self._dump_audit(ctx.task_id, prompt_text, result)

        if not result.ok or not result.text:
            return self._record_failure(
                ctx,
                outcome_summary=f"[design_consistency] LLM_ERROR: {result.error}",
                error_lines=[result.error or "LLM call failed"],
                artifacts_dir=artifacts_dir,
                started=started,
                open_issues=ctx.open_issues_on_failure,
                issue_severity=IssueSeverity.ERROR,
            )

        verdict = self._parse_verdict(result.text)
        if verdict is None:
            return self._record_failure(
                ctx,
                outcome_summary="[design_consistency] UNPARSEABLE_VERDICT",
                error_lines=[
                    "LLM response did not contain a parseable JSON verdict",
                    f"raw head: {result.text[:200]}",
                ],
                artifacts_dir=artifacts_dir,
                started=started,
                open_issues=ctx.open_issues_on_failure,
                issue_severity=IssueSeverity.ERROR,
            )

        # Build outcome from verdict.
        error_lines = [self._format_issue(i) for i in verdict.issues]
        trimmed = trim_errors(error_lines, limit=10)

        verify_run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=verdict.ok,
            errors=list(trimmed),
            artifacts_dir=artifacts_dir,
        )

        if ctx.open_issues_on_failure:
            self._open_issues_from_verdict(ctx.task_id, verdict)

        head = "[design_consistency] " + ("PASS" if verdict.ok else "FAIL")
        summary = (
            f"{head}  module={self.module_id or '(none)'}  "
            f"issues={len(verdict.issues)}  "
            f"elapsed={time.monotonic() - started:.1f}s\n"
            f"rationale: {verdict.rationale}"
        )

        return VerifyOutcome(
            ok=verdict.ok,
            kind=self.KIND,
            verify_run_id=verify_run.id,
            errors=trimmed,
            artifacts_dir=artifacts_dir,
            summary=summary,
            elapsed_sec=time.monotonic() - started,
        )

    # --- internals ---

    def _build_prompt(self, project_root: Path) -> tuple[str, list[str]]:
        """Read all source files; return (prompt_text, missing_files).

        ``missing_files`` is a list of paths we couldn't read; if any are
        present the verifier aborts with a clear error rather than asking
        the LLM to judge incomplete inputs.
        """
        sections: list[str] = []
        missing: list[str] = []

        sections.append(f"Module: {self.module_id or '(unspecified)'}")
        sections.append("")
        sections.append("== DESIGN DOCUMENTS ==")
        for raw_path in self.design_doc_paths:
            text, err = self._read_doc(raw_path, project_root)
            if err:
                missing.append(err)
                continue
            sections.append(f"\n### {raw_path}\n")
            sections.append(self._truncate_doc(text))

        sections.append("\n== IMPLEMENTATION FILES ==")
        for raw_path in self.code_paths:
            text, err = self._read_doc(raw_path, project_root)
            if err:
                missing.append(err)
                continue
            sections.append(f"\n### {raw_path}\n")
            sections.append("```cpp")
            sections.append(self._truncate_doc(text))
            sections.append("```")

        sections.append(
            "\nReturn the JSON verdict described in the system message. "
            "Output ONLY the JSON; no preamble, no apology."
        )
        if missing:
            return "", missing
        return "\n".join(sections), missing

    def _read_doc(self, raw_path: PathLike, project_root: Path) -> tuple[str, Optional[str]]:
        """Read ``raw_path`` (relative paths resolved under ``project_root``)."""
        p = Path(raw_path)
        if not p.is_absolute():
            p = project_root / p
        if not p.exists() or not p.is_file():
            return "", str(raw_path)
        try:
            return read_file(p), None
        except OSError:
            return "", str(raw_path)

    def _truncate_doc(self, text: str) -> str:
        if len(text) <= self.max_doc_chars:
            return text
        head = text[: self.max_doc_chars]
        return head + f"\n... (truncated; original {len(text)} chars)"

    def _parse_verdict(self, llm_text: str) -> Optional[_Verdict]:
        raw = extract_json_block(llm_text)
        if raw is None:
            # Last-ditch: try parsing the whole reply.
            raw = llm_text.strip()
        payload = parse_json_lenient(raw)
        if payload is None:
            return None
        if not isinstance(payload, dict):
            return None
        ok_val = payload.get("ok")
        if not isinstance(ok_val, bool):
            return None
        rationale = str(payload.get("rationale", "") or "").strip()
        raw_issues = payload.get("issues", []) or []
        if not isinstance(raw_issues, list):
            return None
        issues: list[dict[str, str]] = []
        for item in raw_issues:
            if not isinstance(item, dict):
                continue
            sev = str(item.get("severity", "")).strip().lower()
            if sev not in ("error", "warning", "info"):
                continue
            summary = str(item.get("summary", "") or "").strip()
            if not summary:
                continue
            issues.append({"severity": sev, "summary": summary[:300]})
        return _Verdict(ok=ok_val, rationale=rationale, issues=tuple(issues))

    def _format_issue(self, issue: dict[str, str]) -> str:
        return f"[{issue['severity']}] {issue['summary']}"

    def _open_issues_from_verdict(self, task_id: str, verdict: _Verdict) -> None:
        """Map LLM-reported issues onto memory issues. Capped at ``max_issue_count``."""
        sev_map = {
            "error": IssueSeverity.ERROR,
            "warning": IssueSeverity.WARNING,
            "info": IssueSeverity.INFO,
        }
        opened = 0
        seen: set[str] = set()
        # Order: errors first, then warnings, then info — most actionable first.
        ordered = sorted(
            verdict.issues,
            key=lambda i: {"error": 0, "warning": 1, "info": 2}.get(i["severity"], 3),
        )
        for item in ordered:
            if opened >= self.max_issue_count:
                break
            key = item["summary"]
            if key in seen:
                continue
            seen.add(key)
            self.store.open_issue(
                source="DesignConsistencyVerifier",
                severity=sev_map[item["severity"]],
                summary=item["summary"],
                task_id=task_id,
            )
            opened += 1

    def _dump_audit(
        self,
        task_id: str,
        prompt_text: str,
        result: LLMCallResult,
    ) -> str:
        """Write a markdown audit doc with prompt + LLM response. Returns its dir path."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        doc_dir = _paths.REPORTS_DIR / "verify" / (task_id or "no_task") / ts
        doc_path = doc_dir / "design.md"
        body = (
            f"# Design Consistency Verifier Audit\n\n"
            f"- task_id: `{task_id}`\n"
            f"- module: `{self.module_id or '(none)'}`\n"
            f"- model: `{result.model}`\n"
            f"- ok: `{result.ok}`\n"
            f"- elapsed_sec: `{result.elapsed_sec:.2f}`\n"
            f"- finish_reason: `{result.finish_reason}`\n"
            f"- prompt_tokens: `{result.prompt_tokens}`\n"
            f"- completion_tokens: `{result.completion_tokens}`\n\n"
            f"## Prompt\n\n```\n{prompt_text}\n```\n\n"
            f"## Raw LLM Response\n\n```\n{result.text or '(empty)'}\n```\n"
        )
        if result.error:
            body += f"\n## Error\n\n{result.error}\n"
        write_file(doc_path, body)
        return str(doc_dir.resolve())

    def _abort(self, ctx: VerifyContext, reason: str, *, started: float) -> VerifyOutcome:
        """Failure mode for misconfiguration (no docs / no code) — no LLM call made."""
        run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=False,
            errors=[reason],
            artifacts_dir=None,
        )
        if ctx.open_issues_on_failure:
            self.store.open_issue(
                source="DesignConsistencyVerifier",
                severity=IssueSeverity.ERROR,
                summary=reason,
                task_id=ctx.task_id,
            )
        return VerifyOutcome(
            ok=False,
            kind=self.KIND,
            verify_run_id=run.id,
            errors=(reason,),
            artifacts_dir=None,
            summary=f"[design_consistency] CONFIG_ERROR: {reason}",
            elapsed_sec=time.monotonic() - started,
        )

    def _record_failure(
        self,
        ctx: VerifyContext,
        *,
        outcome_summary: str,
        error_lines: list[str],
        artifacts_dir: Optional[str],
        started: float,
        open_issues: bool,
        issue_severity: IssueSeverity,
    ) -> VerifyOutcome:
        """Failure mode where LLM was called but came back broken."""
        trimmed = trim_errors(error_lines, limit=10)
        run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=False,
            errors=list(trimmed),
            artifacts_dir=artifacts_dir,
        )
        if open_issues:
            self.store.open_issue(
                source="DesignConsistencyVerifier",
                severity=issue_severity,
                summary=trimmed[0] if trimmed else "DesignConsistency call failed",
                task_id=ctx.task_id,
            )
        return VerifyOutcome(
            ok=False,
            kind=self.KIND,
            verify_run_id=run.id,
            errors=trimmed,
            artifacts_dir=artifacts_dir,
            summary=outcome_summary,
            elapsed_sec=time.monotonic() - started,
        )
