"""L4 Verifier layer for MAF V2.

Verifiers run after a specialist applies a spec and report whether the work
landed cleanly. There are five planned implementations (see V2_overview.md
section 4):
  - BuildVerifier         deterministic   (cmake)
  - TestVerifier          deterministic   (pytest)
  - EditorBootVerifier    deterministic   (Editor headless --server)
  - DesignConsistency     LLM             (compare design.md vs code)
  - HumanGate             human           (queues a question, waits)

Beta is complete with five verifiers:
  - BuildVerifier               (β.1, deterministic)
  - TestVerifier                (β.1, deterministic)
  - EditorBootVerifier          (β.2, deterministic)
  - DesignConsistencyVerifier   (β.3, LLM)
  - HumanGateVerifier           (β.4, blocks on user answer)

All share :class:`Verifier` / :class:`VerifyContext` / :class:`VerifyOutcome`
from :mod:`.base` so verifiers present a uniform call signature for the
future supervisor (Phase γ).
"""
from __future__ import annotations

from .base import Verifier, VerifyContext, VerifyOutcome
from .build_verifier import BuildVerifier
from .design_consistency_verifier import DesignConsistencyVerifier
from .editor_boot_verifier import EditorBootVerifier
from .human_gate_verifier import HumanGateVerifier
from .scene_verifier import SceneVerifier
from .test_verifier import TestVerifier

__all__ = [
    "BuildVerifier",
    "DesignConsistencyVerifier",
    "EditorBootVerifier",
    "HumanGateVerifier",
    "SceneVerifier",
    "TestVerifier",
    "Verifier",
    "VerifyContext",
    "VerifyOutcome",
]
