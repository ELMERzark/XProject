"""Detect + dedupe ``AZ_COMPONENT`` / ``AZ_RTTI`` UUID collisions before files
land on disk.

Why this exists:
  V4 smoke #5 surfaced LLM specialists reusing the same hex UUID across
  multiple Components / EBus interfaces. Compile may pass but O3DE's
  reflection / runtime registers types by UUID — collisions silently
  break component instantiation.

  Prompt-side guidance (gameplay_programmer.md / engine_integration.md)
  reminds the LLM to pick unique UUIDs, but we can't *guarantee* that
  from a stochastic model. This module is the structural backstop:
  ``GitApplyLayer.apply`` calls into it before ``write_file`` so any
  collision (with already-on-disk Gem files OR with another file in
  the same batch) is rewritten with a fresh ``uuid.uuid4()``.

  Same shape as ``tools/cmake_files.py``: keep LLM artifacts honest
  without rewriting the LLM itself.

Scope (intentionally narrow):
  - Only the inline-string form ``AZ_COMPONENT(Name, "{...}")`` and
    ``AZ_RTTI(Name, "{...}")``. The TypeId-constant form
    ``AZ_RTTI(Name, FooTypeId)`` already deduplicates at the constant
    declaration; we don't touch it.
  - Only files under ``Gem/Source/`` and ``Gem/Include/`` are scanned
    for already-known UUIDs. External engine code is out of reach.
  - LLM-given UUIDs are kept verbatim when they don't collide — this
    minimizes diff churn against the model's intent.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Iterable

from .files import PathLike, read_file


# Match either ``AZ_COMPONENT(Name, "{<uuid>}")`` or ``AZ_RTTI(Name, "{<uuid>}")``.
# We require the canonical 8-4-4-4-12 hex shape so we don't accidentally rewrite
# something that wasn't meant to be a UUID literal.
_UUID_DECL_RE = re.compile(
    r'(AZ_COMPONENT|AZ_RTTI)\s*\(\s*\w+\s*,\s*'
    r'"\{(?P<uuid>[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-'
    r'[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})\}"\s*\)'
)

_SCAN_DIRS: tuple[str, ...] = ("Gem/Source", "Gem/Include")
_SCAN_EXTS: tuple[str, ...] = (".h", ".hpp", ".cpp", ".cxx")


def _fresh_uuid() -> str:
    """Canonical uppercase UUID4, no surrounding braces."""
    return str(uuid.uuid4()).upper()


def scan_project_uuids(project_root: PathLike) -> set[str]:
    """Return all ``AZ_COMPONENT`` / ``AZ_RTTI`` UUIDs already living under
    ``Gem/Source`` and ``Gem/Include`` (uppercase, no braces).

    Missing directories are silently skipped — a brand-new gem checkout
    can have an empty Source/ before the first feature lands.
    """
    root = Path(project_root)
    found: set[str] = set()
    for sub in _SCAN_DIRS:
        d = root / sub
        if not d.is_dir():
            continue
        for path in d.rglob("*"):
            if path.suffix.lower() not in _SCAN_EXTS or not path.is_file():
                continue
            try:
                text = read_file(path)
            except (OSError, UnicodeDecodeError):
                # Binary file masquerading as .cpp, or non-UTF-8 bytes — skip,
                # we can't responsibly parse UUID literals out of garbage.
                continue
            for m in _UUID_DECL_RE.finditer(text):
                found.add(m.group("uuid").upper())
    return found


def dedupe_uuids_in_files(
    files: Iterable[tuple[str, str]],
    known: set[str],
) -> tuple[list[tuple[str, str]], list[tuple[str, str, str]]]:
    """Rewrite UUID collisions in incoming ``(rel_path, content)`` tuples.

    Each ``AZ_COMPONENT`` / ``AZ_RTTI`` declaration is matched and its UUID
    compared (case-insensitive) against ``known``:
      - Not in ``known`` → keep verbatim; add UUID to ``known``.
      - In ``known``     → generate a fresh ``uuid4``, swap it in, add the
        fresh UUID to ``known``. Old/new pair recorded in the remap log.

    ``known`` is **mutated as we go**. That way within a single batch the
    second file's UUID can never re-collide against one we just allocated
    from the first file.

    Returns ``(rewritten_files, remaps)`` where remaps is a list of
    ``(rel_path, old_uuid, new_uuid)`` triples for audit / commit msg /
    log emission.
    """
    out: list[tuple[str, str]] = []
    remaps: list[tuple[str, str, str]] = []
    for rel_path, content in files:
        local_remaps: list[tuple[str, str]] = []

        def repl(m: re.Match) -> str:
            uuid_orig = m.group("uuid")
            uuid_upper = uuid_orig.upper()
            if uuid_upper in known:
                # Vanishingly unlikely re-collision but be defensive.
                while True:
                    fresh = _fresh_uuid()
                    if fresh not in known:
                        break
                known.add(fresh)
                local_remaps.append((uuid_upper, fresh))
                # Surrounding macro text stays exactly as the LLM wrote it;
                # only the UUID literal changes.
                return m.group(0).replace(uuid_orig, fresh)
            known.add(uuid_upper)
            return m.group(0)

        new_content = _UUID_DECL_RE.sub(repl, content)
        out.append((rel_path, new_content))
        remaps.extend((rel_path, old, new) for old, new in local_remaps)
    return out, remaps
