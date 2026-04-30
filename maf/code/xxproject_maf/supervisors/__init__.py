"""L0..L3 supervisor / specialist surface for MAF V2.

Phase γ.1 ships only the control-flow skeleton:
  - :class:`Specialist` / :class:`FakeSpecialist`   produce specs (no LLM yet)
  - :class:`ApplyLayer` / :class:`GitApplyLayer`    land specs on disk + commit
  - :class:`TaskController`                         single-task state machine
  - :class:`MainLoop`                               feature queue iterator

The real LLM-driven specialists (per the L2 DomainLead → L3 specialist tree)
land in γ.2-γ.5 by subclassing :class:`Specialist`. The control flow here
is verifier-aware but specialist-agnostic, so we can validate the state
machine end-to-end with FakeSpecialist before touching any model.
"""
from __future__ import annotations

from .apply import ApplyLayer, ApplyResult, FakeApplyLayer, GitApplyLayer, SpecFile
from .domain_lead import DomainLead
from .feature_supervisor import DecomposeResult, FeatureSupervisor, TaskBlueprint
from .llm_specialist import LLMSpecialist
from .main_loop import MainLoop, MainLoopSummary
from .prompt_library import build_domain_lead, build_specialist_registry, load_prompts
from .specialist import (
    AttemptContext,
    AttemptOutcome,
    FakeSpecialist,
    Specialist,
    SpecialistResult,
)
from .task_controller import TaskController, TaskExecutionResult

__all__ = [
    "ApplyLayer",
    "ApplyResult",
    "AttemptContext",
    "AttemptOutcome",
    "DecomposeResult",
    "DomainLead",
    "FakeApplyLayer",
    "FakeSpecialist",
    "FeatureSupervisor",
    "GitApplyLayer",
    "LLMSpecialist",
    "MainLoop",
    "MainLoopSummary",
    "SpecFile",
    "Specialist",
    "SpecialistResult",
    "TaskBlueprint",
    "TaskController",
    "TaskExecutionResult",
    "build_domain_lead",
    "build_specialist_registry",
    "load_prompts",
]
