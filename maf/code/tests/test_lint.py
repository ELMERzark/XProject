"""Tests for tools.lint (encoding sweep + clang_format wrapper)."""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf.tools.lint import (
    EncodingReport,
    EncodingViolation,
    clang_format_check,
    encoding_sweep,
)


# --- encoding_sweep ---


def _put(path: Path, raw: bytes) -> None:
    path.write_bytes(raw)


def test_sweep_clean_tree(tmp_path: Path):
    _put(tmp_path / "a.py", b"x = 1\r\n")
    _put(tmp_path / "b.md", b"# title\r\nbody\r\n")
    rep = encoding_sweep(root=tmp_path)
    assert rep.ok
    assert rep.scanned == 2
    assert rep.violations == ()


def test_sweep_detects_bom(tmp_path: Path):
    _put(tmp_path / "bom.md", b"\xef\xbb\xbf# title\r\n")
    rep = encoding_sweep(root=tmp_path)
    assert not rep.ok
    assert any(v.reason == "BOM" for v in rep.violations)


def test_sweep_detects_bare_lf(tmp_path: Path):
    _put(tmp_path / "lf.py", b"x = 1\nstill = 2\n")  # no CR
    rep = encoding_sweep(root=tmp_path)
    assert not rep.ok
    assert any(v.reason == "bare LF" for v in rep.violations)


def test_sweep_detects_bare_cr(tmp_path: Path):
    _put(tmp_path / "cr.txt", b"x\rmore")
    rep = encoding_sweep(root=tmp_path)
    assert not rep.ok
    assert any(v.reason == "bare CR" for v in rep.violations)


def test_sweep_detects_decode_error(tmp_path: Path):
    # Invalid UTF-8: lone 0xFF byte.
    _put(tmp_path / "broken.txt", b"\xff\xff\xff")
    rep = encoding_sweep(root=tmp_path)
    assert not rep.ok
    assert any(v.reason == "decode error" for v in rep.violations)


def test_sweep_skips_default_skip_files(tmp_path: Path):
    # KEY.txt is skipped (it's the API key, may not match conventions)
    _put(tmp_path / "KEY.txt", b"sk-123\n")  # bare LF would otherwise flag
    rep = encoding_sweep(root=tmp_path)
    assert rep.ok


def test_sweep_skips_explicit_skip_list(tmp_path: Path):
    _put(tmp_path / "secret.txt", b"x\n")
    rep = encoding_sweep(root=tmp_path, skip_files=("secret.txt",))
    assert rep.ok


def test_sweep_only_scans_known_text_suffixes(tmp_path: Path):
    # Binary suffix not in the default text list -> not scanned.
    _put(tmp_path / "image.png", b"\xff\xd8\xff")
    _put(tmp_path / "doc.md", b"hi\r\n")
    rep = encoding_sweep(root=tmp_path)
    assert rep.scanned == 1   # only doc.md


def test_sweep_skips_dot_directories(tmp_path: Path):
    # A .git directory should be skipped because of iter_files's ignore_dirs default.
    nested = tmp_path / ".git"
    nested.mkdir()
    _put(nested / "stash.md", b"x\n")  # bare LF — would normally flag
    _put(tmp_path / "real.md", b"hi\r\n")
    rep = encoding_sweep(root=tmp_path)
    assert rep.ok


def test_sweep_handles_chinese(tmp_path: Path):
    _put(tmp_path / "zh.md", "# 设计\r\n做一个 cube\r\n".encode("utf-8"))
    rep = encoding_sweep(root=tmp_path)
    assert rep.ok


def test_sweep_returns_paths_in_violation(tmp_path: Path):
    bad = tmp_path / "bad.py"
    _put(bad, b"x\n")
    rep = encoding_sweep(root=tmp_path)
    assert any(v.path == bad for v in rep.violations)


# --- clang_format_check ---


def test_clang_format_check_returns_well_formed_result_either_way(tmp_path: Path):
    """clang-format may or may not be installed on the dev box; either branch
    must return a structurally valid result. Passing ``clang_format_exe=None``
    means we use shutil.which to look it up."""
    p = tmp_path / "x.cpp"
    p.write_text("int main(){return 0;}", encoding="utf-8")
    r = clang_format_check([p], clang_format_exe=None)
    assert isinstance(r.installed, bool)
    assert isinstance(r.ok, bool)
    assert isinstance(r.violations, tuple)
    if not r.installed:
        # Skipped path must report ok=True so missing tooling doesn't block CI.
        assert r.ok is True


def test_clang_format_empty_files_no_op():
    r = clang_format_check([], clang_format_exe=None)
    assert r.ok is True
    assert r.violations == ()
