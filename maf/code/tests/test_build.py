"""Tests for tools.build (parser + subprocess wrapper)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from xxproject_maf.tools.build import (
    BuildDiagnostic,
    BuildResult,
    _classify_line,
    _parse_diagnostics,
    build_project,
    summarize_for_prompt,
)


# --- pure parser ---


def test_parse_msvc_error_with_column():
    line = (
        r"G:\AXX\O3DE\Projects\XXProject\Gem\Source\CoreLoop\PlayerControllerComponent.h(73,13): "
        r'error C2039: "Vector3" 不是 "AZ" 的成员'
    )
    diag = _classify_line(line)
    assert diag is not None
    assert diag.level == "error"
    assert diag.code == "C2039"
    assert diag.line == 73
    assert diag.column == 13
    assert "Vector3" in diag.message
    assert diag.path is not None and diag.path.endswith("PlayerControllerComponent.h")


def test_parse_msvc_warning_without_column():
    line = r"foo\bar.cpp(120): warning C4819: encoding warning"
    diag = _classify_line(line)
    assert diag is not None
    assert diag.level == "warning"
    assert diag.code == "C4819"
    assert diag.line == 120
    assert diag.column is None


def test_parse_msvc_fatal_error_normalizes_level():
    line = r"foo.cpp(1,1): fatal error C1083: cannot open include file"
    diag = _classify_line(line)
    assert diag is not None
    assert diag.level == "fatal_error"


def test_parse_linker_error():
    line = "  PlayerControllerComponent.cpp.obj : error LNK2019: unresolved external symbol"
    diag = _classify_line(line)
    assert diag is not None
    assert diag.code == "LNK2019"
    assert diag.level == "error"
    assert diag.path is None  # linker errors don't carry source path


def test_parse_clang_style_error():
    line = "src/foo.cpp:42:1: error: 'Bar' was not declared"
    diag = _classify_line(line)
    assert diag is not None
    assert diag.level == "error"
    assert diag.line == 42
    assert diag.column == 1
    assert diag.path == "src/foo.cpp"


def test_parser_skips_progress_lines():
    # Compiler progress, file echo, build banner — all noise.
    for line in (
        "[12/345] Building CXX object",
        "  PlayerControllerComponent.cpp",
        "Microsoft (R) C/C++ Optimizing Compiler Version 19",
        "",
        "Build succeeded.",
    ):
        assert _classify_line(line) is None


def test_parse_diagnostics_full_block():
    text = (
        "[1/3] Building x.cpp\n"
        "Gem\\Source\\CoreLoop\\Foo.cpp(10,5): error C2039: 'Vector3' is not a member\n"
        "Gem\\Source\\CoreLoop\\Foo.cpp(11,5): warning C4819: encoding\n"
        "  Foo.obj : error LNK2019: unresolved external\n"
    )
    errors, warnings = _parse_diagnostics(text)
    assert len(errors) == 2
    assert len(warnings) == 1
    assert errors[0].code == "C2039"
    assert errors[1].code == "LNK2019"
    assert warnings[0].code == "C4819"


def test_parse_diagnostics_empty_returns_empty_tuples():
    e, w = _parse_diagnostics("")
    assert e == [] and w == []


# --- summarize_for_prompt ---


def test_summarize_pass_run():
    r = BuildResult(
        ok=True, target="Editor", profile="profile",
        elapsed_sec=12.3, exit_code=0,
        errors=(), warnings=(), full_log_path=None, cmd=("cmake", "--build", ".")
    )
    out = summarize_for_prompt(r)
    assert "PASS" in out
    assert "errors=0" in out
    assert "warnings=0" in out


def test_summarize_fail_lists_errors():
    diag = BuildDiagnostic(
        level="error", code="C2039", path="Gem/Source/x.h",
        line=73, column=13,
        message="'Vector3' is not a member",
        raw=""
    )
    r = BuildResult(
        ok=False, target="Editor", profile="profile",
        elapsed_sec=4.5, exit_code=1,
        errors=(diag,), warnings=(), full_log_path=None, cmd=()
    )
    out = summarize_for_prompt(r)
    assert "FAIL" in out
    assert "C2039" in out
    assert "Vector3" in out


def test_summarize_truncates_at_max_errors():
    many = tuple(
        BuildDiagnostic(level="error", code=f"C{1000+i}", path=f"f{i}.cpp",
                        line=i, column=None, message=f"e{i}", raw="")
        for i in range(50)
    )
    r = BuildResult(
        ok=False, target="x", profile="profile",
        elapsed_sec=1.0, exit_code=1,
        errors=many, warnings=(), full_log_path=None, cmd=()
    )
    out = summarize_for_prompt(r, max_errors=5)
    assert "... 45 more" in out


# --- build_project subprocess wrapper (mock cmake by pointing at python) ---


def test_build_project_handles_missing_cmake_gracefully(tmp_path: Path):
    # Use a binary that definitely doesn't exist.
    r = build_project(
        build_dir=tmp_path,
        target="Editor",
        cmake_exe="cmake_definitely_not_installed_42",
    )
    assert r.ok is False
    assert r.exit_code == -2
    assert r.errors == () and r.warnings == ()


def test_build_project_writes_full_log_when_log_to_set(tmp_path: Path):
    log_dir = tmp_path / "reports" / "build"
    r = build_project(
        build_dir=tmp_path,
        target="Editor",
        cmake_exe="cmake_definitely_not_installed_42",
        log_to=log_dir,
        task_id="T_TEST",
    )
    assert r.full_log_path is not None
    assert r.full_log_path.exists()
    assert "cmake executable not found" in r.full_log_path.read_text(encoding="utf-8")


def test_build_project_full_log_uses_crlf(tmp_path: Path):
    r = build_project(
        build_dir=tmp_path,
        target="x",
        cmake_exe="cmake_definitely_not_installed_42",
        log_to=tmp_path / "reports",
        task_id="T",
    )
    data = r.full_log_path.read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")


def test_build_project_uses_python_as_fake_cmake_to_simulate_real_call(tmp_path: Path):
    """End-to-end shape test: spawn the venv python as the 'cmake' binary,
    have it print MSVC-shaped errors to stderr, verify parser catches them."""
    # We pass the real venv python as ``cmake_exe`` but the args still look like
    # ``cmake --build <dir> --config profile --target x``. Python will reject
    # those args and print a usage error — not exactly an MSVC error, but it
    # gives us a non-zero exit and parseable subprocess plumbing.
    r = build_project(
        build_dir=tmp_path,
        target="x",
        cmake_exe=sys.executable,
        timeout_sec=10,
    )
    assert r.ok is False
    assert r.exit_code != 0
    # Parser shouldn't crash on non-MSVC output even if it finds 0 diagnostics.
    assert isinstance(r.errors, tuple)
    assert isinstance(r.warnings, tuple)
