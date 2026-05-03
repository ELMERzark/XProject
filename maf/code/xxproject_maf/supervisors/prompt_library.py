"""Filesystem-backed prompt library for L3 specialists.

Each ``maf/code/prompts/<role>.md`` file is a system-prompt fragment for
one specialist persona. The filename stem (without the extension) is the
role identifier the FeatureSupervisor's task blueprints use.

This module:
  - :func:`load_prompts`              walks ``prompts_dir``, returns a
                                       ``{role: content}`` dict
  - :func:`build_specialist_registry` instantiates one :class:`LLMSpecialist`
                                       per (role, prompt) pair
  - :func:`build_domain_lead`         the convenience that ties them
                                       together for ``maf run``

V7 added per-role ``max_tokens`` overrides (``DEFAULT_ROLE_MAX_TOKENS``):
test_writer / doc_writer get bigger budgets because their natural output
(unit tests, design docs) hits 4096 cap easily and gets truncated. The
override map is consulted at registry build time — pass
``max_tokens_by_role`` to override or extend.

Files starting with ``_`` or ``.`` are skipped — useful for ``_README.md``
notes that document the directory itself.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from .. import paths as _paths
from ..tools.files import PathLike, read_file
from ..tools.llm import (
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_TEMPERATURE,
)
from .domain_lead import DomainLead
from .llm_specialist import LLMSpecialist


def load_prompts(prompts_dir: Optional[PathLike] = None) -> dict[str, str]:
    """Scan ``prompts_dir`` for ``*.md`` files; return ``{role: prompt_text}``.

    ``prompts_dir`` defaults to :data:`xxproject_maf.paths.PROMPTS_DIR`
    (``maf/code/prompts``). Missing / empty directory returns an empty dict
    rather than raising — callers decide whether that's a configuration
    error or an acceptable "no prompts yet" state.
    """
    target = Path(prompts_dir) if prompts_dir is not None else _paths.PROMPTS_DIR
    if not target.exists() or not target.is_dir():
        return {}
    out: dict[str, str] = {}
    for path in sorted(target.iterdir()):
        if not path.is_file():
            continue
        if path.suffix.lower() != ".md":
            continue
        if path.name.startswith(("_", ".")):
            continue
        role = path.stem
        try:
            text = read_file(path).strip()
        except OSError:
            continue
        if not text:
            continue
        out[role] = text
    return out


# V7: per-role max_tokens overrides. Roles whose natural output is bigger
# than one .h+.cpp pair (tests, design docs) need more headroom than the
# default 4096 or they hit ``finish_reason=length`` and the JSON gets
# truncated. Numbers tuned from the V6 stress smoke (test_writer hit
# 4096 cap × 3 attempts on a 2-component test task).
DEFAULT_ROLE_MAX_TOKENS: dict[str, int] = {
    "test_writer": 8192,
    "doc_writer": 6144,
    "system_designer": 6144,
}


# V9.1: roles whose specialist gets the scene-snapshot injection
# (`inject_scene_snapshot=True`). Today only level_designer benefits —
# its task is "build / arrange entities" which directly references
# scene state. Cpp-writer / test_writer / doc_writer ignore scene
# state regardless, so adding them here would just bloat their prompt.
DEFAULT_SCENE_SNAPSHOT_ROLES: tuple[str, ...] = ("level_designer",)


def build_specialist_registry(
    prompts: dict[str, str],
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    max_tokens_by_role: Optional[dict[str, int]] = None,
    scene_snapshot_roles: Optional[tuple[str, ...]] = None,
    temperature: float = DEFAULT_TEMPERATURE,
    timeout_sec: float = 120.0,
    llm_client: Any = None,
    audit_dir: Optional[Path] = None,
) -> dict[str, LLMSpecialist]:
    """Instantiate one :class:`LLMSpecialist` per role using its prompt body.

    Per-role ``max_tokens`` is looked up via ``max_tokens_by_role`` (caller
    override) → :data:`DEFAULT_ROLE_MAX_TOKENS` → ``max_tokens`` (the global
    default). Pass ``max_tokens_by_role={}`` to disable defaults entirely.

    ``scene_snapshot_roles`` (V9.1) controls which roles read the Editor-
    side scene snapshot at prompt-build time. Defaults to
    :data:`DEFAULT_SCENE_SNAPSHOT_ROLES` (= ``("level_designer",)``).
    Pass ``()`` to disable for all roles.
    """
    role_overrides = (
        max_tokens_by_role
        if max_tokens_by_role is not None
        else DEFAULT_ROLE_MAX_TOKENS
    )
    snapshot_roles = (
        scene_snapshot_roles
        if scene_snapshot_roles is not None
        else DEFAULT_SCENE_SNAPSHOT_ROLES
    )
    return {
        role: LLMSpecialist(
            role=prompt_text,
            model=model,
            max_tokens=role_overrides.get(role, max_tokens),
            temperature=temperature,
            timeout_sec=timeout_sec,
            llm_client=llm_client,
            audit_dir=audit_dir,
            inject_scene_snapshot=(role in snapshot_roles),
        )
        for role, prompt_text in prompts.items()
    }


def build_domain_lead(
    *,
    prompts_dir: Optional[PathLike] = None,
    default_role: str = "generic",
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    max_tokens_by_role: Optional[dict[str, int]] = None,
    scene_snapshot_roles: Optional[tuple[str, ...]] = None,
    temperature: float = DEFAULT_TEMPERATURE,
    timeout_sec: float = 120.0,
    llm_client: Any = None,
    audit_dir: Optional[Path] = None,
) -> DomainLead:
    """Convenience: load prompts + build specialists + wrap in :class:`DomainLead`.

    The returned dispatcher has one specialist per ``.md`` file under
    ``prompts_dir`` (or the default ``maf/code/prompts``). Empty directory
    returns a DomainLead with no registered specialists — useful for tests
    + early bootstrapping; a real ``maf run`` will fail loudly via
    :class:`DomainLead`'s "no specialist for role" refusal path.

    Specialists share the same model / temperature / timeout; ``max_tokens``
    is per-role (V7) via ``max_tokens_by_role`` then
    :data:`DEFAULT_ROLE_MAX_TOKENS`, falling back to the global ``max_tokens``.
    """
    prompts = load_prompts(prompts_dir)
    registry = build_specialist_registry(
        prompts,
        model=model,
        max_tokens=max_tokens,
        max_tokens_by_role=max_tokens_by_role,
        scene_snapshot_roles=scene_snapshot_roles,
        temperature=temperature,
        timeout_sec=timeout_sec,
        llm_client=llm_client,
        audit_dir=audit_dir,
    )
    return DomainLead(specialists=registry, default_role=default_role)
