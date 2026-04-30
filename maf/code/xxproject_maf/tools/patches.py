"""Anchored patching for MAF V2.

Why anchored, not line-numbered, not unified diff?
  - Line numbers drift when an LLM emits N edits to one file and any prior
    edit changes line counts. Unified diff context (3 lines) is fragile too —
    LLMs hallucinate context lines.
  - Anchored patching forces the agent to quote a UNIQUE substring of the
    target file as anchor. If the anchor doesn't appear exactly once, the
    apply layer rejects the whole op and tells the agent to re-emit a more
    specific anchor.
  - Trade-off: agent has to read the file before patching. That's fine here
    because they have ``read_file`` available and supervisors require it.

Three op kinds:
  - ``insert_after``  — insert text immediately after the anchor.
  - ``insert_before`` — insert text immediately before the anchor.
  - ``replace_block`` — replace text from ``anchor_start_text`` (inclusive)
    through ``anchor_end_text`` (inclusive). Both anchors must each appear
    exactly once; the start must come before the end.

All writes go through :func:`tools.files.write_file` so ADR-008 holds.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from .files import PathLike, read_file, write_file


class PatchAnchorError(Exception):
    """Raised when an op's anchor doesn't appear exactly once (or at all)."""


class PatchTargetMissingError(FileNotFoundError):
    """Raised when the patch target file does not exist."""


@dataclass(frozen=True)
class PatchOp:
    """One anchored edit. Build via :func:`insert_after` / etc helpers below."""

    op: str  # "insert_after" / "insert_before" / "replace_block"
    anchor_unique_text: str = ""
    anchor_start_text: str = ""
    anchor_end_text: str = ""
    insert: str = ""
    replacement: str = ""

    def describe(self) -> str:
        """Short human-readable summary for logs / report dumps."""
        if self.op in ("insert_after", "insert_before"):
            anchor = self.anchor_unique_text.strip().splitlines()[0] if self.anchor_unique_text else ""
            anchor = anchor[:60] + ("..." if len(anchor) > 60 else "")
            return f"{self.op} @ {anchor!r}"
        if self.op == "replace_block":
            start = self.anchor_start_text.strip().splitlines()[0] if self.anchor_start_text else ""
            end = self.anchor_end_text.strip().splitlines()[0] if self.anchor_end_text else ""
            start = start[:40] + ("..." if len(start) > 40 else "")
            end = end[:40] + ("..." if len(end) > 40 else "")
            return f"replace_block {start!r} ... {end!r}"
        return f"<unknown op {self.op!r}>"


@dataclass
class FilePatch:
    """A list of patches against a single target file (applied in order)."""

    target: str          # relative path (interpreted under project root by callers)
    ops: list[PatchOp] = field(default_factory=list)


@dataclass(frozen=True)
class ApplyResult:
    """Outcome of applying one or more :class:`FilePatch` rounds."""

    target: Path
    applied: bool
    notes: tuple[str, ...]      # per-op short logs, e.g. "insert_after @ 'AZ_COMPONENT(...)'"


# --- helpers for building ops ---


def insert_after(anchor: str, text: str) -> PatchOp:
    """Build an ``insert_after`` op. ``anchor`` must appear exactly once in the target."""
    return PatchOp(op="insert_after", anchor_unique_text=anchor, insert=text)


def insert_before(anchor: str, text: str) -> PatchOp:
    """Build an ``insert_before`` op."""
    return PatchOp(op="insert_before", anchor_unique_text=anchor, insert=text)


def replace_block(start_anchor: str, end_anchor: str, replacement: str) -> PatchOp:
    """Build a ``replace_block`` op. Both anchors must each appear exactly once."""
    return PatchOp(
        op="replace_block",
        anchor_start_text=start_anchor,
        anchor_end_text=end_anchor,
        replacement=replacement,
    )


# --- core algorithm (no I/O) ---


def apply_ops_to_text(content: str, ops: Sequence[PatchOp]) -> tuple[str, list[str]]:
    """Pure function: apply ``ops`` to ``content`` in order, return (new_content, notes).

    Raises :class:`PatchAnchorError` on any anchor uniqueness / ordering violation.
    Used directly by tests so we don't need a temp file just to verify the
    algorithm; the file-level wrapper :func:`apply_patch_to_file` adds I/O.
    """
    notes: list[str] = []
    text = content
    for index, op in enumerate(ops, start=1):
        if op.op in ("insert_after", "insert_before"):
            text = _apply_insert(text, op, mode=op.op, op_index=index)
            notes.append(f"op #{index}: {op.describe()}")
        elif op.op == "replace_block":
            text = _apply_replace_block(text, op, op_index=index)
            notes.append(f"op #{index}: {op.describe()}")
        else:
            raise PatchAnchorError(f"op #{index}: unknown op kind {op.op!r}")
    return text, notes


def _apply_insert(text: str, op: PatchOp, *, mode: str, op_index: int) -> str:
    anchor = op.anchor_unique_text
    if not anchor:
        raise PatchAnchorError(f"op #{op_index} ({mode}): anchor_unique_text is empty")
    count = text.count(anchor)
    if count == 0:
        raise PatchAnchorError(f"op #{op_index} ({mode}): anchor not found: {anchor!r}")
    if count > 1:
        raise PatchAnchorError(
            f"op #{op_index} ({mode}): anchor matched {count} times, must be unique: {anchor!r}"
        )
    pos = text.index(anchor)
    if mode == "insert_after":
        cut = pos + len(anchor)
        return text[:cut] + op.insert + text[cut:]
    # insert_before
    return text[:pos] + op.insert + text[pos:]


def _apply_replace_block(text: str, op: PatchOp, *, op_index: int) -> str:
    start = op.anchor_start_text
    end = op.anchor_end_text
    if not start or not end:
        raise PatchAnchorError(
            f"op #{op_index} (replace_block): both anchor_start_text and anchor_end_text required"
        )
    if text.count(start) != 1:
        raise PatchAnchorError(
            f"op #{op_index} (replace_block): start anchor matched {text.count(start)} times, "
            f"must be exactly 1: {start!r}"
        )
    if text.count(end) != 1:
        raise PatchAnchorError(
            f"op #{op_index} (replace_block): end anchor matched {text.count(end)} times, "
            f"must be exactly 1: {end!r}"
        )
    s = text.index(start)
    e = text.index(end)
    if e < s:
        raise PatchAnchorError(
            f"op #{op_index} (replace_block): end anchor appears before start anchor in the file"
        )
    return text[:s] + op.replacement + text[e + len(end):]


# --- file I/O wrapper ---


def apply_patch_to_file(target: PathLike, ops: Sequence[PatchOp]) -> ApplyResult:
    """Read the file, apply all ops, write back via ``write_file`` (CRLF + UTF-8).

    Raises:
      - :class:`PatchTargetMissingError` if the file doesn't exist.
      - :class:`PatchAnchorError` on any anchor problem (file is NOT written
        in that case — partial application is never persisted).
    """
    target_path = Path(target)
    if not target_path.exists():
        raise PatchTargetMissingError(f"patch target does not exist: {target_path}")
    if not target_path.is_file():
        raise PatchTargetMissingError(f"patch target is not a regular file: {target_path}")

    original = read_file(target_path)
    new_text, notes = apply_ops_to_text(original, ops)
    if new_text == original:
        return ApplyResult(target=target_path.resolve(), applied=False, notes=tuple(notes + ["(no-op patch)"]))
    write_file(target_path, new_text)
    return ApplyResult(target=target_path.resolve(), applied=True, notes=tuple(notes))


def apply_patches(patches: Sequence[FilePatch]) -> list[ApplyResult]:
    """Apply each :class:`FilePatch` in order; raises on first failure.

    For "best-effort partial apply" semantics, callers should iterate and
    catch per file. We don't paper over partial failures here.
    """
    return [apply_patch_to_file(p.target, p.ops) for p in patches]
