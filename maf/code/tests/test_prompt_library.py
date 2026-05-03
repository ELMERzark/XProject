"""Tests for prompt_library (filesystem-backed L3 specialist factory)."""
from __future__ import annotations

from pathlib import Path

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.supervisors import (
    DomainLead,
    LLMSpecialist,
    build_domain_lead,
    build_specialist_registry,
    load_prompts,
)


# --- load_prompts ---


def test_load_prompts_reads_md_files(tmp_path: Path):
    (tmp_path / "alpha.md").write_text("alpha persona\n", encoding="utf-8")
    (tmp_path / "beta.md").write_text("beta persona\n", encoding="utf-8")
    out = load_prompts(tmp_path)
    assert set(out.keys()) == {"alpha", "beta"}
    assert out["alpha"] == "alpha persona"
    assert out["beta"] == "beta persona"


def test_load_prompts_skips_underscore_and_dot_prefixes(tmp_path: Path):
    (tmp_path / "_README.md").write_text("# readme", encoding="utf-8")
    (tmp_path / ".hidden.md").write_text("hidden", encoding="utf-8")
    (tmp_path / "real.md").write_text("real", encoding="utf-8")
    out = load_prompts(tmp_path)
    assert set(out.keys()) == {"real"}


def test_load_prompts_skips_non_md_files(tmp_path: Path):
    (tmp_path / "real.md").write_text("real", encoding="utf-8")
    (tmp_path / "data.json").write_text("{}", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("notes", encoding="utf-8")
    out = load_prompts(tmp_path)
    assert set(out.keys()) == {"real"}


def test_load_prompts_skips_subdirs(tmp_path: Path):
    sub = tmp_path / "subdir"
    sub.mkdir()
    (sub / "nested.md").write_text("nested", encoding="utf-8")
    (tmp_path / "top.md").write_text("top", encoding="utf-8")
    out = load_prompts(tmp_path)
    assert set(out.keys()) == {"top"}


def test_load_prompts_missing_dir_returns_empty():
    assert load_prompts(Path("/nonexistent/path/whatever")) == {}


def test_load_prompts_dir_is_a_file_returns_empty(tmp_path: Path):
    f = tmp_path / "file.md"
    f.write_text("x", encoding="utf-8")
    assert load_prompts(f) == {}


def test_load_prompts_empty_files_skipped(tmp_path: Path):
    (tmp_path / "empty.md").write_text("   \n", encoding="utf-8")
    (tmp_path / "real.md").write_text("real", encoding="utf-8")
    out = load_prompts(tmp_path)
    assert set(out.keys()) == {"real"}


def test_load_prompts_strips_trailing_whitespace(tmp_path: Path):
    (tmp_path / "x.md").write_text("text\n\n\n", encoding="utf-8")
    out = load_prompts(tmp_path)
    assert out["x"] == "text"


def test_load_prompts_default_dir_uses_paths_constant(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    try:
        prompts_dir = _paths.PROMPTS_DIR
        prompts_dir.mkdir(parents=True, exist_ok=True)
        (prompts_dir / "z.md").write_text("zee", encoding="utf-8")
        out = load_prompts()  # no arg → default
        assert "z" in out
        assert out["z"] == "zee"
    finally:
        monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
        _paths.reload_from_env()


# --- build_specialist_registry ---


def test_registry_has_one_specialist_per_role():
    prompts = {"a": "you are A", "b": "you are B"}
    registry = build_specialist_registry(prompts)
    assert set(registry.keys()) == {"a", "b"}
    assert all(isinstance(v, LLMSpecialist) for v in registry.values())


def test_registry_specialist_role_field_holds_prompt_text():
    prompts = {"gameplay_programmer": "you are a gameplay programmer"}
    registry = build_specialist_registry(prompts)
    assert registry["gameplay_programmer"].role == "you are a gameplay programmer"


def test_registry_forwards_llm_config():
    prompts = {"a": "x"}
    registry = build_specialist_registry(
        prompts,
        model="custom-model",
        max_tokens=2048,
        temperature=0.5,
    )
    s = registry["a"]
    assert s.model == "custom-model"
    assert s.max_tokens == 2048
    assert s.temperature == 0.5


def test_registry_empty_prompts_returns_empty_dict():
    assert build_specialist_registry({}) == {}


def test_registry_audit_dir_propagates(tmp_path: Path):
    custom = tmp_path / "audit"
    registry = build_specialist_registry({"a": "x"}, audit_dir=custom)
    assert registry["a"].audit_dir == custom


# --- V9.1 scene_snapshot_roles ---


def test_registry_default_enables_snapshot_for_level_designer():
    registry = build_specialist_registry({
        "level_designer": "ld persona",
        "cpp_writer": "cpp persona",
    })
    assert registry["level_designer"].inject_scene_snapshot is True
    assert registry["cpp_writer"].inject_scene_snapshot is False


def test_registry_explicit_snapshot_roles_override_default():
    registry = build_specialist_registry(
        {"level_designer": "ld", "doc_writer": "doc"},
        scene_snapshot_roles=("doc_writer",),
    )
    assert registry["level_designer"].inject_scene_snapshot is False
    assert registry["doc_writer"].inject_scene_snapshot is True


def test_registry_empty_snapshot_roles_disables_for_all():
    registry = build_specialist_registry(
        {"level_designer": "ld"},
        scene_snapshot_roles=(),
    )
    assert registry["level_designer"].inject_scene_snapshot is False


# --- build_domain_lead ---


def test_build_domain_lead_loads_prompts_into_dispatcher(tmp_path: Path):
    (tmp_path / "alpha.md").write_text("alpha persona", encoding="utf-8")
    (tmp_path / "beta.md").write_text("beta persona", encoding="utf-8")
    lead = build_domain_lead(prompts_dir=tmp_path, default_role="alpha")
    assert isinstance(lead, DomainLead)
    assert set(lead.known_roles()) == {"alpha", "beta"}
    assert lead.default_role == "alpha"


def test_build_domain_lead_empty_dir_returns_empty_dispatcher(tmp_path: Path):
    lead = build_domain_lead(prompts_dir=tmp_path)
    assert lead.known_roles() == ()


def test_build_domain_lead_each_specialist_carries_its_role_prompt(tmp_path: Path):
    (tmp_path / "alpha.md").write_text("alpha persona", encoding="utf-8")
    (tmp_path / "beta.md").write_text("beta persona", encoding="utf-8")
    lead = build_domain_lead(prompts_dir=tmp_path)
    alpha_specialist = lead.specialists["alpha"]
    beta_specialist = lead.specialists["beta"]
    assert isinstance(alpha_specialist, LLMSpecialist)
    assert alpha_specialist.role == "alpha persona"
    assert beta_specialist.role == "beta persona"


# --- real prompts/ directory ---


def test_real_prompts_directory_loads_8_roles():
    """The shipped prompt library should expose the 8 documented roles."""
    out = load_prompts()  # default points at maf/code/prompts/
    expected = {
        "generic",
        "gameplay_programmer",
        "engine_integration",
        "system_designer",
        "level_designer",
        "test_writer",
        "script_writer",
        "doc_writer",
    }
    assert expected.issubset(set(out.keys())), (
        f"missing roles: {expected - set(out.keys())}"
    )
    # README itself is skipped.
    assert "_README" not in out
    assert "README" not in out


def test_real_prompts_have_non_trivial_bodies():
    out = load_prompts()
    for role, body in out.items():
        # Every shipped prompt should be at least 80 chars (a few sentences).
        assert len(body) >= 80, f"role {role!r} prompt is too short: {len(body)} chars"


def test_real_build_domain_lead_uses_default_role_in_library():
    lead = build_domain_lead(default_role="generic")
    # If prompts/generic.md is present, default lookup should resolve.
    if "generic" in lead.known_roles():
        assert lead.default_role == "generic"


# --- V7: role-aware max_tokens overrides ---


def test_default_role_max_tokens_assigns_bigger_budget_to_test_writer():
    """V7: test_writer / doc_writer / system_designer get bigger max_tokens
    by default because their natural output bursts past 4096 (V6 stress smoke
    saw test_writer hit cap × 3 attempts, all truncated)."""
    from xxproject_maf.supervisors.prompt_library import DEFAULT_ROLE_MAX_TOKENS
    prompts = {
        "test_writer": "test_writer persona",
        "doc_writer": "doc_writer persona",
        "system_designer": "system_designer persona",
        "gameplay_programmer": "gameplay_programmer persona",
    }
    reg = build_specialist_registry(prompts, max_tokens=4096)
    assert reg["test_writer"].max_tokens == DEFAULT_ROLE_MAX_TOKENS["test_writer"]
    assert reg["doc_writer"].max_tokens == DEFAULT_ROLE_MAX_TOKENS["doc_writer"]
    assert reg["system_designer"].max_tokens == DEFAULT_ROLE_MAX_TOKENS["system_designer"]
    assert reg["test_writer"].max_tokens > 4096   # actually bigger than default
    # Roles with no override fall back to the global ``max_tokens``.
    assert reg["gameplay_programmer"].max_tokens == 4096


def test_max_tokens_by_role_caller_override_wins():
    """Caller-provided ``max_tokens_by_role`` takes precedence over defaults."""
    prompts = {
        "test_writer": "test_writer persona",
        "gameplay_programmer": "gameplay_programmer persona",
    }
    reg = build_specialist_registry(
        prompts,
        max_tokens=4096,
        max_tokens_by_role={"gameplay_programmer": 16384, "test_writer": 2048},
    )
    assert reg["test_writer"].max_tokens == 2048
    assert reg["gameplay_programmer"].max_tokens == 16384


def test_max_tokens_by_role_empty_dict_disables_defaults():
    """Passing ``max_tokens_by_role={}`` opts out of DEFAULT_ROLE_MAX_TOKENS
    entirely — every specialist gets the global ``max_tokens``."""
    prompts = {
        "test_writer": "test_writer persona",
        "doc_writer": "doc_writer persona",
    }
    reg = build_specialist_registry(prompts, max_tokens=4096, max_tokens_by_role={})
    assert reg["test_writer"].max_tokens == 4096
    assert reg["doc_writer"].max_tokens == 4096


def test_build_domain_lead_propagates_role_max_tokens(tmp_path: Path):
    (tmp_path / "test_writer.md").write_text("test_writer persona body" * 5, encoding="utf-8")
    (tmp_path / "gameplay_programmer.md").write_text("gameplay persona body" * 5, encoding="utf-8")
    lead = build_domain_lead(prompts_dir=tmp_path, max_tokens=4096)
    # test_writer picked up the V7 override (8192 default), gameplay didn't.
    assert lead.specialists["test_writer"].max_tokens > 4096
    assert lead.specialists["gameplay_programmer"].max_tokens == 4096
