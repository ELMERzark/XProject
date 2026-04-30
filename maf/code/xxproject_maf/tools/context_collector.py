"""Collect cross-task context (existing public API surface) for LLM specialists.

Why this exists:
  V4 smoke #5 surfaced the deepest LLM coordination failure: when
  FeatureSupervisor decomposed "combat system" into 5 tasks, the
  ``engine_integration`` task wrote ``CombatBus.h`` declaring
  ``OnAttackPerformed(attackerId, targetId, attackType)`` and ``OnHit(...)``,
  while the next ``gameplay_programmer`` task wrote ``CombatComponent.cpp``
  calling ``OnAttackPerformed(damage)`` and a non-existent ``OnHitReceived``.
  Each LLM call ran in isolation — neither saw what the other one wrote.

  Prompt-side guidance can't fix this: the LLM literally has no access to
  the EBus header file when it writes the component .cpp. v6 closes the
  loop: before each specialist call, snapshot the *current contents* of
  public API headers under ``Gem/Include/XXProject/*.h`` and inject them
  into the system context.

Scope (intentionally narrow for v6):
  - ``Gem/Include/XXProject/`` only — that's the public surface of the
    Gem; other components reach in via these headers, never via
    ``Gem/Source/``. Keeping scope small bounds token cost.
  - ``.h`` / ``.hpp`` only — implementations live in .cpp and don't get
    referenced by callers.
  - Soft size cap (``MAX_SNAPSHOT_BYTES``) so a runaway-large header
    doesn't blow the LLM context window. Beyond cap, file *names* are
    listed but contents trimmed.

Not handled here (intentional):
  - ``Gem/Source/`` snapshots — out of scope; cross-Component direct
    calls are anti-pattern (always go through EBus). Skipping cuts noise.
  - Component descriptors registered in ``XXProjectModule.cpp`` —
    different concern (registration tracking), not API discovery.
  - Per-task relevance filtering — a task that doesn't touch CombatBus
    still gets it in context. Cheap insurance vs. wrong-prompt risk.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from .files import PathLike, read_file


# Where the public API surface lives. Anything outside here is implementation
# detail; LLM specialists shouldn't need to call into it directly.
_PUBLIC_API_DIR = "Gem/Include/XXProject"

_PUBLIC_API_EXTS: tuple[str, ...] = (".h", ".hpp")

# Soft cap on the total snapshot. ~24 KB ≈ ~6K tokens — safe inside our
# default 4K-out / 8K-in budget once role + task description take their
# share. If exceeded, we list filenames but trim contents.
MAX_SNAPSHOT_BYTES: int = 24_000


def _iter_public_api_files(project_root: Path) -> list[Path]:
    """Return public API headers, sorted by relative path for determinism."""
    api_dir = project_root / _PUBLIC_API_DIR
    if not api_dir.is_dir():
        return []
    files: list[Path] = []
    for path in api_dir.rglob("*"):
        if path.suffix.lower() in _PUBLIC_API_EXTS and path.is_file():
            files.append(path)
    files.sort(key=lambda p: str(p.relative_to(project_root)).replace("\\", "/"))
    return files


def collect_public_api_context(
    project_root: PathLike,
    *,
    max_bytes: int = MAX_SNAPSHOT_BYTES,
) -> str:
    """Snapshot all public API headers into a single formatted string.

    Output shape:

        ### Existing public API headers
        These are the *current* signatures other tasks already committed.
        Call into them by name and signature exactly as written — do not
        invent new methods or rename existing ones.

        --- Gem/Include/XXProject/CombatBus.h ---
        <file contents>

        --- Gem/Include/XXProject/StaminaBus.h ---
        <file contents>

    Returns ``""`` when the public API directory is missing or empty.
    Beyond ``max_bytes``, individual files past the cap are listed by
    path but their contents replaced with ``[trimmed: NN bytes]``.
    """
    root = Path(project_root)
    files = _iter_public_api_files(root)
    if not files:
        return ""

    lines: list[str] = [
        "### Existing public API headers",
        "These are the *current* signatures other tasks already committed.",
        "Call into them by name and signature exactly as written — do not",
        "invent new methods or rename existing ones.",
        "",
    ]
    used = sum(len(s) + 1 for s in lines)  # rough running byte count
    for path in files:
        rel = str(path.relative_to(root)).replace("\\", "/")
        header = f"--- {rel} ---"
        try:
            content = read_file(path)
        except (OSError, UnicodeDecodeError):
            content = "[unreadable]"

        block_size = len(header) + 2 + len(content) + 2
        if used + block_size > max_bytes:
            # Past cap: list the file but trim its body so the LLM at least
            # knows the file exists.
            lines.append(header)
            lines.append(f"[trimmed: {len(content)} bytes — file is over snapshot cap]")
            lines.append("")
            used += len(header) + len(lines[-2]) + 2
            continue
        lines.append(header)
        lines.append(content)
        lines.append("")
        used += block_size
    return "\n".join(lines).rstrip() + "\n"


def list_public_api_files(project_root: PathLike) -> list[str]:
    """Just the relative paths of public API headers (no contents).

    Useful for ``LLMSpecialist`` audit / debug logs that want to record
    *what* was injected into the prompt without bloating the audit file.
    """
    root = Path(project_root)
    return [
        str(p.relative_to(root)).replace("\\", "/")
        for p in _iter_public_api_files(root)
    ]
