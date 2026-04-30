"""Tests for ApplyLayer (Fake + Git variants)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from xxproject_maf.supervisors.apply import (
    ApplyResult,
    FakeApplyLayer,
    GitApplyLayer,
    SpecFile,
)
from xxproject_maf.supervisors.specialist import SpecialistResult


# --- FakeApplyLayer ---


def test_fake_apply_records_results():
    fake = FakeApplyLayer()
    r1 = SpecialistResult(files=(("a.h", "A"), ("a.cpp", "A_impl")), summary="add A")
    out = fake.apply(r1, task_id="T1", attempt=1, max_attempts=5)
    assert out.ok
    assert len(out.files_written) == 2
    assert out.commit_sha is not None
    assert "[maf-task: T1 attempt 1/5]" in (out.commit_message or "")


def test_fake_apply_refusal_returns_failure():
    fake = FakeApplyLayer()
    r = SpecialistResult(ok=False, refusal_reason="too vague")
    out = fake.apply(r, task_id="T1", attempt=1, max_attempts=5)
    assert out.ok is False
    assert "too vague" in (out.error or "")


def test_fake_apply_no_files_no_commit():
    fake = FakeApplyLayer()
    out = fake.apply(SpecialistResult(), task_id="T1", attempt=1, max_attempts=5)
    assert out.ok
    assert out.commit_sha is None
    assert out.commit_message is None


def test_fake_apply_track_disk_writes(tmp_path: Path):
    fake = FakeApplyLayer(project_root=tmp_path, track_disk_writes=True)
    r = SpecialistResult(files=(("Gem/Source/X.h", "// X\n"),), summary="x")
    fake.apply(r, task_id="T1", attempt=1, max_attempts=5)
    assert (tmp_path / "Gem/Source/X.h").exists()
    data = (tmp_path / "Gem/Source/X.h").read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")


def test_fake_apply_normalizes_path_separators(tmp_path: Path):
    fake = FakeApplyLayer(project_root=tmp_path, track_disk_writes=False)
    r = SpecialistResult(files=((r"Gem\Source\X.h", "x"),))
    out = fake.apply(r, task_id="T1", attempt=1, max_attempts=5)
    assert out.files_written[0].relative_path == "Gem/Source/X.h"


def test_fake_apply_commit_marker_is_tracked():
    fake = FakeApplyLayer()
    out = fake.commit_marker("build OK", task_id="T1", attempt=1, kind="verify-result")
    assert out.ok
    assert out.commit_sha is not None
    assert "verify-result" in (out.commit_message or "")


def test_fake_apply_commit_marker_clean_flag_skips_commit():
    """marker_clean=True simulates GitApplyLayer's clean-tree skip path."""
    fake = FakeApplyLayer(marker_clean=True)
    out = fake.commit_marker("build OK", task_id="T1", attempt=1, kind="verify-result")
    assert out.ok
    assert out.commit_sha is None
    assert out.commit_message is None


def test_fake_apply_records_history():
    fake = FakeApplyLayer()
    fake.apply(SpecialistResult(files=(("a", "x"),), summary="s"), task_id="T1", attempt=1, max_attempts=5)
    fake.commit_marker("vr", task_id="T1", attempt=1)
    assert len(fake.applied) == 2


# --- GitApplyLayer (real git, gated on `git` on PATH) ---


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    if not shutil.which("git"):
        pytest.skip("git not on PATH")
    cwd = tmp_path / "repo"
    cwd.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=cwd, check=True)
    subprocess.run(["git", "config", "user.email", "x@x"], cwd=cwd, check=True)
    subprocess.run(["git", "config", "user.name", "x"], cwd=cwd, check=True)
    subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=cwd, check=True)
    (cwd / "README.md").write_text("seed\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=cwd, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "seed"], cwd=cwd, check=True)
    (cwd / "Gem").mkdir()
    return cwd


def test_git_apply_writes_and_commits(git_repo: Path):
    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(("Gem/Source/Foo.h", "// foo\n"), ("Gem/Source/Foo.cpp", "// impl\n")),
        summary="add Foo",
    )
    out = layer.apply(r, task_id="T_git", attempt=1, max_attempts=5)
    assert out.ok, out.error
    assert (git_repo / "Gem/Source/Foo.h").exists()
    assert out.commit_sha is not None
    # CRLF + no BOM (ADR-008).
    data = (git_repo / "Gem/Source/Foo.h").read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")
    # Commit message has the ADR-007 prefix.
    log = subprocess.run(["git", "log", "-1", "--pretty=%s"], cwd=git_repo, capture_output=True, text=True, check=True)
    assert "[maf-task: T_git attempt 1/5]" in log.stdout


def test_git_apply_refusal_does_not_touch_repo(git_repo: Path):
    layer = GitApplyLayer(project_root=git_repo)
    head_before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    out = layer.apply(
        SpecialistResult(ok=False, refusal_reason="cannot proceed"),
        task_id="T_ref", attempt=1, max_attempts=5,
    )
    assert out.ok is False
    assert "cannot proceed" in (out.error or "")
    head_after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert head_before == head_after


def test_git_apply_marker_skips_when_tree_clean(git_repo: Path):
    """Clean working tree -> no commit (no 'file list is empty' commits).
    The marker call still returns ok=True so the controller proceeds, but
    commit_sha is None to signal nothing was recorded."""
    layer = GitApplyLayer(project_root=git_repo)
    head_before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    out = layer.commit_marker("verify pass", task_id="T_m", attempt=1, kind="verify-result")
    assert out.ok, out.error
    assert out.commit_sha is None
    assert out.commit_message is None
    head_after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert head_before == head_after, "marker on clean tree must NOT advance HEAD"


def test_git_apply_marker_commits_when_real_changes_present(git_repo: Path):
    """Modified tracked file -> marker commits it; HEAD advances."""
    (git_repo / "README.md").write_text("changed seed\n", encoding="utf-8")
    layer = GitApplyLayer(project_root=git_repo)
    head_before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    out = layer.commit_marker("verify pass with edits", task_id="T_m", attempt=1, kind="verify-result")
    assert out.ok, out.error
    assert out.commit_sha is not None
    assert "[maf-task: T_m attempt 1 verify-result]" in (out.commit_message or "")
    head_after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert head_before != head_after


def test_git_apply_marker_ignores_untracked_only(git_repo: Path):
    """Only untracked files in the tree → still skip; we don't pull random
    scratch files into the audit chain."""
    (git_repo / "scratch.tmp").write_text("nope", encoding="utf-8")
    layer = GitApplyLayer(project_root=git_repo)
    head_before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    out = layer.commit_marker("verify pass (only untracked)", task_id="T_u", attempt=1, kind="verify-result")
    assert out.ok
    assert out.commit_sha is None
    head_after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert head_before == head_after


def test_git_apply_no_files_returns_ok_without_commit(git_repo: Path):
    layer = GitApplyLayer(project_root=git_repo)
    out = layer.apply(SpecialistResult(), task_id="T_e", attempt=1, max_attempts=5)
    assert out.ok
    assert out.commit_sha is None


# --- cmake auto-maintenance integration ---


_BASELINE_CMAKE = """\
set(FILES
    Source/XXProjectSystemComponent.cpp
    Source/XXProjectSystemComponent.h
)
"""


def _seed_cmake(repo: Path) -> Path:
    cmake = repo / "Gem" / "xxproject_files.cmake"
    cmake.write_text(_BASELINE_CMAKE, encoding="utf-8")
    subprocess.run(["git", "add", "Gem/xxproject_files.cmake"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "seed cmake"], cwd=repo, check=True)
    return cmake


def test_git_apply_auto_adds_new_files_to_cmake(git_repo: Path):
    """New .h/.cpp under Gem/ should appear in xxproject_files.cmake AND
    land in the same task commit as the source files."""
    cmake = _seed_cmake(git_repo)
    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(
            ("Gem/Source/Stats/StaminaComponent.h", "// h\n"),
            ("Gem/Source/Stats/StaminaComponent.cpp", "// cpp\n"),
            ("Gem/Include/XXProject/StaminaBus.h", "// bus\n"),
        ),
        summary="add Stamina",
    )
    out = layer.apply(r, task_id="T_cmake", attempt=1, max_attempts=5)
    assert out.ok, out.error
    text = cmake.read_text(encoding="utf-8")
    for entry in (
        "Source/Stats/StaminaComponent.h",
        "Source/Stats/StaminaComponent.cpp",
        "Include/XXProject/StaminaBus.h",
    ):
        assert entry in text, f"{entry!r} missing from cmake list"
    # cmake update lives in the SAME commit as the source files (one task = one state).
    log = subprocess.run(
        ["git", "show", "--name-only", "--pretty=", "HEAD"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    files_in_commit = {line.strip() for line in log.stdout.splitlines() if line.strip()}
    assert "Gem/xxproject_files.cmake" in files_in_commit
    assert "Gem/Source/Stats/StaminaComponent.h" in files_in_commit


def test_git_apply_skips_cmake_update_for_out_of_scope_paths(git_repo: Path):
    """Design docs / lua / python tests must NOT be added to xxproject_files.cmake."""
    cmake = _seed_cmake(git_repo)
    before = cmake.read_text(encoding="utf-8")
    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(
            ("maf/design/balance/M1.md", "doc\n"),
        ),
        summary="add design doc",
    )
    out = layer.apply(r, task_id="T_doc", attempt=1, max_attempts=5)
    assert out.ok, out.error
    after = cmake.read_text(encoding="utf-8")
    assert before == after, "cmake list must be untouched for out-of-scope paths"
    log = subprocess.run(
        ["git", "show", "--name-only", "--pretty=", "HEAD"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    files_in_commit = {line.strip() for line in log.stdout.splitlines() if line.strip()}
    assert "Gem/xxproject_files.cmake" not in files_in_commit
    assert "maf/design/balance/M1.md" in files_in_commit


def test_git_apply_no_cmake_update_when_paths_already_listed(git_repo: Path):
    """Re-writing a file that's already in cmake list shouldn't bump cmake."""
    cmake = _seed_cmake(git_repo)
    before = cmake.read_text(encoding="utf-8")
    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(
            ("Gem/Source/XXProjectSystemComponent.cpp", "// updated impl\n"),
        ),
        summary="touch existing",
    )
    out = layer.apply(r, task_id="T_existing", attempt=1, max_attempts=5)
    assert out.ok, out.error
    after = cmake.read_text(encoding="utf-8")
    assert before == after
    log = subprocess.run(
        ["git", "show", "--name-only", "--pretty=", "HEAD"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    files_in_commit = {line.strip() for line in log.stdout.splitlines() if line.strip()}
    assert "Gem/xxproject_files.cmake" not in files_in_commit


def test_git_apply_works_when_cmake_file_missing(git_repo: Path):
    """If xxproject_files.cmake doesn't exist (e.g. a fresh repo without
    the seed cmake), apply must still succeed for the source files. We
    don't auto-create the cmake file — that's owned by gem scaffolding."""
    layer = GitApplyLayer(project_root=git_repo)
    assert not (git_repo / "Gem" / "xxproject_files.cmake").exists()
    r = SpecialistResult(
        files=(("Gem/Source/Solo.h", "// solo\n"),),
        summary="add solo",
    )
    out = layer.apply(r, task_id="T_nocmake", attempt=1, max_attempts=5)
    assert out.ok, out.error
    assert out.commit_sha is not None


# --- AZ_COMPONENT / AZ_RTTI UUID dedupe integration ---


_UUID_X = "AABBCCDD-EEFF-4011-8022-334455667788"
_UUID_Y = "11223344-5566-4778-8990-AABBCCDDEEFF"


def _seed_existing_component(repo: Path, name: str, uuid_str: str) -> Path:
    """Drop a baseline header into Gem/Source/ that registers ``uuid_str``."""
    src = repo / "Gem" / "Source" / f"{name}.h"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text(
        f'#pragma once\nclass {name} {{\n  AZ_COMPONENT({name}, "{{{uuid_str}}}");\n}};\n',
        encoding="utf-8",
    )
    subprocess.run(["git", "add", str(src.relative_to(repo))], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"seed {name}"], cwd=repo, check=True)
    return src


def test_git_apply_rewrites_uuid_collision_with_existing_project(git_repo: Path):
    """LLM picks a UUID that's already in Gem/ → apply must rewrite it before
    the file lands. New UUID appears in committed file + ``uuid_remap`` log."""
    _seed_existing_component(git_repo, "Existing", _UUID_X)
    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(
            (
                "Gem/Source/Combat/Newcomer.h",
                f'#pragma once\nclass Newcomer {{\n  AZ_COMPONENT(Newcomer, "{{{_UUID_X}}}");\n}};\n',
            ),
        ),
        summary="add Newcomer (will collide)",
    )
    out = layer.apply(r, task_id="T_dedupe", attempt=1, max_attempts=5)
    assert out.ok, out.error
    assert len(out.uuid_remap) == 1
    rel, old, new = out.uuid_remap[0]
    assert rel == "Gem/Source/Combat/Newcomer.h"
    assert old == _UUID_X
    assert new != _UUID_X
    text = (git_repo / "Gem/Source/Combat/Newcomer.h").read_text(encoding="utf-8")
    assert _UUID_X not in text  # stale UUID must be gone from disk
    assert new in text


def test_git_apply_no_remap_when_uuids_unique(git_repo: Path):
    """LLM-given UUIDs don't collide → file lands unchanged, ``uuid_remap`` empty."""
    _seed_existing_component(git_repo, "Existing", _UUID_X)
    layer = GitApplyLayer(project_root=git_repo)
    pristine = (
        f'#pragma once\nclass Fresh {{\n  AZ_COMPONENT(Fresh, "{{{_UUID_Y}}}");\n}};\n'
    )
    r = SpecialistResult(
        files=(("Gem/Source/Combat/Fresh.h", pristine),),
        summary="add Fresh (unique UUID)",
    )
    out = layer.apply(r, task_id="T_unique", attempt=1, max_attempts=5)
    assert out.ok, out.error
    assert out.uuid_remap == ()
    text = (git_repo / "Gem/Source/Combat/Fresh.h").read_text(encoding="utf-8")
    assert _UUID_Y in text  # LLM's choice respected when not colliding


def test_git_apply_dedupes_intra_batch_uuid_reuse(git_repo: Path):
    """Two specs in the same batch claim the same UUID. First wins, second
    gets rewritten — never two distinct types with the same UUID on disk."""
    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(
            (
                "Gem/Source/Combat/A.h",
                f'#pragma once\nclass A {{\n  AZ_COMPONENT(A, "{{{_UUID_X}}}");\n}};\n',
            ),
            (
                "Gem/Source/Combat/B.h",
                f'#pragma once\nclass B {{\n  AZ_COMPONENT(B, "{{{_UUID_X}}}");\n}};\n',
            ),
        ),
        summary="add A and B (intra-batch collision)",
    )
    out = layer.apply(r, task_id="T_intra", attempt=1, max_attempts=5)
    assert out.ok, out.error
    # First file unchanged, second rewritten.
    assert len(out.uuid_remap) == 1
    rel, old, _ = out.uuid_remap[0]
    assert rel == "Gem/Source/Combat/B.h"
    assert old == _UUID_X
    a_text = (git_repo / "Gem/Source/Combat/A.h").read_text(encoding="utf-8")
    b_text = (git_repo / "Gem/Source/Combat/B.h").read_text(encoding="utf-8")
    assert _UUID_X in a_text
    assert _UUID_X not in b_text
