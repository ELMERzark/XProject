"""Maintain ``Gem/xxproject_files.cmake`` so newly written .h/.cpp actually compile.

Background:
  V1 / smoke #4 hit a sneaky gap: ``BuildVerifier`` reports PASS even when
  the LLM specialist wrote new ``Gem/Source/<Module>/X.{h,cpp}``, because
  cmake's ``set(FILES ...)`` block in ``xxproject_files.cmake`` doesn't
  list those files — cmake therefore never compiles them. ``PASS`` becomes
  meaningless.

  This module closes that gap. After ``GitApplyLayer.apply`` writes a spec's
  files, it calls :func:`add_paths_to_cmake_list` to insert relative paths
  (``Source/Stats/StaminaComponent.h``) into the cmake block. Next ``cmake
  --build`` actually attempts to compile them — verifier becomes truthful.

Scope:
  Only handles ``Gem/Source/...`` and ``Gem/Include/...`` paths (those are
  what xxproject_files.cmake lists). Other paths (design docs under maf/,
  Lua under Assets/, Python tests under Gem/PythonTests/) don't belong in
  this cmake file and are silently skipped.

Not handled here (intentional, future work):
  - Registering AZ_COMPONENT descriptors in ``XXProjectModule.cpp``. That's
    a different file edit with anchor risk; let a future EngineIntegrationAgent
    own it. Auto-cmake fixes the "not compiled at all" failure mode; the
    "compiled but not reflected to Editor" failure mode is V1's old hole and
    needs more care than line-insertion.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from .files import PathLike, read_file, write_file


# How a relative path inside the cmake list should look. We normalize to
# forward slashes so the file stays portable; cmake is fine with either on
# Windows but mixing them looks bad in diffs.
_CMAKE_PATH_RE = re.compile(r"^(Source|Include)/")


# The set(FILES ...) block we own. We deliberately match ONLY the canonical
# top-level ``set(FILES`` (column-0, no leading whitespace) so we don't
# accidentally splice into a different cmake function with similar shape.
_FILES_BLOCK_RE = re.compile(
    r"(?P<head>^set\(FILES\s*\n)"
    r"(?P<body>(?:[^)]*?))"
    r"(?P<tail>^\)\s*\n?)",
    re.MULTILINE | re.DOTALL,
)


def _normalize_to_cmake_relpath(spec_path: str) -> str | None:
    """Translate a spec ``relative_path`` to the form xxproject_files.cmake uses.

    Spec paths look like ``Gem/Source/Stats/StaminaComponent.h`` (relative to
    project root). The cmake list uses ``Source/Stats/StaminaComponent.h``
    (relative to the Gem directory). We strip the leading ``Gem/``.

    Returns ``None`` for paths that don't belong in this cmake list, e.g.
    ``maf/design/...``, ``Assets/Scripts/...``, top-level ``Gem/CMakeLists.txt``.
    Callers should treat None as "skip silently".
    """
    norm = spec_path.replace("\\", "/").lstrip("./")
    if not norm.startswith("Gem/"):
        return None
    relative = norm[len("Gem/"):]
    if not _CMAKE_PATH_RE.match(relative):
        return None
    # Don't ever try to re-add the cmake file itself or top-level CMakeLists.
    if relative.endswith("CMakeLists.txt"):
        return None
    return relative


def parse_cmake_file_list(cmake_path: PathLike) -> list[str]:
    """Return the current ``set(FILES ...)`` entries, in source order.

    Empty list if the file or block is missing — callers should treat that
    as "nothing in scope yet".
    """
    p = Path(cmake_path)
    if not p.exists():
        return []
    text = read_file(p)
    m = _FILES_BLOCK_RE.search(text)
    if not m:
        return []
    body = m.group("body")
    out: list[str] = []
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line)
    return out


def add_paths_to_cmake_list(
    cmake_path: PathLike,
    new_paths: Iterable[str],
) -> tuple[bool, list[str]]:
    """Insert ``new_paths`` into the cmake ``set(FILES ...)`` block.

    Behavior:
      - Spec-style paths (``Gem/Source/...`` / ``Gem/Include/...``) get
        normalized to cmake-style (``Source/...`` / ``Include/...``).
      - Out-of-scope paths (design docs, scripts, etc) are silently skipped.
      - Already-listed entries are deduped.
      - Final list is sorted alphabetically — this matches the existing
        repository convention and keeps diffs minimal across runs.

    Returns ``(changed, added_relpaths)``:
      - ``changed`` — True if the file was rewritten (something was added)
      - ``added_relpaths`` — the cmake-style paths that were actually inserted
        (callers can show these in audit / commit messages)
    """
    p = Path(cmake_path)
    if not p.exists():
        return False, []

    text = read_file(p)
    m = _FILES_BLOCK_RE.search(text)
    if not m:
        return False, []

    existing = set()
    for line in m.group("body").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            existing.add(s)

    additions: list[str] = []
    for spec_path in new_paths:
        normalized = _normalize_to_cmake_relpath(spec_path)
        if normalized is None:
            continue
        if normalized in existing or normalized in additions:
            continue
        additions.append(normalized)

    if not additions:
        return False, []

    merged = sorted(existing | set(additions))
    new_body = "\n".join(f"    {entry}" for entry in merged) + "\n"
    new_text = text[: m.start("body")] + new_body + text[m.end("body"):]
    write_file(p, new_text)
    return True, additions
