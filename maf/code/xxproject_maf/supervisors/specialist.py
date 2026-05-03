"""Specialist contract: produce a SpecialistResult for one (task, attempt) pair.

A Specialist is the agent that actually writes code (or design docs / tests
/ etc). γ.1 only needs the abstract surface plus a scriptable fake; the
real LLM-driven specialists arrive in γ.2-γ.5 by subclassing
:class:`Specialist`.

Why not collapse this into a function? Because real specialists carry state
(a model client, a prompt template, a knowledge of which agent role they
embody) and they may evolve to maintain memory across calls. An ABC keeps
the door open without making the simple cases verbose.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, Sequence

from ..verifiers import VerifyOutcome


# --- inputs ---


@dataclass(frozen=True)
class AttemptContext:
    """Everything a specialist needs to produce a single attempt's spec.

    Kept narrow on purpose — specialists shouldn't reach into memory
    directly during γ.1; they get told what they need via this struct.
    Future LLM specialists can grow the struct (e.g. add design doc paths
    or covered modules), but Phase γ.1 keeps it minimal.
    """

    task_id: str
    task_title: str
    task_description: str
    attempt: int                     # 1-based; first call is attempt=1
    max_attempts: int
    prior_errors: tuple[str, ...] = ()    # error summaries from the previous attempt
    prior_outcomes: tuple[VerifyOutcome, ...] = ()  # verifier outputs from prev attempt
    feature_id: str = ""
    feature_text: str = ""
    # Free-form role hint set by FeatureSupervisor decomposition. DomainLead
    # uses this to dispatch to a per-role specialist instance. Default empty
    # string makes pre-γ.4 callers / tests construct the dataclass unchanged.
    specialist_role: str = ""
    # Snapshot of the current public API surface (Gem/Include/XXProject/*.h
    # contents) at the moment this attempt starts. Populated by TaskController
    # via ``tools.context_collector.collect_public_api_context``; LLM
    # specialists splice it into the user prompt so a task that calls into
    # another task's freshly-written EBus can see the actual signatures
    # instead of guessing. Empty string when no public API exists yet, or
    # when a non-LLM specialist (no LLM call) doesn't need it.
    public_api_snapshot: str = ""


# --- outputs ---


@dataclass(frozen=True)
class SpecialistResult:
    """What one specialist call produces.

    ``files`` is a sequence of (relative_path, content) pairs. Content is
    written verbatim — UTF-8 + CRLF normalization happens at apply time.

    ``summary`` is a one-liner used as the auto-commit message body.
    Specialists should keep it under ~80 chars so commit log stays readable.

    ``ok`` lets a specialist short-circuit before any verifier runs (e.g.
    "design doc says this is just a stub task, no code needed"). When
    ``ok=False``, the controller skips apply + verify and records the
    failure as the attempt outcome. Real LLM specialists will use this
    when they refuse to produce a spec.
    """

    files: tuple[tuple[str, str], ...] = ()
    summary: str = ""
    ok: bool = True
    refusal_reason: str = ""
    # V8-hybrid: scene-construction batch for level_designer-style specialists.
    # Each entry is ``{"tool": str, "args": dict}``. When present, apply layer
    # routes through the file-queue path (write spec / poll Editor pump for
    # result) instead of the source-file write path. Mutually exclusive in
    # practice — a task either edits source OR mutates Editor scene.
    mcp_batch: tuple[dict, ...] = ()

    @property
    def file_count(self) -> int:
        return len(self.files)


@dataclass(frozen=True)
class AttemptOutcome:
    """One attempt's full record — specialist + apply + verifier results.

    Stored in :class:`TaskExecutionResult.attempts` so callers can inspect
    each round's individual contribution to a task's life.
    """

    attempt: int
    specialist_summary: str
    files_written: tuple[str, ...]
    commit_sha: Optional[str]
    verify_outcomes: tuple[VerifyOutcome, ...]
    ok: bool
    failure_stage: str = ""    # "specialist" / "apply" / "deterministic" / "design" / "human_gate"
    failure_summary: str = ""


# --- specialist ABC ---


class Specialist(ABC):
    """Abstract specialist. Subclasses implement :meth:`produce_spec`."""

    @abstractmethod
    def produce_spec(self, ctx: AttemptContext) -> SpecialistResult:
        """Return a fresh :class:`SpecialistResult` for this attempt.

        Implementations must be deterministic w.r.t. ``ctx`` for testing
        purposes — i.e. identical context should produce identical output
        (modulo LLM nondeterminism, which we'll handle separately in γ.2+).
        """
        raise NotImplementedError


# --- scriptable fake for tests ---


class FakeSpecialist(Specialist):
    """A specialist that returns canned :class:`SpecialistResult` objects.

    Useful for testing the controller's state machine end-to-end without
    pulling in an LLM. Construct with a list of results; the Nth call to
    :meth:`produce_spec` returns ``scripted[N-1]``. Calls beyond the script
    raise ``IndexError`` so tests fail loudly on unexpected attempts.

    Tests can also inspect :attr:`history` to verify what context the
    controller actually fed in.
    """

    def __init__(
        self,
        scripted: Sequence[SpecialistResult],
        *,
        on_extra_call: str = "raise",   # "raise" / "repeat_last"
    ) -> None:
        self._scripted = list(scripted)
        self.history: list[AttemptContext] = []
        self._on_extra = on_extra_call

    def produce_spec(self, ctx: AttemptContext) -> SpecialistResult:
        self.history.append(ctx)
        idx = len(self.history) - 1
        if idx < len(self._scripted):
            return self._scripted[idx]
        if self._on_extra == "repeat_last" and self._scripted:
            return self._scripted[-1]
        raise IndexError(
            f"FakeSpecialist out of scripted results (call #{len(self.history)}, "
            f"have {len(self._scripted)})"
        )
