"""Tests for tools.cmake_files (auto-maintain xxproject_files.cmake)."""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf.tools.cmake_files import (
    _normalize_to_cmake_relpath,
    add_paths_to_cmake_list,
    parse_cmake_file_list,
)


_BASELINE_CMAKE = """\
set(FILES
    Include/XXProject/XXProjectBus.h
    Include/XXProject/XXProjectTypeIds.h
    Source/XXProjectSystemComponent.cpp
    Source/XXProjectSystemComponent.h
)
"""


def _seed(tmp_path: Path, content: str = _BASELINE_CMAKE) -> Path:
    p = tmp_path / "xxproject_files.cmake"
    p.write_text(content, encoding="utf-8")
    return p


# --- _normalize_to_cmake_relpath ---


@pytest.mark.parametrize(
    "spec_path,expected",
    [
        # Sources and includes get the leading Gem/ stripped.
        ("Gem/Source/Stats/StaminaComponent.h", "Source/Stats/StaminaComponent.h"),
        ("Gem/Source/Stats/StaminaComponent.cpp", "Source/Stats/StaminaComponent.cpp"),
        ("Gem/Include/XXProject/StaminaBus.h", "Include/XXProject/StaminaBus.h"),
        # Backslashes get normalized.
        (r"Gem\Source\X.h", "Source/X.h"),
        # Leading ./ gets stripped.
        ("./Gem/Source/Y.h", "Source/Y.h"),
        # Out of scope: design docs, lua, python tests, top-level CMakeLists.
        ("maf/design/balance/M1.md", None),
        ("Assets/Scripts/foo.lua", None),
        ("Gem/PythonTests/test_x.py", None),
        ("Gem/CMakeLists.txt", None),
        # Outside Gem entirely.
        ("Code/Foo.h", None),
    ],
)
def test_normalize_relpath(spec_path: str, expected: str | None):
    assert _normalize_to_cmake_relpath(spec_path) == expected


# --- parse_cmake_file_list ---


def test_parse_returns_baseline_entries(tmp_path: Path):
    p = _seed(tmp_path)
    assert parse_cmake_file_list(p) == [
        "Include/XXProject/XXProjectBus.h",
        "Include/XXProject/XXProjectTypeIds.h",
        "Source/XXProjectSystemComponent.cpp",
        "Source/XXProjectSystemComponent.h",
    ]


def test_parse_skips_blank_lines_and_comments(tmp_path: Path):
    p = _seed(tmp_path, """\
set(FILES
    # This is a comment
    Include/XXProject/A.h

    Source/B.cpp

    # another comment
    Source/C.h
)
""")
    assert parse_cmake_file_list(p) == [
        "Include/XXProject/A.h",
        "Source/B.cpp",
        "Source/C.h",
    ]


def test_parse_missing_file_returns_empty(tmp_path: Path):
    assert parse_cmake_file_list(tmp_path / "doesnt_exist.cmake") == []


def test_parse_no_files_block_returns_empty(tmp_path: Path):
    p = tmp_path / "x.cmake"
    p.write_text("# some other cmake content\nset(OTHER 1)\n", encoding="utf-8")
    assert parse_cmake_file_list(p) == []


# --- add_paths_to_cmake_list ---


def test_add_inserts_new_entries(tmp_path: Path):
    p = _seed(tmp_path)
    changed, added = add_paths_to_cmake_list(p, [
        "Gem/Source/Stats/StaminaComponent.h",
        "Gem/Source/Stats/StaminaComponent.cpp",
        "Gem/Include/XXProject/StaminaBus.h",
    ])
    assert changed is True
    assert sorted(added) == [
        "Include/XXProject/StaminaBus.h",
        "Source/Stats/StaminaComponent.cpp",
        "Source/Stats/StaminaComponent.h",
    ]
    final = parse_cmake_file_list(p)
    # Baseline + 3 new, sorted alphabetically.
    assert final == [
        "Include/XXProject/StaminaBus.h",
        "Include/XXProject/XXProjectBus.h",
        "Include/XXProject/XXProjectTypeIds.h",
        "Source/Stats/StaminaComponent.cpp",
        "Source/Stats/StaminaComponent.h",
        "Source/XXProjectSystemComponent.cpp",
        "Source/XXProjectSystemComponent.h",
    ]


def test_add_dedupes_already_listed(tmp_path: Path):
    """Re-running with paths already in the cmake list must be a no-op."""
    p = _seed(tmp_path)
    # Try to add an entry that's ALREADY in baseline.
    changed, added = add_paths_to_cmake_list(p, [
        "Gem/Source/XXProjectSystemComponent.cpp",
    ])
    assert changed is False
    assert added == []


def test_add_silently_skips_out_of_scope_paths(tmp_path: Path):
    """maf/design/, Assets/Scripts/, Gem/PythonTests/ don't belong in this cmake."""
    p = _seed(tmp_path)
    changed, added = add_paths_to_cmake_list(p, [
        "maf/design/balance/M1.md",
        "Assets/Scripts/foo.lua",
        "Gem/PythonTests/test_x.py",
    ])
    assert changed is False
    assert added == []
    # File untouched.
    assert parse_cmake_file_list(p) == [
        "Include/XXProject/XXProjectBus.h",
        "Include/XXProject/XXProjectTypeIds.h",
        "Source/XXProjectSystemComponent.cpp",
        "Source/XXProjectSystemComponent.h",
    ]


def test_add_mixes_in_scope_and_out_of_scope(tmp_path: Path):
    """One in-scope path among out-of-scope ones should still get added."""
    p = _seed(tmp_path)
    changed, added = add_paths_to_cmake_list(p, [
        "maf/design/x.md",                # skip
        "Gem/Source/Stats/Foo.h",         # add
        "Assets/Scripts/y.lua",           # skip
    ])
    assert changed is True
    assert added == ["Source/Stats/Foo.h"]


def test_add_internal_dedupe_within_one_call(tmp_path: Path):
    """Same path passed twice in one call is added once."""
    p = _seed(tmp_path)
    changed, added = add_paths_to_cmake_list(p, [
        "Gem/Source/Stats/Foo.h",
        "Gem/Source/Stats/Foo.h",
    ])
    assert changed is True
    assert added == ["Source/Stats/Foo.h"]
    assert parse_cmake_file_list(p).count("Source/Stats/Foo.h") == 1


def test_add_writes_utf8_crlf_no_bom(tmp_path: Path):
    """ADR-008: written cmake file must follow UTF-8 + CRLF + no BOM."""
    p = _seed(tmp_path)
    add_paths_to_cmake_list(p, ["Gem/Source/X.h"])
    data = p.read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in data
    # No bare LF.
    n = len(data)
    for i, b in enumerate(data):
        if b == 0x0A:
            assert i > 0 and data[i - 1] == 0x0D, f"bare LF at {i}"


def test_add_preserves_other_cmake_content(tmp_path: Path):
    """Comments / surrounding statements outside set(FILES) must survive."""
    content = """\
# top of file comment
include(SomeOtherStuff)

set(FILES
    Source/A.cpp
)

# tail comment
set(SOMETHING_ELSE 1)
"""
    p = tmp_path / "x.cmake"
    p.write_text(content, encoding="utf-8")
    add_paths_to_cmake_list(p, ["Gem/Source/B.cpp"])
    text = p.read_text(encoding="utf-8")
    assert "# top of file comment" in text
    assert "include(SomeOtherStuff)" in text
    assert "# tail comment" in text
    assert "set(SOMETHING_ELSE 1)" in text
    assert "Source/A.cpp" in text
    assert "Source/B.cpp" in text


def test_add_empty_new_paths_returns_unchanged(tmp_path: Path):
    p = _seed(tmp_path)
    changed, added = add_paths_to_cmake_list(p, [])
    assert changed is False
    assert added == []


def test_add_missing_cmake_file_returns_unchanged(tmp_path: Path):
    """If xxproject_files.cmake doesn't exist, we don't create it; we
    just report no change. Surrounding tooling can decide whether that's
    a failure mode — auto-create is outside this function's scope."""
    changed, added = add_paths_to_cmake_list(
        tmp_path / "missing.cmake", ["Gem/Source/X.h"]
    )
    assert changed is False
    assert added == []
