"""Thin agent-facing wrappers around the memory store.

These exist so future agent-framework function-call registration can target a
flat module surface rather than method-on-class. They also write a per-gate
``maf/reports/human_gate/<gate_id>.md`` evidence file so the user can answer
either via CLI or by editing the file (per ADR-004).

Don't put new business rules here — just translation between agent-friendly
inputs and the underlying :class:`ProjectStateStore` calls.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence

from .. import paths as _paths
from ..memory import (
    Feature,
    HumanGate,
    Issue,
    IssueSeverity,
    ProjectStateStore,
    Task,
    TaskState,
    VerifyKind,
    VerifyRun,
)
from .files import write_file


def _store() -> ProjectStateStore:
    """One-shot store handle. Tests patch ``paths.MEMORY_FILE`` to redirect."""
    return ProjectStateStore(_paths.MEMORY_FILE)


# --- read ---


def get_feature_queue() -> list[Feature]:
    """Return all features in the project (any state, any age)."""
    return _store().load().features


def get_open_issues() -> list[Issue]:
    """Return issues whose ``open=True``."""
    return [i for i in _store().load().issues if i.open]


def get_pending_human_gates() -> list[HumanGate]:
    from ..memory.schema import HumanGateState
    return [g for g in _store().load().human_gate_pending if g.state is HumanGateState.PENDING]


# --- write ---


def record_issue(
    source: str,
    severity: str | IssueSeverity,
    summary: str,
    *,
    task_id: Optional[str] = None,
) -> Issue:
    """Open a new issue. ``severity`` accepts the enum or its string value."""
    sev = IssueSeverity(severity) if isinstance(severity, str) else severity
    return _store().open_issue(source, sev, summary, task_id=task_id)


def update_task_state(
    task_id: str,
    new_state: str | TaskState,
    *,
    last_error: Optional[str] = None,
    increment_attempts: bool = False,
) -> Task:
    state = TaskState(new_state) if isinstance(new_state, str) else new_state
    return _store().update_task_state(
        task_id, state, last_error=last_error, increment_attempts=increment_attempts
    )


def record_verify_run(
    task_id: str,
    kind: str | VerifyKind,
    ok: bool,
    *,
    errors: Optional[Sequence[str]] = None,
    artifacts_dir: Optional[str] = None,
) -> VerifyRun:
    k = VerifyKind(kind) if isinstance(kind, str) else kind
    return _store().record_verify_run(
        task_id, k, ok,
        errors=list(errors or []),
        artifacts_dir=artifacts_dir,
    )


def request_human_gate(
    task_id: str,
    question: str,
    *,
    options: Sequence[str] = (),
    evidence_paths: Sequence[str] = (),
    write_evidence_doc: bool = True,
) -> HumanGate:
    """Queue a human-gate question and write a markdown stub for the user.

    The markdown lives at ``maf/reports/human_gate/<gate_id>.md``. Per ADR-004,
    the user can either:
      - run ``maf gate answer <gate_id> "..."`` in CLI, OR
      - edit the markdown file directly under ``## 用户答复`` and run
        ``maf gate sync <gate_id>``.

    Setting ``write_evidence_doc=False`` skips the markdown — useful in tests
    that don't want to touch the reports directory.
    """
    gate = _store().queue_human_gate(
        task_id,
        question,
        options=list(options),
        evidence_paths=list(evidence_paths),
    )
    if write_evidence_doc:
        _write_human_gate_evidence_md(gate)
    return gate


def answer_human_gate(gate_id: str, answer: str) -> HumanGate:
    """Programmatic answer (CLI uses this; doc-edit path goes through ``sync``)."""
    return _store().answer_human_gate(gate_id, answer)


def sync_human_gate_from_doc(gate_id: str) -> HumanGate:
    """Read ``<reports>/human_gate/<gate_id>.md`` and parse the user's answer.

    The doc layout (written by :func:`_write_human_gate_evidence_md`) has a
    ``## 用户答复`` section followed by free-form text. Anything below the
    header up to the next ``##`` (or EOF) becomes the answer. Blank answer =
    no-op (gate stays pending).
    """
    doc_path = _human_gate_doc_path(gate_id)
    if not doc_path.exists():
        raise FileNotFoundError(f"human gate evidence doc not found: {doc_path}")
    text = doc_path.read_text(encoding="utf-8-sig")
    answer = _extract_answer(text)
    if not answer.strip():
        # Re-load existing gate so caller can see it's still pending.
        store = _store()
        for g in store.load().human_gate_pending:
            if g.id == gate_id:
                return g
        raise FileNotFoundError(f"gate not in memory: {gate_id}")
    return _store().answer_human_gate(gate_id, answer.strip())


# --- internals ---


def _human_gate_doc_path(gate_id: str) -> Path:
    return _paths.REPORTS_DIR / "human_gate" / f"{gate_id}.md"


def _write_human_gate_evidence_md(gate: HumanGate) -> None:
    lines: list[str] = []
    lines.append(f"# Human Gate {gate.id}")
    lines.append("")
    lines.append(f"- task_id: `{gate.task_id}`")
    lines.append(f"- created_at: {gate.created_at}")
    lines.append(f"- state: {gate.state.value}")
    lines.append("")
    lines.append("## 问题 (Question)")
    lines.append("")
    lines.append(gate.question.strip() or "(empty)")
    lines.append("")
    if gate.options:
        lines.append("## 备选答复 (Options)")
        lines.append("")
        for opt in gate.options:
            lines.append(f"- {opt}")
        lines.append("")
    if gate.evidence_paths:
        lines.append("## Evidence")
        lines.append("")
        for ep in gate.evidence_paths:
            lines.append(f"- `{ep}`")
        lines.append("")
    lines.append("## 用户答复")
    lines.append("")
    lines.append("> 在此行下方填写你的答复（保留这一空行可被工具识别）。")
    lines.append("> 填好后跑 `maf gate sync <gate_id>` 把答复回写进 memory。")
    lines.append("")
    lines.append("(empty)")
    lines.append("")
    write_file(_human_gate_doc_path(gate.id), "\n".join(lines))


def _extract_answer(doc_text: str) -> str:
    """Pull text under the ``## 用户答复`` heading up to next ``##`` or EOF.

    The default placeholder ``(empty)`` is treated as "no answer yet".
    """
    marker = "## 用户答复"
    idx = doc_text.find(marker)
    if idx < 0:
        return ""
    body = doc_text[idx + len(marker):]
    # Cut at next top-level header.
    next_header = body.find("\n## ")
    if next_header >= 0:
        body = body[:next_header]
    # Strip helper instruction lines (those starting with "> "), which are
    # the runbook hints we wrote ourselves, not the user's answer.
    cleaned: list[str] = []
    for line in body.splitlines():
        if line.lstrip().startswith(">"):
            continue
        cleaned.append(line)
    candidate = "\n".join(cleaned).strip()
    if candidate.lower() in ("(empty)", "(none)", ""):
        return ""
    return candidate
