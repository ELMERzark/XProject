"""Tests for tools.files (ADR-008 enforcement + read/glob/grep helpers)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from xxproject_maf.tools.files import (
    _BOM,
    _normalize_to_crlf,
    assert_utf8_crlf_no_bom,
    glob_files,
    grep_files,
    iter_files,
    list_dir,
    matches_any_glob,
    read_file,
    write_file,
    write_json,
)


# --- pure normalization ---


def test_normalize_lf_to_crlf():
    assert _normalize_to_crlf("a\nb\nc") == "a\r\nb\r\nc"


def test_normalize_crlf_passes_through():
    assert _normalize_to_crlf("a\r\nb\r\nc") == "a\r\nb\r\nc"


def test_normalize_mac_cr_to_crlf():
    assert _normalize_to_crlf("a\rb\rc") == "a\r\nb\r\nc"


def test_normalize_mixed_modes_to_crlf():
    # mac CR + unix LF + windows CRLF interleaved -> all CRLF
    src = "alpha\rbravo\ncharlie\r\ndelta"
    assert _normalize_to_crlf(src) == "alpha\r\nbravo\r\ncharlie\r\ndelta"


def test_normalize_does_not_double_existing_crlf():
    # Earlier bug: applying "\\n -> \\r\\n" without first collapsing CRLF doubled it.
    src = "x\r\ny"
    out = _normalize_to_crlf(src)
    assert "\r\r" not in out
    assert out == "x\r\ny"


# --- write_file ---


def test_write_file_produces_utf8_crlf_no_bom(tmp_path: Path):
    p = tmp_path / "hello.txt"
    write_file(p, "line1\nline2\n")
    data = p.read_bytes()
    assert not data.startswith(_BOM)
    assert data == b"line1\r\nline2\r\n"


def test_write_file_creates_parents(tmp_path: Path):
    p = tmp_path / "deep" / "nested" / "dir" / "f.md"
    write_file(p, "# hi")
    assert p.exists()
    assert p.read_bytes() == b"# hi"


def test_write_file_overwrites_atomically(tmp_path: Path):
    p = tmp_path / "f.txt"
    write_file(p, "old\n")
    write_file(p, "new\n")
    assert p.read_bytes() == b"new\r\n"
    # After atomic replace, no .tmp leftovers.
    leftovers = list(tmp_path.glob(".f.txt.*.tmp"))
    assert leftovers == []


def test_write_file_strips_existing_bom(tmp_path: Path):
    p = tmp_path / "f.txt"
    # User content already contains a BOM byte sequence as a literal string.
    bommed = "﻿hello\nworld"
    write_file(p, bommed)
    data = p.read_bytes()
    assert not data.startswith(_BOM)
    # The literal BOM character is still in the body once decoded — that's user
    # content, not file framing. We only refuse the framing-position BOM.
    text = data.decode("utf-8")
    assert text.startswith("﻿") or "hello" in text
    # Critical assertion is just: byte 0..2 is NOT 0xEF 0xBB 0xBF.


def test_write_file_returns_resolved_path(tmp_path: Path):
    p = tmp_path / "x.md"
    out = write_file(p, "x")
    assert out.is_absolute()
    assert out == p.resolve()


def test_write_file_unicode_content(tmp_path: Path):
    p = tmp_path / "cn.md"
    write_file(p, "需求：第三人称 soulslike\n中文测试")
    data = p.read_bytes()
    assert not data.startswith(_BOM)
    assert "需求".encode("utf-8") in data
    assert b"\r\n" in data


def test_write_file_empty_content_ok(tmp_path: Path):
    p = tmp_path / "empty.txt"
    write_file(p, "")
    assert p.exists()
    assert p.read_bytes() == b""


# --- write_json ---


def test_write_json_round_trip(tmp_path: Path):
    p = tmp_path / "state.json"
    payload = {"version": 2, "features": [], "msg": "中文"}
    write_json(p, payload)
    assert json.loads(p.read_text(encoding="utf-8")) == payload


def test_write_json_uses_crlf(tmp_path: Path):
    p = tmp_path / "state.json"
    write_json(p, {"a": 1, "b": [1, 2, 3]})
    data = p.read_bytes()
    assert b"\r\n" in data
    # And no bare LF.
    for i, byte in enumerate(data):
        if byte == 0x0A:
            assert i > 0 and data[i - 1] == 0x0D, f"bare LF at {i}"


def test_write_json_no_bom(tmp_path: Path):
    p = tmp_path / "state.json"
    write_json(p, {"x": "y"})
    assert not p.read_bytes().startswith(_BOM)


def test_write_json_chinese_not_escaped(tmp_path: Path):
    p = tmp_path / "state.json"
    write_json(p, {"task": "做一个 cube"})
    text = p.read_text(encoding="utf-8")
    assert "做一个 cube" in text
    assert "\\u" not in text  # not ascii-escaped


# --- assert_utf8_crlf_no_bom self-test ---


def test_assert_passes_on_clean_file(tmp_path: Path):
    p = tmp_path / "clean.txt"
    write_file(p, "ok\n")
    assert_utf8_crlf_no_bom(p)  # no raise


def test_assert_fails_on_bom(tmp_path: Path):
    p = tmp_path / "bommed.txt"
    p.write_bytes(_BOM + b"hi\r\n")
    with pytest.raises(AssertionError, match="BOM"):
        assert_utf8_crlf_no_bom(p)


def test_assert_fails_on_bare_lf(tmp_path: Path):
    p = tmp_path / "lf.txt"
    p.write_bytes(b"hi\nworld")
    with pytest.raises(AssertionError, match="bare LF"):
        assert_utf8_crlf_no_bom(p)


def test_assert_fails_on_bare_cr(tmp_path: Path):
    p = tmp_path / "cr.txt"
    p.write_bytes(b"hi\rworld")
    with pytest.raises(AssertionError, match="bare CR"):
        assert_utf8_crlf_no_bom(p)


# --- read_file ---


def test_read_file_strips_bom_transparently(tmp_path: Path):
    p = tmp_path / "bommed.md"
    p.write_bytes(_BOM + "hello".encode("utf-8"))
    assert read_file(p) == "hello"


def test_read_file_returns_text_as_written(tmp_path: Path):
    p = tmp_path / "mix.md"
    write_file(p, "line1\nline2\n")  # we wrote CRLF on disk
    text = read_file(p)
    # Python's read_text translates newlines back to '\n' on read by default.
    assert text == "line1\nline2\n"


def test_read_file_handles_chinese(tmp_path: Path):
    p = tmp_path / "cn.md"
    write_file(p, "需求：第三人称 cube\n")
    assert read_file(p).startswith("需求")


# --- glob_files ---


def _populate(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("a", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.py").write_text("b", encoding="utf-8")
    (tmp_path / "sub" / "c.md").write_text("c", encoding="utf-8")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "ignored.py").write_text("x", encoding="utf-8")


def test_glob_files_recursive_pattern(tmp_path: Path):
    _populate(tmp_path)
    hits = glob_files("**/*.py", root=tmp_path)
    names = [p.name for p in hits]
    assert "a.py" in names and "b.py" in names
    # ignored by default
    assert "ignored.py" not in names


def test_glob_files_skip_ignored_dirs(tmp_path: Path):
    _populate(tmp_path)
    no_skip = glob_files("**/*.py", root=tmp_path, ignore_dirs=())
    names = [p.name for p in no_skip]
    assert "ignored.py" in names


def test_glob_files_filters_to_files_only(tmp_path: Path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "y.txt").write_text("y", encoding="utf-8")
    files = glob_files("**/*", root=tmp_path)
    assert all(p.is_file() for p in files)


def test_glob_files_returns_sorted_absolute_paths(tmp_path: Path):
    _populate(tmp_path)
    hits = glob_files("**/*.py", root=tmp_path)
    assert hits == sorted(hits)
    assert all(p.is_absolute() for p in hits)


# --- list_dir ---


def test_list_dir_returns_sorted_entries(tmp_path: Path):
    (tmp_path / "z.txt").write_text("z", encoding="utf-8")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "M").mkdir()
    out = list_dir(tmp_path)
    names = [e.name for e in out]
    assert names == ["a.txt", "M", "z.txt"]


def test_list_dir_marks_dir_vs_file(tmp_path: Path):
    (tmp_path / "f.txt").write_text("f", encoding="utf-8")
    (tmp_path / "d").mkdir()
    by_name = {e.name: e for e in list_dir(tmp_path)}
    assert by_name["f.txt"].is_file and not by_name["f.txt"].is_dir
    assert by_name["d"].is_dir and not by_name["d"].is_file
    assert by_name["d"].size_bytes == 0


def test_list_dir_raises_on_non_directory(tmp_path: Path):
    p = tmp_path / "not_a_dir.txt"
    p.write_text("x", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        list_dir(p)


# --- grep_files ---


def test_grep_files_simple_match(tmp_path: Path):
    (tmp_path / "a.py").write_text("def hello():\n    pass\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("def goodbye():\n    pass\n", encoding="utf-8")
    hits = grep_files(r"def (\w+)", glob="*.py", root=tmp_path)
    assert {h.path.name for h in hits} == {"a.py", "b.py"}
    line_numbers = sorted(h.line_no for h in hits)
    assert line_numbers == [1, 1]


def test_grep_files_case_insensitive_flag(tmp_path: Path):
    (tmp_path / "x.txt").write_text("HELLO\nworld\n", encoding="utf-8")
    import re as _re
    hits = grep_files(r"hello", glob="*.txt", root=tmp_path, flags=_re.IGNORECASE)
    assert len(hits) == 1
    assert hits[0].match_text == "HELLO"


def test_grep_files_max_hits_truncates(tmp_path: Path):
    for i in range(5):
        (tmp_path / f"f{i}.txt").write_text(f"hit\n", encoding="utf-8")
    hits = grep_files("hit", glob="*.txt", root=tmp_path, max_hits=2)
    assert len(hits) == 2


def test_grep_files_skips_ignored_dirs(tmp_path: Path):
    (tmp_path / "build").mkdir()
    (tmp_path / "build" / "noisy.cpp").write_text("AZ::Vector3 v;\n", encoding="utf-8")
    (tmp_path / "real.cpp").write_text("AZ::Vector3 v;\n", encoding="utf-8")
    hits = grep_files("AZ::Vector3", glob="**/*.cpp", root=tmp_path)
    assert {h.path.name for h in hits} == {"real.cpp"}


def test_grep_files_handles_chinese(tmp_path: Path):
    (tmp_path / "doc.md").write_text("# 设计\n做一个 cube 主角\n", encoding="utf-8")
    hits = grep_files("cube", glob="*.md", root=tmp_path)
    assert len(hits) == 1
    assert "做一个" in hits[0].line


# --- iter_files ---


def test_iter_files_filters_by_suffix(tmp_path: Path):
    _populate(tmp_path)
    files = list(iter_files(root=tmp_path, suffixes={".py"}))
    assert all(p.suffix == ".py" for p in files)


def test_iter_files_streams_in_sorted_order(tmp_path: Path):
    _populate(tmp_path)
    files = list(iter_files(root=tmp_path))
    assert files == sorted(files)


# --- matches_any_glob ---


def test_matches_any_glob_simple():
    assert matches_any_glob("Gem/Source/CoreLoop/Foo.cpp", ["**/*.cpp"])
    assert not matches_any_glob("Gem/Source/CoreLoop/Foo.h", ["**/*.cpp"])


def test_matches_any_glob_handles_backslashes():
    # Windows-style paths get normalized to forward slashes for matching.
    assert matches_any_glob("Gem\\Source\\CoreLoop\\Foo.cpp", ["*/Source/*/*.cpp"])
