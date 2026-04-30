"""Tests for tools.uuid_dedupe (AZ_COMPONENT / AZ_RTTI UUID collision rewrite)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from xxproject_maf.tools.uuid_dedupe import (
    _UUID_DECL_RE,
    dedupe_uuids_in_files,
    scan_project_uuids,
)


_UUID_A = "A1B2C3D4-E5F6-4789-9012-3456789AB001"
_UUID_B = "B2C3D4E5-F6A7-4890-1234-56789ABCDEF1"
_UUID_C = "C3D4E5F6-A7B8-4901-2345-6789ABCDEF12"


def _component(name: str, uuid_str: str) -> str:
    return f'AZ_COMPONENT({name}, "{{{uuid_str}}}");'


def _rtti(name: str, uuid_str: str) -> str:
    return f'AZ_RTTI({name}, "{{{uuid_str}}}");'


# --- _UUID_DECL_RE ---


@pytest.mark.parametrize(
    "text,expected",
    [
        (_component("Foo", _UUID_A), _UUID_A),
        (_rtti("Foo", _UUID_A), _UUID_A),
        # Lowercase hex still parses.
        (_component("Foo", _UUID_A.lower()), _UUID_A.lower()),
        # Whitespace tolerance.
        (f'AZ_COMPONENT( Foo ,  "{{{_UUID_A}}}"  )', _UUID_A),
    ],
)
def test_regex_matches_canonical_forms(text: str, expected: str):
    m = _UUID_DECL_RE.search(text)
    assert m is not None
    assert m.group("uuid") == expected


@pytest.mark.parametrize(
    "text",
    [
        # AZ_RTTI with a TypeId constant — we deliberately skip this form.
        "AZ_RTTI(Foo, FooTypeId);",
        # Missing braces.
        f'AZ_COMPONENT(Foo, "{_UUID_A}");',
        # Wrong shape (not 8-4-4-4-12).
        'AZ_COMPONENT(Foo, "{ABCD}");',
        # Random other macro that happens to take a UUID.
        f'AZ_TYPE_INFO(Foo, "{{{_UUID_A}}}");',
    ],
)
def test_regex_skips_non_target_forms(text: str):
    assert _UUID_DECL_RE.search(text) is None


# --- scan_project_uuids ---


def test_scan_returns_uuids_from_existing_files(tmp_path: Path):
    src = tmp_path / "Gem" / "Source" / "Foo.h"
    src.parent.mkdir(parents=True)
    src.write_text(
        f"namespace XX {{\nclass Foo {{\n{_component('Foo', _UUID_A)}\n}};\n}}\n",
        encoding="utf-8",
    )
    inc = tmp_path / "Gem" / "Include" / "XXProject" / "FooBus.h"
    inc.parent.mkdir(parents=True)
    inc.write_text(f"{_rtti('FooReq', _UUID_B)}\n", encoding="utf-8")
    found = scan_project_uuids(tmp_path)
    assert found == {_UUID_A, _UUID_B}


def test_scan_missing_dirs_returns_empty(tmp_path: Path):
    """Fresh checkout with no Gem/ subtree at all → empty set, no crash."""
    found = scan_project_uuids(tmp_path)
    assert found == set()


def test_scan_normalizes_to_uppercase(tmp_path: Path):
    src = tmp_path / "Gem" / "Source" / "Foo.h"
    src.parent.mkdir(parents=True)
    src.write_text(_component("Foo", _UUID_A.lower()), encoding="utf-8")
    found = scan_project_uuids(tmp_path)
    assert found == {_UUID_A}  # uppercase canonical


def test_scan_ignores_unrelated_extensions(tmp_path: Path):
    """A .md or .py with a UUID-looking string shouldn't get pulled in."""
    src = tmp_path / "Gem" / "Source" / "doc.md"
    src.parent.mkdir(parents=True)
    src.write_text(_component("Foo", _UUID_A), encoding="utf-8")
    found = scan_project_uuids(tmp_path)
    assert found == set()


def test_scan_skips_az_rtti_constant_form(tmp_path: Path):
    """``AZ_RTTI(Name, NameTypeId)`` is the constant form — handled at the
    constant decl, not here. Don't pollute ``known`` with non-UUID text."""
    src = tmp_path / "Gem" / "Include" / "XXProject" / "Foo.h"
    src.parent.mkdir(parents=True)
    src.write_text(
        "AZ_RTTI(FooRequests, FooRequestsTypeId);\n", encoding="utf-8"
    )
    found = scan_project_uuids(tmp_path)
    assert found == set()


# --- dedupe_uuids_in_files ---


def test_dedupe_no_collisions_returns_unchanged():
    files = [("Gem/Source/Foo.h", _component("Foo", _UUID_A))]
    new_files, remaps = dedupe_uuids_in_files(files, known=set())
    assert new_files == files
    assert remaps == []


def test_dedupe_collision_with_project_assigns_new():
    """LLM-given UUID matches one already on disk → rewrite to fresh UUID."""
    files = [("Gem/Source/Foo.h", _component("Foo", _UUID_A))]
    known = {_UUID_A}
    new_files, remaps = dedupe_uuids_in_files(files, known=known)
    new_path, new_content = new_files[0]
    assert new_path == "Gem/Source/Foo.h"
    assert _UUID_A not in new_content, "stale UUID must be replaced"
    assert len(remaps) == 1
    rel, old, new = remaps[0]
    assert rel == "Gem/Source/Foo.h"
    assert old == _UUID_A
    # New UUID should be in the file content and uppercase canonical.
    assert new in new_content
    assert new == new.upper()
    # known is mutated to include the freshly allocated UUID.
    assert new in known


def test_dedupe_two_files_same_uuid_only_first_kept():
    """Two specs claim the same UUID. First wins, second gets rewritten —
    so within a single batch we never double-allocate."""
    files = [
        ("Gem/Source/A.h", _component("A", _UUID_A)),
        ("Gem/Source/B.h", _component("B", _UUID_A)),
    ]
    known: set[str] = set()
    new_files, remaps = dedupe_uuids_in_files(files, known=known)
    # First file unchanged.
    assert new_files[0][1] == files[0][1]
    # Second file's UUID rewritten.
    assert _UUID_A not in new_files[1][1]
    assert len(remaps) == 1
    assert remaps[0][0] == "Gem/Source/B.h"
    assert remaps[0][1] == _UUID_A


def test_dedupe_handles_az_rtti_match():
    files = [("Gem/Include/XXProject/FooBus.h", _rtti("FooReq", _UUID_A))]
    known = {_UUID_A}
    new_files, remaps = dedupe_uuids_in_files(files, known=known)
    assert _UUID_A not in new_files[0][1]
    assert len(remaps) == 1


def test_dedupe_mixed_az_component_and_az_rtti_in_same_file():
    """One file declares both an AZ_COMPONENT and an AZ_RTTI; both collide."""
    content = (
        "namespace XX {\n"
        f"class Foo {{ {_component('Foo', _UUID_A)} }};\n"
        f"class Bar {{ {_rtti('Bar', _UUID_B)} }};\n"
        "}\n"
    )
    files = [("Gem/Source/Mix.h", content)]
    known = {_UUID_A, _UUID_B}
    new_files, remaps = dedupe_uuids_in_files(files, known=known)
    assert _UUID_A not in new_files[0][1]
    assert _UUID_B not in new_files[0][1]
    assert len(remaps) == 2
    rel_a, old_a, new_a = remaps[0]
    rel_b, old_b, new_b = remaps[1]
    assert {old_a, old_b} == {_UUID_A, _UUID_B}
    assert new_a != new_b  # the two replacements aren't accidentally identical


def test_dedupe_no_uuid_decls_returns_unchanged():
    """Plain text file with no AZ_COMPONENT / AZ_RTTI → passthrough."""
    files = [("Gem/Source/Plain.cpp", "// nothing to see here\nvoid Foo() {}\n")]
    new_files, remaps = dedupe_uuids_in_files(files, known={_UUID_A})
    assert new_files == files
    assert remaps == []


def test_dedupe_remap_records_path_old_new():
    files = [("Gem/Source/A.h", _component("A", _UUID_A))]
    new_files, remaps = dedupe_uuids_in_files(files, known={_UUID_A})
    assert len(remaps) == 1
    rel, old, new = remaps[0]
    assert rel == "Gem/Source/A.h"
    assert old == _UUID_A
    # Sanity-check the new UUID matches our regex shape.
    assert re.match(
        r"^[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}$", new
    )


def test_dedupe_lowercase_input_collision_still_detected():
    """LLM gave the UUID in lowercase but it collides with our uppercase known set."""
    files = [("Gem/Source/A.h", _component("A", _UUID_A.lower()))]
    new_files, remaps = dedupe_uuids_in_files(files, known={_UUID_A})
    # Even though the input was lowercase, we should detect the collision
    # (we compare uppercase) and rewrite.
    assert _UUID_A.lower() not in new_files[0][1]
    assert len(remaps) == 1
