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


# --- V10.1 M3: script_writer-shape Lua artifact handling ---


def test_git_apply_writes_lua_under_assets_scripts(git_repo: Path):
    """Smoke that the GitApplyLayer files-path handles
    ``Assets/Scripts/<name>.lua`` correctly (script_writer specialist
    output shape). Specifically:

      - the .lua file is written under the project root with CRLF + UTF-8
      - the cmake list is NOT touched (lua isn't a C++ compile target;
        ``_normalize_to_cmake_relpath`` returns None for non-Gem paths)
      - the commit is made with the standard task-tag prefix

    This is V10.1 M3 wiring proof — no LLM, no Editor, just confirms
    the existing GitApplyLayer accepts script_writer-shape artifacts."""
    layer = GitApplyLayer(project_root=git_repo)
    lua_body = (
        "local Hello = {\n"
        "    Properties = {},\n"
        "}\n"
        "function Hello:OnActivate()\n"
        "    Debug.Log('[V10_M3_TEST]')\n"
        "end\n"
        "return Hello\n"
    )
    r = SpecialistResult(
        files=(("Assets/Scripts/Hello.lua", lua_body),),
        summary="add Hello.lua",
    )
    out = layer.apply(r, task_id="T_lua", attempt=1, max_attempts=5)
    assert out.ok, out.error
    target = git_repo / "Assets/Scripts/Hello.lua"
    assert target.exists()

    data = target.read_bytes()
    assert b"\r\n" in data, "ADR-008: .lua should be CRLF-encoded"
    assert not data.startswith(b"\xef\xbb\xbf"), "ADR-008: no UTF-8 BOM"
    assert b"V10_M3_TEST" in data

    # cmake list should NOT have been touched (no Gem/ paths in this commit).
    # The seed Gem/ dir has no xxproject_files.cmake → cmake_changed=False
    # automatically; assert by looking at the commit's diff stat.
    log = subprocess.run(
        ["git", "log", "-1", "--name-only", "--pretty="],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    files_in_commit = {ln.strip() for ln in log.stdout.splitlines() if ln.strip()}
    assert files_in_commit == {"Assets/Scripts/Hello.lua"}

    msg = subprocess.run(
        ["git", "log", "-1", "--pretty=%s"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    ).stdout
    assert "[maf-task: T_lua attempt 1/5]" in msg


def test_git_apply_lua_alongside_cpp_keeps_cmake_clean(git_repo: Path):
    """Mixed batch (script_writer + gameplay_programmer would never share
    one task in practice, but the apply layer must not let lua paths
    leak into the cmake list when Gem/ paths exist in the same batch)."""
    # Seed an xxproject_files.cmake so add_paths_to_cmake_list runs.
    cmake = git_repo / "Gem" / "xxproject_files.cmake"
    cmake.write_text(
        "set(FILES\n    Source/Existing.cpp\n)\n", encoding="utf-8",
    )
    subprocess.run(["git", "add", "Gem/xxproject_files.cmake"], cwd=git_repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "seed cmake"], cwd=git_repo, check=True)

    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(
            ("Gem/Source/NewCpp.cpp", "// new\n"),
            ("Assets/Scripts/Hello2.lua", "return {}\n"),
        ),
        summary="add cpp + lua",
    )
    out = layer.apply(r, task_id="T_mix", attempt=1, max_attempts=5)
    assert out.ok, out.error

    # Lua should NOT appear in cmake list.
    cmake_text = cmake.read_text(encoding="utf-8")
    assert "Hello2.lua" not in cmake_text
    assert "Assets/Scripts" not in cmake_text
    # Cpp file SHOULD appear (Gem/ stripped → Source/NewCpp.cpp).
    assert "Source/NewCpp.cpp" in cmake_text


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


# --- V8-hybrid: mcp_batch via file queue ---


import json as _json   # noqa: E402

from xxproject_maf.tools import scene_spec   # noqa: E402


def _write_pump_result(qdir: Path, task_id: str, attempt: int, *, ok: bool = True,
                       error: str | None = None) -> Path:
    """Helper: simulate Editor pump writing a result file."""
    result_dict = scene_spec.build_result_dict(
        task_id=task_id,
        attempt=attempt,
        spec_file=scene_spec.spec_filename(task_id, attempt),
        started_at="2026-05-03T00:00:00Z",
        completed_at="2026-05-03T00:00:01Z",
        ok=ok,
        error=error,
        batch_count=1,
        batch_failed_at=None if ok else 0,
        batch_op_results=[
            {"op_index": 0, "ok": ok, "result": {"entity_id": "12345", "name": "X"}}
            if ok else {"op_index": 0, "ok": False, "error": "simulated"}
        ],
        level_save_attempted=ok,
        level_save_ok=ok,
        level_name="First" if ok else None,
        level_save_error=None if ok else "skipped",
        self_verify_ok=ok,
        self_verify_expected_count=1,
        self_verify_found_count=1 if ok else 0,
        self_verify_missing=[] if ok else ["X"],
        scene_snapshot=[{"entity_id": "12345", "name": "X"}] if ok else [],
    )
    rp = qdir / scene_spec.result_filename(task_id, attempt)
    scene_spec.atomic_write_json(rp, result_dict)
    return rp


def test_apply_mcp_batch_writes_spec_and_waits_for_result(git_repo: Path, tmp_path: Path):
    """Spec is written; the layer polls; we pre-write a fake result; layer
    parses + commits Levels/ files."""
    qdir = tmp_path / "queue"
    qdir.mkdir()

    # Pre-stage a Levels/ file so git_status sees scene-tree changes
    (git_repo / "Levels" / "Test").mkdir(parents=True)
    (git_repo / "Levels" / "Test" / "Test.prefab").write_text("seed\n", encoding="utf-8")

    # Pre-write a successful result file BEFORE calling apply (poll catches it instantly)
    _write_pump_result(qdir, "T_mcp", 1, ok=True)

    layer = GitApplyLayer(
        project_root=git_repo,
        mcp_queue_dir=qdir,
        mcp_poll_interval_sec=0.05,
        mcp_poll_timeout_sec=2.0,
        mcp_announce=lambda s: None,
    )
    r = SpecialistResult(
        mcp_batch=({"tool": "entity_create", "args": {"name": "X"}},),
        summary="build X",
    )
    out = layer.apply(r, task_id="T_mcp", attempt=1, max_attempts=5)
    assert out.ok, out.error

    # Spec was written
    spec_path = qdir / "T_mcp.attempt1.spec.json"
    assert spec_path.exists()
    spec = _json.loads(spec_path.read_text(encoding="utf-8"))
    assert spec["task_id"] == "T_mcp"
    assert spec["mcp_batch"][0]["args"]["name"] == "X"
    assert spec["post_apply"]["self_verify"]["expected_entity_names"] == ["X"]

    # Levels/Test/Test.prefab got committed
    assert any(f.relative_path.startswith("Levels/") for f in out.files_written)
    assert out.commit_sha is not None


def test_apply_mcp_batch_pump_failure_returns_error(git_repo: Path, tmp_path: Path):
    """Pump reports ok=False → apply layer surfaces error, does NOT commit."""
    qdir = tmp_path / "queue"
    qdir.mkdir()
    _write_pump_result(qdir, "T_fail", 1, ok=False, error="batch op[0] failed: simulated")

    layer = GitApplyLayer(
        project_root=git_repo, mcp_queue_dir=qdir,
        mcp_poll_interval_sec=0.05, mcp_poll_timeout_sec=2.0,
        mcp_announce=lambda s: None,
    )
    r = SpecialistResult(
        mcp_batch=({"tool": "entity_create", "args": {"name": "X"}},),
        summary="x",
    )
    out = layer.apply(r, task_id="T_fail", attempt=1, max_attempts=5)
    assert out.ok is False
    assert "pump reported failure" in out.error
    assert "simulated" in out.error
    assert out.commit_sha is None


def test_apply_mcp_batch_timeout_when_no_result(git_repo: Path, tmp_path: Path):
    """No result file ever appears → poll times out → ApplyResult ok=False."""
    qdir = tmp_path / "queue"
    qdir.mkdir()

    layer = GitApplyLayer(
        project_root=git_repo, mcp_queue_dir=qdir,
        mcp_poll_interval_sec=0.05, mcp_poll_timeout_sec=0.2,
        mcp_announce=lambda s: None,
    )
    r = SpecialistResult(
        mcp_batch=({"tool": "entity_create", "args": {"name": "X"}},),
        summary="x",
    )
    out = layer.apply(r, task_id="T_timeout", attempt=1, max_attempts=5)
    assert out.ok is False
    assert "timeout" in out.error.lower()
    assert (qdir / "T_timeout.attempt1.spec.json").exists()    # spec was still written


def test_apply_mcp_batch_no_scene_changes_returns_ok_no_commit(git_repo: Path, tmp_path: Path):
    """Pump succeeded but git sees no Levels/Prefabs changes (e.g. batch
    was a no-op). Return ok=True with no commit — caller treats as
    successful task with empty file list."""
    qdir = tmp_path / "queue"
    qdir.mkdir()
    _write_pump_result(qdir, "T_noop", 1, ok=True)

    layer = GitApplyLayer(
        project_root=git_repo, mcp_queue_dir=qdir,
        mcp_poll_interval_sec=0.05, mcp_poll_timeout_sec=2.0,
        mcp_announce=lambda s: None,
    )
    r = SpecialistResult(
        mcp_batch=({"tool": "entity_create", "args": {"name": "X"}},),
        summary="x",
    )
    out = layer.apply(r, task_id="T_noop", attempt=1, max_attempts=5)
    assert out.ok is True
    assert out.commit_sha is None
    assert out.files_written == ()


def test_apply_mcp_batch_unparseable_result_returns_error(git_repo: Path, tmp_path: Path):
    qdir = tmp_path / "queue"
    qdir.mkdir()
    # Corrupt result file
    (qdir / "T_corrupt.attempt1.result.json").write_text("{garbage", encoding="utf-8")

    layer = GitApplyLayer(
        project_root=git_repo, mcp_queue_dir=qdir,
        mcp_poll_interval_sec=0.05, mcp_poll_timeout_sec=2.0,
        mcp_announce=lambda s: None,
    )
    r = SpecialistResult(
        mcp_batch=({"tool": "entity_create", "args": {"name": "X"}},),
        summary="x",
    )
    out = layer.apply(r, task_id="T_corrupt", attempt=1, max_attempts=5)
    assert out.ok is False
    assert "result" in out.error.lower()


def test_apply_mcp_batch_announce_callback_receives_messages(git_repo: Path, tmp_path: Path):
    """The announce callback is called with the human-readable instruction
    lines so tests can verify (or just silence) the output."""
    qdir = tmp_path / "queue"
    qdir.mkdir()
    _write_pump_result(qdir, "T_ann", 1, ok=True)
    captured: list[str] = []
    layer = GitApplyLayer(
        project_root=git_repo, mcp_queue_dir=qdir,
        mcp_poll_interval_sec=0.05, mcp_poll_timeout_sec=2.0,
        mcp_announce=captured.append,
    )
    layer.apply(
        SpecialistResult(mcp_batch=({"tool": "entity_create", "args": {"name": "X"}},), summary="x"),
        task_id="T_ann", attempt=1, max_attempts=5,
    )
    msg = "\n".join(captured)
    assert "T_ann" in msg
    assert "xxproject_mcp.pump" in msg
    # V9.10 D: announce includes reload_tools() in the suggested invocation
    # plus the parenthetical explaining when to skip it.
    assert "reload_tools()" in msg
    assert "skip it if you haven't touched" in msg


def test_apply_no_mcp_batch_uses_files_path_unchanged(git_repo: Path):
    """SpecialistResult without mcp_batch → existing files-write path runs.
    Sanity check that V8-hybrid routing didn't break source-file tasks."""
    layer = GitApplyLayer(project_root=git_repo)
    r = SpecialistResult(
        files=(("Gem/Source/Plain.h", "// hi\n"),),
        summary="add Plain",
    )
    out = layer.apply(r, task_id="T_files", attempt=1, max_attempts=5)
    assert out.ok, out.error
    assert (git_repo / "Gem/Source/Plain.h").exists()
