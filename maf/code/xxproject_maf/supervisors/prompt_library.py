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

We intentionally don't add YAML frontmatter (model / max_tokens / temperature
overrides per role) in γ.5. All specialists in the library share one LLM
config; differentiation is via the prompt body. If per-role parameter knobs
become necessary later, frontmatter is the obvious extension point.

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


def build_specialist_registry(
    prompts: dict[str, str],
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    temperature: float = DEFAULT_TEMPERATURE,
    timeout_sec: float = 120.0,
    llm_client: Any = None,
    audit_dir: Optional[Path] = None,
) -> dict[str, LLMSpecialist]:
    """Instantiate one :class:`LLMSpecialist` per role using its prompt body."""
    return {
        role: LLMSpecialist(
            role=prompt_text,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout_sec=timeout_sec,
            llm_client=llm_client,
            audit_dir=audit_dir,
        )
        for role, prompt_text in prompts.items()
    }


def build_domain_lead(
    *,
    prompts_dir: Optional[PathLike] = None,
    default_role: str = "generic",
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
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

    All specialists share the same LLM config (``model`` / ``max_tokens`` /
    ``temperature``); differentiation lives in their prompt bodies.
    """
    prompts = load_prompts(prompts_dir)
    registry = build_specialist_registry(
        prompts,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        timeout_sec=timeout_sec,
        llm_client=llm_client,
        audit_dir=audit_dir,
    )
    return DomainLead(specialists=registry, default_role=default_role)
