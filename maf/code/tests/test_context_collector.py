"""Tests for tools.context_collector (public API snapshot for cross-task share)."""
from __future__ import annotations

from pathlib import Path

from xxproject_maf.tools.context_collector import (
    collect_public_api_context,
    list_public_api_files,
)


def _seed_bus(project_root: Path, name: str, body: str) -> Path:
    p = project_root / "Gem" / "Include" / "XXProject" / f"{name}.h"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")
    return p


def test_collect_returns_empty_when_no_public_api_dir(tmp_path: Path):
    assert collect_public_api_context(tmp_path) == ""
    assert list_public_api_files(tmp_path) == []


def test_collect_returns_empty_when_dir_present_but_empty(tmp_path: Path):
    (tmp_path / "Gem" / "Include" / "XXProject").mkdir(parents=True)
    assert collect_public_api_context(tmp_path) == ""


def test_collect_includes_each_h_file_body(tmp_path: Path):
    _seed_bus(tmp_path, "FooBus", "// foo body\nclass FooReq {};\n")
    _seed_bus(tmp_path, "BarBus", "// bar body\nclass BarReq {};\n")
    out = collect_public_api_context(tmp_path)
    assert "Gem/Include/XXProject/BarBus.h" in out
    assert "Gem/Include/XXProject/FooBus.h" in out
    assert "// foo body" in out
    assert "class BarReq {};" in out


def test_collect_files_sorted_alphabetically(tmp_path: Path):
    _seed_bus(tmp_path, "ZuluBus", "z\n")
    _seed_bus(tmp_path, "AlphaBus", "a\n")
    out = collect_public_api_context(tmp_path)
    alpha_idx = out.find("AlphaBus.h")
    zulu_idx = out.find("ZuluBus.h")
    assert 0 < alpha_idx < zulu_idx, "files must be in sorted order for determinism"


def test_collect_skips_non_header_extensions(tmp_path: Path):
    """A stray .md or .cpp under Gem/Include/XXProject shouldn't be pulled in."""
    api_dir = tmp_path / "Gem" / "Include" / "XXProject"
    api_dir.mkdir(parents=True)
    (api_dir / "Note.md").write_text("don't include me", encoding="utf-8")
    (api_dir / "Impl.cpp").write_text("// nope\n", encoding="utf-8")
    _seed_bus(tmp_path, "RealBus", "// yes\n")
    out = collect_public_api_context(tmp_path)
    assert "RealBus.h" in out
    assert "Note.md" not in out
    assert "Impl.cpp" not in out


def test_collect_includes_header_blurb_pointing_at_calling_convention(tmp_path: Path):
    _seed_bus(tmp_path, "FooBus", "// f\n")
    out = collect_public_api_context(tmp_path)
    assert "Existing public API headers" in out
    # Must explicitly tell the LLM to call signatures verbatim.
    assert "do not" in out.lower() and "invent" in out.lower()


def test_collect_respects_size_cap_by_trimming_overflow(tmp_path: Path):
    """Once total size crosses ``max_bytes``, later files should be listed
    by name but their bodies replaced with a trimmed marker. The cap here
    (~400 B) leaves room for the preamble + the first small file, but the
    5 KB body of BbbbBus must trip the trim path."""
    _seed_bus(tmp_path, "AaaaBus", "// short header A\n")
    huge = "X" * 5000
    _seed_bus(tmp_path, "BbbbBus", f"// header\n{huge}\n")
    _seed_bus(tmp_path, "CcccBus", "// short header C\n")
    out = collect_public_api_context(tmp_path, max_bytes=400)
    # AaaaBus is small enough to come through.
    assert "AaaaBus.h" in out
    assert "// short header A" in out
    # BbbbBus exceeds cap → its filename is still listed but body is trimmed.
    assert "BbbbBus.h" in out
    assert "[trimmed:" in out
    # CcccBus is past the cap too — still listed.
    assert "CcccBus.h" in out


def test_collect_handles_subdirectories_under_xxproject(tmp_path: Path):
    """Some public APIs may live under nested subdirs (rare but possible)."""
    nested = tmp_path / "Gem" / "Include" / "XXProject" / "Stats"
    nested.mkdir(parents=True)
    (nested / "NestedBus.h").write_text("// nested\n", encoding="utf-8")
    _seed_bus(tmp_path, "FlatBus", "// flat\n")
    out = collect_public_api_context(tmp_path)
    assert "Stats/NestedBus.h" in out.replace("\\", "/")
    assert "FlatBus.h" in out


def test_list_returns_relative_forward_slash_paths(tmp_path: Path):
    _seed_bus(tmp_path, "AaaaBus", "a\n")
    _seed_bus(tmp_path, "BbbbBus", "b\n")
    paths = list_public_api_files(tmp_path)
    assert paths == [
        "Gem/Include/XXProject/AaaaBus.h",
        "Gem/Include/XXProject/BbbbBus.h",
    ]


def test_collect_uses_blank_line_between_files(tmp_path: Path):
    """Visual separation matters when LLM scans the prompt."""
    _seed_bus(tmp_path, "OneBus", "// one\n")
    _seed_bus(tmp_path, "TwoBus", "// two\n")
    out = collect_public_api_context(tmp_path)
    # Each file body should be followed by at least one blank line before
    # the next file marker.
    one_marker = "--- Gem/Include/XXProject/OneBus.h ---"
    two_marker = "--- Gem/Include/XXProject/TwoBus.h ---"
    one_idx = out.index(one_marker)
    two_idx = out.index(two_marker)
    between = out[one_idx:two_idx]
    assert "\n\n" in between


def test_collect_unreadable_file_marked_and_continues(tmp_path: Path, monkeypatch):
    """If one file fails to read, the snapshot keeps going (don't crash a smoke)."""
    _seed_bus(tmp_path, "GoodBus", "// good\n")
    _seed_bus(tmp_path, "BadBus", "\xff\xfe\x00bytes")  # not valid utf-8
    # Force read_file to raise on BadBus.
    from xxproject_maf.tools import context_collector as cc
    real_read = cc.read_file
    def fake_read(p, *a, **kw):
        if str(p).replace("\\", "/").endswith("BadBus.h"):
            raise UnicodeDecodeError("utf-8", b"", 0, 1, "boom")
        return real_read(p, *a, **kw)
    monkeypatch.setattr(cc, "read_file", fake_read)

    out = collect_public_api_context(tmp_path)
    assert "GoodBus.h" in out
    assert "// good" in out
    assert "BadBus.h" in out
    assert "[unreadable]" in out
