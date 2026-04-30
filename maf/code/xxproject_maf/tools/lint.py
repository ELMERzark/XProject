"""Lightweight linters for MAF V2.

Two linters are exposed:
  - :func:`encoding_sweep` — verify ADR-008 across the maf/ tree (pure Python,
    no external deps). The most useful default lint to wire into Phase β
    verifiers because it cannot fail when the toolchain is missing.
  - :func:`clang_format_check` — wrap clang-format ``--dry-run --Werror`` to
    detect style violations in C++ output. No-op when clang-format is not on
    PATH (returns ``installed=False``); supervisors should treat that as
    ``skipped`` rather than as a verify failure.

We deliberately do not wrap clang-tidy / cppcheck here — those are Phase γ
deepening verifiers, not α toolchain. Keep this module narrowly scoped.
"""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional, Sequence

from .files import (
    PathLike,
    _BOM,
    iter_files,
)


# --- encoding_sweep ---


@dataclass(frozen=True)
class EncodingViolation:
    """One file failing the ADR-008 contract."""

    path: Path
    reason: str   # "BOM" / "bare LF" / "bare CR" / "decode error"


@dataclass(frozen=True)
class EncodingReport:
    """Result of :func:`encoding_sweep`."""

    scanned: int
    violations: tuple[EncodingViolation, ...]

    @property
    def ok(self) -> bool:
        return not self.violations


_DEFAULT_TEXT_SUFFIXES = (
    ".md", ".markdown", ".txt",
    ".py", ".pyi",
    ".bat", ".sh",
    ".env", ".example",
    ".json", ".yaml", ".yml", ".toml",
    ".cmake",
    ".h", ".hpp", ".cpp", ".cc",
    ".lua",
)


def encoding_sweep(
    *,
    root: PathLike,
    suffixes: Iterable[str] = _DEFAULT_TEXT_SUFFIXES,
    skip_files: Iterable[str] = ("KEY.txt",),
) -> EncodingReport:
    """Recursively check every text file under ``root`` for ADR-008 compliance.

    Returns counts + per-file violation reasons. We intentionally separate
    "decode error" from "bare LF / CR" so partial UTF-8 corruption is
    distinguishable from line-ending drift.
    """
    skip = set(skip_files)
    violations: list[EncodingViolation] = []
    scanned = 0
    for path in iter_files(root=root, suffixes=set(suffixes)):
        if path.name in skip:
            continue
        scanned += 1
        data = path.read_bytes()

        if data.startswith(_BOM):
            violations.append(EncodingViolation(path=path, reason="BOM"))
            continue

        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            violations.append(EncodingViolation(path=path, reason="decode error"))
            continue

        n = len(data)
        bare = None
        for i, byte in enumerate(data):
            if byte == 0x0A and (i == 0 or data[i - 1] != 0x0D):
                bare = "bare LF"
                break
            if byte == 0x0D and (i + 1 >= n or data[i + 1] != 0x0A):
                bare = "bare CR"
                break
        if bare:
            violations.append(EncodingViolation(path=path, reason=bare))

    return EncodingReport(scanned=scanned, violations=tuple(violations))


# --- clang_format_check ---


@dataclass(frozen=True)
class ClangFormatResult:
    """Outcome of :func:`clang_format_check`."""

    installed: bool
    ok: bool                     # True if all files passed; False on any violation; True when not installed
    violations: tuple[Path, ...] = field(default_factory=tuple)
    raw_output: str = ""


def clang_format_check(
    files: Sequence[PathLike],
    *,
    style_arg: Optional[str] = None,
    clang_format_exe: Optional[str] = None,
) -> ClangFormatResult:
    """Run ``clang-format --dry-run --Werror`` across ``files``.

    When clang-format is not on PATH, returns ``ClangFormatResult(installed=False, ok=True)``
    — the verifier should treat this as "skipped, not a regression" so missing
    tooling never blocks a pipeline.

    ``style_arg`` is passed as ``--style=<value>``; default ``None`` lets
    clang-format pick up ``.clang-format`` config from the file's directory tree.
    """
    exe = clang_format_exe or shutil.which("clang-format")
    if not exe:
        return ClangFormatResult(installed=False, ok=True, violations=(), raw_output="")
    if not files:
        return ClangFormatResult(installed=True, ok=True, violations=(), raw_output="")

    cmd = [exe, "--dry-run", "--Werror"]
    if style_arg:
        cmd.append(f"--style={style_arg}")
    cmd.extend(str(f) for f in files)
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    raw = (proc.stdout or "") + (proc.stderr or "")

    if proc.returncode == 0:
        return ClangFormatResult(installed=True, ok=True, violations=(), raw_output=raw)

    # On --Werror, any "code should be clang-formatted" line points at the offender.
    violators: list[Path] = []
    for line in raw.splitlines():
        # clang-format diagnostics begin with the file path; rough heuristic:
        # "<path>:<line>:<col>: warning: code should be clang-formatted"
        # We just collect distinct prefixes that look like file paths.
        if ":" in line:
            head = line.split(":", 1)[0]
            p = Path(head)
            if p.exists() and p.is_file() and p not in violators:
                violators.append(p)
    return ClangFormatResult(
        installed=True,
        ok=False,
        violations=tuple(violators),
        raw_output=raw,
    )
