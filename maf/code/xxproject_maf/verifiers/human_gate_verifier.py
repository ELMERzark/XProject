"""HumanGate verifier — block until a human decides.

Per ADR-004 the gate is implemented as: queue a question into ``human_gate_pending``,
write a markdown evidence doc the user can edit, then poll until either:
  - the user answers via CLI (``maf gate answer ...``), or
  - the user edits the doc and runs ``maf gate sync ...``, or
  - the timeout elapses → mark gate TIMEOUT and fail the verify.

ok semantics:
  - ``ok = True`` when the answer is *affirmative* (yes / approve / 通过 / etc.)
  - ``ok = False`` when the answer is *negative* (no / reject / 拒绝 / etc.)
  - ``ok = False`` on timeout (and gate state flips to ``TIMEOUT``)
  - Free-form answers that don't match either dictionary default to
    ``ok=True`` because the user took the trouble to write something —
    supervisors can still inspect ``outcome.errors[0]`` to see the literal
    answer and override.

We intentionally don't try to LLM-classify the answer. Keep the dictionary
explicit and overridable; supervisors that want fancier classification can
post-process the gate themselves.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

from ..memory import HumanGateState, IssueSeverity, VerifyKind
from ..memory.schema import HumanGate
from ..tools import state as state_tool
from .base import VerifyContext, VerifyOutcome, Verifier, trim_errors


def _is_ascii(s: str) -> bool:
    return all(ord(c) < 0x80 for c in s)


def _keyword_matches(text: str, kw: str) -> bool:
    """Whole-word match for ASCII keywords; substring for CJK."""
    if not kw:
        return False
    if _is_ascii(kw):
        # Negative lookbehind / lookahead asserting non-alphanumeric boundary.
        pattern = r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])"
        return re.search(pattern, text) is not None
    return kw in text


_DEFAULT_AFFIRMATIVE = (
    "yes", "y", "ok", "okay", "approve", "approved", "pass", "passed",
    "ship", "looks good", "lgtm",
    "通过", "同意", "可以", "好的", "是",
)
_DEFAULT_NEGATIVE = (
    "no", "n", "reject", "rejected", "fail", "failed", "deny", "denied",
    "拒绝", "否", "不行", "不可以", "不通过",
)


@dataclass
class HumanGateVerifier(Verifier):
    """Block on a human decision; record the answer as a verify run.

    Construction parameters:
      - ``question``                    the prompt shown to the user
      - ``options``                     optional multiple-choice hint list
      - ``evidence_paths``              files / log paths the gate doc links to
      - ``timeout_sec``                 max wait. Default 1h (people are slow)
      - ``poll_interval_sec``           how often to re-read state
      - ``affirmative_answers`` /
        ``negative_answers``            override the default dictionaries
      - ``sleep_fn``                    injectable for tests (defaults to time.sleep)
    """

    question: str = ""
    options: Sequence[str] = field(default_factory=tuple)
    evidence_paths: Sequence[str] = field(default_factory=tuple)
    timeout_sec: float = 3600.0
    poll_interval_sec: float = 1.0
    affirmative_answers: Sequence[str] = field(default_factory=lambda: _DEFAULT_AFFIRMATIVE)
    negative_answers: Sequence[str] = field(default_factory=lambda: _DEFAULT_NEGATIVE)
    sleep_fn: Callable[[float], None] = time.sleep

    KIND = VerifyKind.HUMAN_GATE

    def __post_init__(self) -> None:
        super().__init__(store=None)

    def verify(self, ctx: VerifyContext) -> VerifyOutcome:
        started = time.monotonic()

        if not self.question.strip():
            return self._abort(ctx, "question must not be empty", started=started)

        # 1. Queue the gate + write the evidence doc.
        gate = state_tool.request_human_gate(
            ctx.task_id,
            self.question,
            options=list(self.options),
            evidence_paths=list(self.evidence_paths),
        )

        # 2. Poll until answered, timed out, or canceled.
        gate, timed_out = self._wait_for_answer(gate.id, started=started)

        # 3. Translate to outcome.
        if timed_out:
            self._mark_timeout(gate.id)
            return self._record_outcome(
                ctx,
                ok=False,
                gate_id=gate.id,
                answer=None,
                error_lines=[
                    f"human gate {gate.id} timed out after {self.timeout_sec:.0f}s "
                    f"without an answer"
                ],
                summary_tag="TIMEOUT",
                started=started,
                open_issues=ctx.open_issues_on_failure,
                issue_severity=IssueSeverity.ERROR,
            )

        # ANSWERED branch.
        answer = (gate.answer or "").strip()
        verdict, label = self._classify(answer)
        if verdict is True:
            return self._record_outcome(
                ctx,
                ok=True,
                gate_id=gate.id,
                answer=answer,
                error_lines=[],
                summary_tag=f"APPROVED ({label})",
                started=started,
                open_issues=False,
                issue_severity=IssueSeverity.INFO,
            )
        if verdict is False:
            return self._record_outcome(
                ctx,
                ok=False,
                gate_id=gate.id,
                answer=answer,
                error_lines=[f"user rejected gate {gate.id}: {answer!r}"],
                summary_tag=f"REJECTED ({label})",
                started=started,
                open_issues=ctx.open_issues_on_failure,
                issue_severity=IssueSeverity.ERROR,
            )
        # Unclear answer — default to ok=True (user responded; supervisor decides).
        return self._record_outcome(
            ctx,
            ok=True,
            gate_id=gate.id,
            answer=answer,
            # Surface the answer text in errors[] so a supervisor reading the
            # outcome can see it without re-loading the gate object.
            error_lines=[f"unclassified answer: {answer!r}"],
            summary_tag="ANSWERED (unclassified)",
            started=started,
            open_issues=False,
            issue_severity=IssueSeverity.INFO,
        )

    # --- internals ---

    def _wait_for_answer(self, gate_id: str, *, started: float) -> tuple[HumanGate, bool]:
        """Poll the store; return ``(gate, timed_out)``."""
        deadline = started + self.timeout_sec
        while True:
            gates = self.store.load().human_gate_pending
            current = next((g for g in gates if g.id == gate_id), None)
            if current is None:
                # Should not happen — request_human_gate just wrote it.
                # If it does, treat as a fresh PENDING placeholder so we time out.
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"gate {gate_id} disappeared from memory")
                self.sleep_fn(self.poll_interval_sec)
                continue
            if current.state is HumanGateState.ANSWERED:
                return current, False
            if current.state is HumanGateState.TIMEOUT:
                # Already marked timeout by another caller — surface as timeout.
                return current, True
            if time.monotonic() >= deadline:
                return current, True
            self.sleep_fn(self.poll_interval_sec)

    def _mark_timeout(self, gate_id: str) -> None:
        """Move PENDING gate to TIMEOUT in memory. Idempotent."""
        with self.store.transaction() as state:
            for g in state.human_gate_pending:
                if g.id == gate_id and g.state is HumanGateState.PENDING:
                    g.state = HumanGateState.TIMEOUT
                    return

    def _classify(self, answer: str) -> tuple[Optional[bool], str]:
        """Return (True/False/None, matched-keyword).

        Matching rules:
          - ASCII keywords match whole-word (regex with non-alphanum boundary).
            Prevents short tokens like ``y`` / ``n`` from accidentally matching
            inside ``parry`` / ``many``.
          - CJK keywords match plain substring (no word-boundary concept in
            CJK), so ``通过`` matches inside ``通过新版``.
        """
        if not answer:
            return None, ""
        lower = answer.strip().lower()
        for kw in self.affirmative_answers:
            if _keyword_matches(lower, kw.lower()):
                return True, kw
        for kw in self.negative_answers:
            if _keyword_matches(lower, kw.lower()):
                return False, kw
        return None, ""

    def _record_outcome(
        self,
        ctx: VerifyContext,
        *,
        ok: bool,
        gate_id: str,
        answer: Optional[str],
        error_lines: list[str],
        summary_tag: str,
        started: float,
        open_issues: bool,
        issue_severity: IssueSeverity,
    ) -> VerifyOutcome:
        trimmed = trim_errors(error_lines, limit=10)
        artifacts_dir = self._gate_doc_dir(gate_id)
        run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=ok,
            errors=list(trimmed),
            artifacts_dir=artifacts_dir,
        )
        if open_issues and not ok:
            self.store.open_issue(
                source="HumanGateVerifier",
                severity=issue_severity,
                summary=trimmed[0] if trimmed else f"human gate {gate_id} did not approve",
                task_id=ctx.task_id,
            )
        elapsed = time.monotonic() - started
        head = f"[human_gate] {summary_tag}  gate={gate_id}  elapsed={elapsed:.1f}s"
        if answer is not None:
            head += f"\nanswer: {answer!r}"
        return VerifyOutcome(
            ok=ok,
            kind=self.KIND,
            verify_run_id=run.id,
            errors=trimmed,
            artifacts_dir=artifacts_dir,
            summary=head,
            elapsed_sec=elapsed,
        )

    def _gate_doc_dir(self, gate_id: str) -> Optional[str]:
        """Path to the markdown evidence file's PARENT dir, for verify_run.artifacts_dir."""
        doc = state_tool._human_gate_doc_path(gate_id)
        return str(doc.parent.resolve())

    def _abort(self, ctx: VerifyContext, reason: str, *, started: float) -> VerifyOutcome:
        run = self.store.record_verify_run(
            task_id=ctx.task_id,
            kind=self.KIND,
            ok=False,
            errors=[reason],
            artifacts_dir=None,
        )
        if ctx.open_issues_on_failure:
            self.store.open_issue(
                source="HumanGateVerifier",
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
            summary=f"[human_gate] CONFIG_ERROR: {reason}",
            elapsed_sec=time.monotonic() - started,
        )
