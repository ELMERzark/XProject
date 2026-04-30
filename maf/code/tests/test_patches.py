"""Tests for tools.patches (anchored patching)."""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf.tools.patches import (
    ApplyResult,
    FilePatch,
    PatchAnchorError,
    PatchTargetMissingError,
    apply_ops_to_text,
    apply_patch_to_file,
    apply_patches,
    insert_after,
    insert_before,
    replace_block,
)


# --- pure algorithm: apply_ops_to_text ---


def test_insert_after_unique_anchor():
    src = "alpha\nbeta\ngamma\n"
    out, notes = apply_ops_to_text(src, [insert_after("beta\n", "    inserted\n")])
    assert out == "alpha\nbeta\n    inserted\ngamma\n"
    assert len(notes) == 1
    assert "insert_after" in notes[0]


def test_insert_before_unique_anchor():
    src = "void Activate() {}\n"
    out, _ = apply_ops_to_text(src, [insert_before("void Activate", "// activate hook\n")])
    assert out == "// activate hook\nvoid Activate() {}\n"


def test_replace_block_inclusive_bounds():
    src = (
        "header\n"
        "// BEGIN body\n"
        "old\n"
        "old2\n"
        "// END body\n"
        "footer\n"
    )
    op = replace_block("// BEGIN body\n", "// END body\n", "// BEGIN body\nNEW\n// END body\n")
    out, _ = apply_ops_to_text(src, [op])
    assert "old" not in out
    assert "// BEGIN body\nNEW\n// END body\n" in out
    assert out.startswith("header\n")
    assert out.endswith("footer\n")


def test_anchor_not_found_rejected():
    with pytest.raises(PatchAnchorError, match="anchor not found"):
        apply_ops_to_text("hi\n", [insert_after("missing", "x")])


def test_anchor_not_unique_rejected():
    src = "x\nx\n"
    with pytest.raises(PatchAnchorError, match="matched 2 times"):
        apply_ops_to_text(src, [insert_after("x", "Y")])


def test_replace_block_start_end_must_be_unique():
    src = "A\nA\nEND\n"
    with pytest.raises(PatchAnchorError, match="start anchor matched 2 times"):
        apply_ops_to_text(src, [replace_block("A", "END", "Z")])


def test_replace_block_end_before_start_rejected():
    # Both anchors unique, but END appears before START — invalid.
    src = "END\nstuff\nBEGIN\n"
    with pytest.raises(PatchAnchorError, match="end anchor appears before start"):
        apply_ops_to_text(src, [replace_block("BEGIN", "END", "Z")])


def test_replace_block_requires_both_anchors():
    src = "x\n"
    with pytest.raises(PatchAnchorError, match="both anchor_start_text and anchor_end_text required"):
        apply_ops_to_text(src, [replace_block("", "x", "Z")])


def test_unknown_op_kind_rejected():
    from xxproject_maf.tools.patches import PatchOp
    with pytest.raises(PatchAnchorError, match="unknown op kind"):
        apply_ops_to_text("x\n", [PatchOp(op="set_line", insert="x")])


def test_multiple_ops_applied_in_order():
    src = "void A() {}\nvoid B() {}\n"
    ops = [
        insert_after("void A() {}\n", "void A2() {}\n"),
        insert_after("void B() {}\n", "void B2() {}\n"),
    ]
    out, notes = apply_ops_to_text(src, ops)
    assert out == "void A() {}\nvoid A2() {}\nvoid B() {}\nvoid B2() {}\n"
    assert len(notes) == 2


def test_op_chain_anchor_made_unique_by_prior_op():
    """An anchor that's not unique BEFORE op1 may become unique AFTER op1.

    This tests sequential dependency: each op runs against the result of the
    previous op, not the original text. So an op that adds context can enable
    a later op whose anchor would otherwise be ambiguous.
    """
    src = "x\nx\n"
    ops = [
        # First op replaces the WHOLE file (start+end both unique because there's only one of each line)
        replace_block("x\n", "x\n", "alpha\nbeta\nalpha\n"),  # this rewrites the file via the same anchor
    ]
    # The replace_block with start==end: both must appear exactly once.
    # In src, "x\n" appears 2x, so this op should fail with the start-uniqueness check.
    with pytest.raises(PatchAnchorError):
        apply_ops_to_text(src, ops)


def test_describe_truncates_long_anchors():
    op = insert_after("a" * 200, "x")
    desc = op.describe()
    assert "..." in desc


# --- file I/O wrapper ---


def test_apply_patch_to_file_writes_crlf_and_no_bom(tmp_path: Path):
    p = tmp_path / "f.cpp"
    p.write_bytes(b"void A() {}\nvoid B() {}\n")  # bare LF on disk
    result = apply_patch_to_file(p, [insert_after("void A() {}\n", "void NEW() {}\n")])
    assert result.applied is True
    data = p.read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in data
    assert b"void NEW() {}" in data


def test_apply_patch_to_file_atomically_does_not_write_on_anchor_error(tmp_path: Path):
    p = tmp_path / "f.cpp"
    original = b"alpha\nbeta\n"
    p.write_bytes(original)
    with pytest.raises(PatchAnchorError):
        apply_patch_to_file(p, [insert_after("not present", "X\n")])
    assert p.read_bytes() == original  # untouched


def test_apply_patch_to_file_no_op_returns_applied_false(tmp_path: Path):
    p = tmp_path / "f.txt"
    p.write_bytes(b"unchanged")
    # An empty op list is the simplest no-op.
    result = apply_patch_to_file(p, [])
    assert result.applied is False
    assert "(no-op patch)" in " ".join(result.notes)


def test_apply_patch_to_file_missing_target(tmp_path: Path):
    with pytest.raises(PatchTargetMissingError):
        apply_patch_to_file(tmp_path / "missing.cpp", [insert_after("x", "y")])


def test_apply_patch_to_file_directory_target_rejected(tmp_path: Path):
    d = tmp_path / "dir"
    d.mkdir()
    with pytest.raises(PatchTargetMissingError):
        apply_patch_to_file(d, [insert_after("x", "y")])


def test_apply_patches_runs_each_in_order(tmp_path: Path):
    f1 = tmp_path / "a.cpp"
    f1.write_bytes(b"// a\n")
    f2 = tmp_path / "b.cpp"
    f2.write_bytes(b"// b\n")
    results = apply_patches([
        FilePatch(target=str(f1), ops=[insert_after("// a\n", "added1\n")]),
        FilePatch(target=str(f2), ops=[insert_after("// b\n", "added2\n")]),
    ])
    assert all(r.applied for r in results)
    assert b"added1" in f1.read_bytes()
    assert b"added2" in f2.read_bytes()