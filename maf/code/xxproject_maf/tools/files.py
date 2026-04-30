"""File I/O primitives for MAF V2.

ADR-008 enforced here: every write goes through ``write_file`` / ``write_json``,
which guarantees UTF-8 (no BOM) + CRLF on disk regardless of the input
content's newline conventions or the host OS's default newline.

Read / glob / list / grep utilities are also here. Anchored patching lives in
``patches.py`` because it's complex enough to deserve its own surface; git
operations are in ``git.py``.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator, Union

PathLike = Union[str, Path]

_BOM = b"\xef\xbb\xbf"


def _normalize_to_crlf(text: str) -> str:
    """Collapse any newline convention to LF, then expand to CRLF.

    Order matters: doing ``"\\r\\n" -> "\\n"`` first prevents the second
    pass from doubling existing CRLFs into ``\\r\\r\\n``.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")


def write_file(path: PathLike, content: str, *, make_parents: bool = True) -> Path:
    """Write ``content`` to ``path`` as UTF-8 (no BOM) + CRLF, atomically.

    Atomicity: write to a sibling ``.tmp.<pid>`` then ``os.replace`` onto
    the final path. This avoids torn writes if another process reads
    halfway through.

    Returns the resolved final path.
    """
    target = Path(path)
    if make_parents:
        target.parent.mkdir(parents=True, exist_ok=True)

    body = _normalize_to_crlf(content).encode("utf-8")  # bytes mode bypasses platform newline conversion
    if body.startswith(_BOM):
        body = body[len(_BOM):]  # belt-and-braces — never write BOM

    # Atomic replace via tempfile in the same directory (must be same filesystem).
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".tmp",
        dir=str(target.parent),
    )
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(body)
        os.replace(tmp_name, target)
    except Exception:
        # Best-effort cleanup of the orphan tmp file on failure.
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return target.resolve()


def write_json(path: PathLike, data: Any, *, indent: int = 2) -> Path:
    """Serialize ``data`` to JSON and write via :func:`write_file`.

    ``ensure_ascii=False`` so non-ASCII strings (e.g. Chinese task titles) survive
    round-trip. Trailing newline is appended for POSIX-style file termination.
    """
    text = json.dumps(data, ensure_ascii=False, indent=indent, sort_keys=False) + "\n"
    return write_file(path, text)


def assert_utf8_crlf_no_bom(path: PathLike) -> None:
    """Raise ``AssertionError`` if ``path`` violates the ADR-008 contract.

    Used by tests + the periodic verify_encoding sweep.
    """
    data = Path(path).read_bytes()
    assert not data.startswith(_BOM), f"{path}: starts with UTF-8 BOM"
    n = len(data)
    for i, byte in enumerate(data):
        if byte == 0x0A:  # LF
            assert i > 0 and data[i - 1] == 0x0D, f"{path}: bare LF at offset {i}"
        if byte == 0x0D:  # CR
            assert i + 1 < n and data[i + 1] == 0x0A, f"{path}: bare CR at offset {i}"
    # Sanity decode — pure UTF-8 should round-trip.
    data.decode("utf-8")


# --- read ---


def read_file(path: PathLike, *, encoding: str = "utf-8") -> str:
    """Read ``path`` as text. UTF-8-sig encoding strips a leading BOM if present.

    We don't enforce CRLF on read — we want callers to see whatever the file
    actually contains. ``write_file`` is what enforces ADR-008, not this.
    """
    target = Path(path)
    # utf-8-sig transparently strips a BOM if one was somehow saved by another tool.
    real_encoding = "utf-8-sig" if encoding == "utf-8" else encoding
    return target.read_text(encoding=real_encoding)


# --- glob / list ---


_DEFAULT_IGNORE_DIRS = frozenset({
    ".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "node_modules", ".venv", "venv", "build", "Cache", "user", "Logs",
})


def glob_files(
    pattern: str,
    *,
    root: PathLike = ".",
    files_only: bool = True,
    ignore_dirs: Iterable[str] = _DEFAULT_IGNORE_DIRS,
) -> list[Path]:
    """Glob with sane defaults.

    ``pattern`` accepts standard glob syntax including ``**`` for recursion
    (e.g. ``"**/*.py"``). Returns absolute, sorted paths. Skips noisy
    directories by default; pass ``ignore_dirs=()`` to disable.
    """
    root_path = Path(root).resolve()
    ignored = set(ignore_dirs)
    results: list[Path] = []
    for p in root_path.glob(pattern):
        if any(part in ignored for part in p.parts):
            continue
        if files_only and not p.is_file():
            continue
        results.append(p)
    results.sort()
    return results


@dataclass(frozen=True)
class DirEntry:
    """One entry from :func:`list_dir`."""

    name: str
    path: Path
    is_dir: bool
    is_file: bool
    size_bytes: int  # 0 for directories
    mtime: float


def list_dir(path: PathLike) -> list[DirEntry]:
    """Non-recursive directory listing, sorted by name. Hidden entries included."""
    root = Path(path)
    if not root.is_dir():
        raise NotADirectoryError(f"not a directory: {root}")
    entries: list[DirEntry] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        try:
            stat = child.stat()
        except OSError:
            continue  # broken symlink etc.
        is_dir = child.is_dir()
        entries.append(DirEntry(
            name=child.name,
            path=child.resolve(),
            is_dir=is_dir,
            is_file=child.is_file(),
            size_bytes=0 if is_dir else stat.st_size,
            mtime=stat.st_mtime,
        ))
    return entries


# --- grep ---


@dataclass(frozen=True)
class GrepHit:
    """One regex match from :func:`grep_files`."""

    path: Path
    line_no: int       # 1-based
    line: str          # full matching line, no trailing newline
    match_text: str    # the actual ``re.match.group(0)``


def grep_files(
    pattern: str,
    *,
    glob: str = "**/*",
    root: PathLike = ".",
    flags: int = 0,
    max_hits: int | None = None,
    text_only: bool = True,
    ignore_dirs: Iterable[str] = _DEFAULT_IGNORE_DIRS,
) -> list[GrepHit]:
    """Regex grep across files matching ``glob`` under ``root``.

    Returns a flat list of :class:`GrepHit`. ``flags`` is forwarded to
    ``re.compile`` (e.g. ``re.IGNORECASE``). Set ``text_only=False`` to
    include binary files (will skip lines that fail UTF-8 decode); default
    True is the safe choice for source trees.
    """
    compiled = re.compile(pattern, flags)
    out: list[GrepHit] = []
    candidates = glob_files(glob, root=root, files_only=True, ignore_dirs=ignore_dirs)
    for fp in candidates:
        try:
            content = fp.read_bytes()
        except OSError:
            continue
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            if text_only:
                continue
            text = content.decode("utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), start=1):
            m = compiled.search(line)
            if m:
                out.append(GrepHit(path=fp, line_no=line_no, line=line, match_text=m.group(0)))
                if max_hits is not None and len(out) >= max_hits:
                    return out
    return out


def iter_files(
    *,
    root: PathLike = ".",
    suffixes: Iterable[str] | None = None,
    ignore_dirs: Iterable[str] = _DEFAULT_IGNORE_DIRS,
) -> Iterator[Path]:
    """Stream files under ``root``, optionally filtered by extension.

    Lower-level helper used by other tools (the encoding sweep, lint, etc.).
    Yields in deterministic sorted order.
    """
    root_path = Path(root).resolve()
    ignored = set(ignore_dirs)
    suffix_set = {s.lower() for s in suffixes} if suffixes is not None else None
    for p in sorted(root_path.rglob("*")):
        if not p.is_file():
            continue
        if any(part in ignored for part in p.parts):
            continue
        if suffix_set is not None and p.suffix.lower() not in suffix_set:
            continue
        yield p


def matches_any_glob(path: PathLike, patterns: Iterable[str]) -> bool:
    """True if ``path`` matches any of the fnmatch ``patterns``."""
    s = str(path).replace("\\", "/")
    return any(fnmatch.fnmatch(s, pat) for pat in patterns)
