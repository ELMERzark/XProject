"""Tests for LLMSpecialist (LLM-driven specialist).

Strategy: same mock-client shape as test_llm.py + test_design_consistency.
Coverage:
  - happy path produces well-formed SpecialistResult
  - LLM transport / empty / non-JSON / wrong-shape paths all fold into
    refusal with specific reasons
  - prompt content (role / task / prior_errors / output format)
  - audit dump landing
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import VerifyKind
from xxproject_maf.supervisors import LLMSpecialist
from xxproject_maf.supervisors.specialist import AttemptContext
from xxproject_maf.verifiers.base import VerifyOutcome


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


# --- mock LLM client (same shape as openai SDK) ---


@dataclass
class _Msg:
    content: str


@dataclass
class _Choice:
    message: _Msg
    finish_reason: str = "stop"


@dataclass
class _Resp:
    choices: list[_Choice]
    usage: Any = None


class _Completions:
    def __init__(self, *, response=None, exc=None, capture=None):
        self._response = response
        self._exc = exc
        self.capture = capture if capture is not None else {}

    def create(self, **kwargs):
        self.capture.update(kwargs)
        if self._exc is not None:
            raise self._exc
        return self._response


def _client(
    *,
    content: str = "",
    exc: Exception | None = None,
    finish_reason: str = "stop",
) -> Any:
    response = _Resp(
        choices=[_Choice(message=_Msg(content=content), finish_reason=finish_reason)]
    )
    capture: dict = {}
    return type("C", (), {
        "chat": type("Chat", (), {
            "completions": _Completions(response=response, exc=exc, capture=capture),
        })(),
        "_capture": capture,
    })()


def _ctx(
    *,
    task_id: str = "T1",
    attempt: int = 1,
    prior_errors: tuple[str, ...] = (),
    prior_outcomes: tuple[VerifyOutcome, ...] = (),
    description: str = "",
    feature_text: str = "",
    public_api_snapshot: str = "",
) -> AttemptContext:
    return AttemptContext(
        task_id=task_id,
        task_title="implement Player movement",
        task_description=description or "implement Player movement",
        attempt=attempt,
        max_attempts=5,
        prior_errors=prior_errors,
        prior_outcomes=prior_outcomes,
        feature_id="F1",
        feature_text=feature_text,
        public_api_snapshot=public_api_snapshot,
    )


# --- happy path ---


def test_happy_path_parses_well_formed_response():
    payload = {
        "summary": "add Player.h",
        "ok": True,
        "files": [
            {"path": "Gem/Source/CoreLoop/Player.h", "content": "// header\n"},
            {"path": "Gem/Source/CoreLoop/Player.cpp", "content": "// impl\n"},
        ],
    }
    content = "```json\n" + json.dumps(payload) + "\n```"
    spec = LLMSpecialist(llm_client=_client(content=content)).produce_spec(_ctx())
    assert spec.ok is True
    assert spec.summary == "add Player.h"
    assert spec.file_count == 2
    paths = [f[0] for f in spec.files]
    assert "Gem/Source/CoreLoop/Player.h" in paths
    assert "Gem/Source/CoreLoop/Player.cpp" in paths


def test_happy_path_balanced_json_no_fence():
    payload = {"ok": True, "summary": "x", "files": [{"path": "a.h", "content": "x"}]}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok
    assert spec.file_count == 1


def test_normalizes_path_separators():
    payload = {"ok": True, "summary": "s", "files": [
        {"path": r"Gem\Source\X.h", "content": "x"},
        {"path": "./Gem/Source/Y.h", "content": "y"},
    ]}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    paths = [f[0] for f in spec.files]
    assert "Gem/Source/X.h" in paths
    assert "Gem/Source/Y.h" in paths


def test_empty_files_list_is_legal():
    payload = {"ok": True, "summary": "no code needed", "files": []}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok
    assert spec.file_count == 0


# --- explicit refusal ---


def test_explicit_refusal_passes_through():
    payload = {"ok": False, "summary": "task too vague", "refusal_reason": "need more detail", "files": []}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is False
    assert "need more detail" in spec.refusal_reason


def test_refusal_falls_back_to_summary_when_no_reason_field():
    payload = {"ok": False, "summary": "blocked on missing dep"}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is False
    assert "blocked on missing dep" in spec.refusal_reason


# --- error paths ---


def test_llm_transport_error_becomes_refusal():
    import socket
    spec = LLMSpecialist(llm_client=_client(exc=socket.timeout("net down"))).produce_spec(_ctx())
    assert spec.ok is False
    assert "net down" in spec.refusal_reason
    assert "LLM call failed" in spec.refusal_reason


def test_empty_response_becomes_refusal():
    spec = LLMSpecialist(llm_client=_client(content="")).produce_spec(_ctx())
    assert spec.ok is False
    assert "LLM call failed" in spec.refusal_reason


def test_non_json_response_becomes_refusal():
    spec = LLMSpecialist(llm_client=_client(content="here is some prose with no json")).produce_spec(_ctx())
    assert spec.ok is False
    assert "valid JSON" in spec.refusal_reason


def test_unescaped_quotes_in_cpp_content_recovered_via_leniency():
    """The smoke 2 case: LLM emits a .cpp body containing ``#include "Foo.h"``
    without escaping the inner quotes. Strict json.loads fails; the lenient
    pass should recover, and the SpecialistResult should hold the correct
    file content with double quotes intact."""
    raw_response = (
        '```json\n'
        '{\n'
        '  "summary": "Implement Foo with include",\n'
        '  "ok": true,\n'
        '  "files": [\n'
        '    {\n'
        '      "path": "Gem/Source/X/Foo.cpp",\n'
        '      "content": "#include "Foo.h"\\nint main(){return 0;}"\n'
        '    }\n'
        '  ]\n'
        '}\n'
        '```'
    )
    spec = LLMSpecialist(llm_client=_client(content=raw_response)).produce_spec(_ctx())
    assert spec.ok is True, spec.refusal_reason
    assert spec.summary == "Implement Foo with include"
    assert spec.file_count == 1
    path, content = spec.files[0]
    assert path == "Gem/Source/X/Foo.cpp"
    assert '#include "Foo.h"' in content
    assert "int main()" in content


def test_top_level_array_becomes_refusal():
    spec = LLMSpecialist(llm_client=_client(content="[1, 2, 3]")).produce_spec(_ctx())
    assert spec.ok is False
    assert "object" in spec.refusal_reason


def test_missing_ok_field_becomes_refusal():
    payload = {"summary": "x", "files": [{"path": "a", "content": "b"}]}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is False
    assert "ok" in spec.refusal_reason


def test_files_not_list_becomes_refusal():
    payload = {"ok": True, "summary": "s", "files": "Gem/X.h"}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is False
    assert "list" in spec.refusal_reason


def test_partially_invalid_files_drops_bad_keeps_good():
    payload = {
        "ok": True,
        "summary": "s",
        "files": [
            {"path": "Gem/A.h", "content": "ok"},        # good
            {"content": "no path"},                       # bad: no path
            "not a dict",                                  # bad: not dict
            {"path": "Gem/B.h", "content": "ok"},        # good
        ],
    }
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is True
    assert spec.file_count == 2


def test_all_files_invalid_becomes_refusal():
    payload = {
        "ok": True,
        "summary": "s",
        "files": [
            {"content": "no path"},
            "not a dict",
        ],
    }
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is False
    assert "all files[] entries invalid" in spec.refusal_reason


# --- prompt content ---


def test_user_prompt_includes_task_and_feature():
    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(llm_client=client).produce_spec(
        _ctx(description="implement WASD movement", feature_text="做一个 cube 主角")
    )
    sent = client._capture
    user_msg = next(m for m in sent["messages"] if m["role"] == "user")
    assert "implement WASD movement" in user_msg["content"]
    assert "做一个 cube 主角" in user_msg["content"]
    assert "Attempt 1 of 5" in user_msg["content"]


def test_user_prompt_includes_public_api_snapshot_when_provided():
    """v6 cross-task context: if TaskController hands us a non-empty snapshot,
    its body must reach the user prompt verbatim so the LLM sees real signatures."""
    snapshot = (
        "### Existing public API headers\n"
        "Call into them by exact name and signature.\n"
        "\n"
        "--- Gem/Include/XXProject/StaminaBus.h ---\n"
        "virtual bool SpendStamina(float amount) = 0;\n"
    )
    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(llm_client=client).produce_spec(_ctx(public_api_snapshot=snapshot))
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "SpendStamina" in user_msg["content"]
    assert "StaminaBus.h" in user_msg["content"]
    # The "call into them by exact name" instruction in the closer must be present
    # so the LLM is reminded to respect the snapshot, not invent.
    assert "exact" in user_msg["content"].lower()


def test_user_prompt_omits_snapshot_section_when_empty():
    """Empty snapshot (fresh project, no public API yet) → don't add the section."""
    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(llm_client=client).produce_spec(_ctx(public_api_snapshot=""))
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "Existing public API headers" not in user_msg["content"]


# --- V9.1 scene snapshot injection ---


def _write_snapshot_for_inject(tmp_path):
    """Drop a valid scene snapshot at the project-relative path the
    reader will look for. ``tmp_path`` is the (mocked) project root."""
    import json
    from xxproject_maf.tools.scene_snapshot import SCENE_SNAPSHOT_RELATIVE_PATH
    target = tmp_path.joinpath(*SCENE_SNAPSHOT_RELATIVE_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "snapshot_format": "scene_snapshot/v1",
        "written_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc,
        ).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "writer_pid": 1,
        "ok": True,
        "error": None,
        "scene": {
            "snapshot_at": "...",
            "level": {"name": "First", "path": "Levels/First"},
            "entity_count": 1,
            "truncated": False,
            "entities": [{
                "entity_id": "10",
                "name": "M6c_Spawn",
                "transform": {"position": [0, 0, 0], "rotation_euler": [0, 0, 0], "scale": 1.0},
                "components": ["TransformComponent", "MeshComponent"],
            }],
        },
    }
    target.write_text(json.dumps(payload), encoding="utf-8")


def test_user_prompt_inject_disabled_by_default(tmp_path, monkeypatch):
    """Default LLMSpecialist (no inject_scene_snapshot=True) ignores the
    snapshot file even if it exists."""
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    from xxproject_maf import paths as p
    p.reload_from_env()
    _write_snapshot_for_inject(tmp_path)

    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(llm_client=client).produce_spec(_ctx())
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "Scene snapshot" not in user_msg["content"]
    assert "M6c_Spawn" not in user_msg["content"]


def test_user_prompt_includes_scene_snapshot_when_enabled(tmp_path, monkeypatch):
    """LLMSpecialist with inject_scene_snapshot=True reads the snapshot
    file and adds rendered entity list to user prompt."""
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    from xxproject_maf import paths as p
    p.reload_from_env()
    _write_snapshot_for_inject(tmp_path)

    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(
        llm_client=client, inject_scene_snapshot=True,
    ).produce_spec(_ctx())
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "Scene snapshot" in user_msg["content"]
    assert "M6c_Spawn" in user_msg["content"]
    assert "TransformComponent" in user_msg["content"]


def test_user_prompt_silent_when_snapshot_missing(tmp_path, monkeypatch):
    """inject_scene_snapshot=True but no snapshot file → silent fallback,
    NO stub text or error in the prompt."""
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    from xxproject_maf import paths as p
    p.reload_from_env()
    # No _write_snapshot_for_inject call → no snapshot exists.

    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(
        llm_client=client, inject_scene_snapshot=True,
    ).produce_spec(_ctx())
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "Scene snapshot" not in user_msg["content"]


def test_user_prompt_silent_when_snapshot_corrupt(tmp_path, monkeypatch):
    """Corrupt snapshot JSON → silent fallback (read_snapshot returns None
    → injection adds nothing)."""
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    from xxproject_maf import paths as p
    p.reload_from_env()
    from xxproject_maf.tools.scene_snapshot import SCENE_SNAPSHOT_RELATIVE_PATH
    target = tmp_path.joinpath(*SCENE_SNAPSHOT_RELATIVE_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("not json {{", encoding="utf-8")

    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(
        llm_client=client, inject_scene_snapshot=True,
    ).produce_spec(_ctx())
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "Scene snapshot" not in user_msg["content"]


def test_user_prompt_includes_stale_warning_for_old_snapshot(tmp_path, monkeypatch):
    """Snapshot more than 1 hour old → warning hint appended so the LLM
    knows positions might have drifted."""
    import datetime as _dt
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    from xxproject_maf import paths as p
    p.reload_from_env()

    from xxproject_maf.tools.scene_snapshot import SCENE_SNAPSHOT_RELATIVE_PATH
    target = tmp_path.joinpath(*SCENE_SNAPSHOT_RELATIVE_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    old_ts = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=2)).strftime(
        "%Y-%m-%dT%H:%M:%S.%fZ"
    )
    target.write_text(json.dumps({
        "version": 1, "snapshot_format": "scene_snapshot/v1",
        "written_at": old_ts, "writer_pid": 1, "ok": True, "error": None,
        "scene": {
            "level": {"name": "L"}, "entity_count": 1, "truncated": False,
            "entities": [{"entity_id": "1", "name": "X",
                          "transform": {"position": [0, 0, 0], "rotation_euler": [0, 0, 0], "scale": 1.0},
                          "components": []}],
        },
    }), encoding="utf-8")

    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(
        llm_client=client, inject_scene_snapshot=True,
    ).produce_spec(_ctx())
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "snapshot is older than 1 hour" in user_msg["content"]


def test_user_prompt_includes_prior_errors():
    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(llm_client=client).produce_spec(
        _ctx(
            attempt=2,
            prior_errors=("C2039 'Vector3' is not a member of 'AZ'", "missing #include"),
            prior_outcomes=(
                VerifyOutcome(
                    ok=False, kind=VerifyKind.BUILD, verify_run_id="V1",
                    errors=("C2039",), artifacts_dir=None, summary="FAIL", elapsed_sec=0.0,
                ),
            ),
        )
    )
    user_msg = next(m for m in client._capture["messages"] if m["role"] == "user")
    assert "previous attempt FAILED" in user_msg["content"]
    assert "C2039" in user_msg["content"]
    assert "missing #include" in user_msg["content"]
    assert "build: FAIL" in user_msg["content"]


def test_system_prompt_includes_role_and_format():
    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(
        role="You are a TEST PERSONA writing only headers.",
        llm_client=client,
    ).produce_spec(_ctx())
    sys_msg = next(m for m in client._capture["messages"] if m["role"] == "system")
    assert "TEST PERSONA" in sys_msg["content"]
    # Output format is appended after the role.
    assert "fenced ```json block" in sys_msg["content"]
    assert "files[].path" in sys_msg["content"]


# --- params forwarded ---


def test_model_and_max_tokens_forwarded():
    payload = {"ok": True, "summary": "s", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload))
    LLMSpecialist(
        model="deepseek-chat",
        max_tokens=2048,
        temperature=0.2,
        llm_client=client,
    ).produce_spec(_ctx())
    sent = client._capture
    assert sent["model"] == "deepseek-chat"
    assert sent["max_tokens"] == 2048
    assert sent["temperature"] == 0.2


# --- audit dump ---


def test_audit_dump_landed_for_happy_path(tmp_path: Path):
    payload = {"ok": True, "summary": "add Player", "files": [{"path": "Gem/A.h", "content": "x"}]}
    LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx(task_id="T_aud"))
    audit_root = _paths.REPORTS_DIR / "specialist" / "T_aud"
    assert audit_root.exists()
    md_files = list(audit_root.rglob("llm.md"))
    assert len(md_files) == 1
    text = md_files[0].read_text(encoding="utf-8-sig")
    assert "LLMSpecialist Audit" in text
    assert "spec_ok: `True`" in text
    assert "file_count: `1`" in text
    # CRLF + no BOM (ADR-008).
    data = md_files[0].read_bytes()
    assert b"\r\n" in data
    assert not data.startswith(b"\xef\xbb\xbf")


def test_audit_dump_landed_for_failure_path():
    LLMSpecialist(llm_client=_client(content="not json")).produce_spec(_ctx(task_id="T_fail"))
    audit_root = _paths.REPORTS_DIR / "specialist" / "T_fail"
    md_files = list(audit_root.rglob("llm.md"))
    assert len(md_files) == 1
    text = md_files[0].read_text(encoding="utf-8-sig")
    assert "spec_ok: `False`" in text
    assert "Refusal Reason" in text
    assert "valid JSON" in text


def test_audit_dump_uses_custom_audit_dir(tmp_path: Path):
    custom = tmp_path / "custom-audit"
    payload = {"ok": True, "summary": "x", "files": [{"path": "a", "content": "b"}]}
    LLMSpecialist(
        llm_client=_client(content=json.dumps(payload)),
        audit_dir=custom,
    ).produce_spec(_ctx(task_id="T_custom"))
    assert (custom / "T_custom").exists()


# --- chinese content survives ---


def test_chinese_content_round_trip():
    payload = {
        "ok": True,
        "summary": "添加玩家组件",
        "files": [{"path": "Gem/Source/CoreLoop/玩家.h", "content": "// 玩家 header\n"}],
    }
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload, ensure_ascii=False))).produce_spec(_ctx())
    assert spec.ok
    assert spec.summary == "添加玩家组件"
    assert spec.files[0][0] == "Gem/Source/CoreLoop/玩家.h"
    assert "玩家 header" in spec.files[0][1]


# --- V7: completion-token truncation early-exit ---


def test_truncation_finish_length_returns_refusal_not_lenient_parse():
    """V7: ``finish_reason='length'`` means the LLM hit max_tokens mid-output.
    The remaining text is structurally garbage; lenient parse cannot save it.
    Specialist must return a clean refusal with an actionable hint."""
    # Even if the partial text looks JSON-ish, length=truncated → refusal.
    truncated_json = '{"ok": true, "summary": "...", "files": [{"path": "Gem/Source/Foo.h", "content": "// truncated mid-comment'
    client = _client(content=truncated_json, finish_reason="length")
    spec = LLMSpecialist(llm_client=client, max_tokens=4096).produce_spec(_ctx())
    assert spec.ok is False
    assert "truncated" in spec.refusal_reason.lower()
    assert "max_tokens=4096" in spec.refusal_reason
    # Hint must mention scope reduction so next attempt knows what to do.
    assert "reduce scope" in spec.refusal_reason.lower()
    assert "fewer" in spec.refusal_reason.lower() or "shorten" in spec.refusal_reason.lower()


def test_truncation_refusal_propagates_max_tokens_value():
    """The ``max_tokens=N`` in the refusal reason must reflect this specialist's
    actual budget so role-aware overrides (V7 part 2) show through."""
    client = _client(content="garbage", finish_reason="length")
    spec = LLMSpecialist(llm_client=client, max_tokens=8192).produce_spec(_ctx())
    assert "max_tokens=8192" in spec.refusal_reason


def test_finish_stop_takes_lenient_path_normally():
    """Sanity: ``finish_reason='stop'`` keeps the existing leniency behavior."""
    payload = {"ok": True, "summary": "ok", "files": [{"path": "a", "content": "b"}]}
    client = _client(content=json.dumps(payload), finish_reason="stop")
    spec = LLMSpecialist(llm_client=client).produce_spec(_ctx())
    assert spec.ok


# --- V8-hybrid: mcp_batch parsing (level_designer-style output) ---


def test_mcp_batch_payload_parses_to_ops():
    payload = {
        "ok": True,
        "summary": "build small arena",
        "mcp_batch": [
            {"tool": "entity_create", "args": {"name": "Spawn", "position": [0, 0, 0]}},
            {"tool": "entity_create", "args": {"name": "Wall_N", "position": [0, 10, 0]}},
        ],
    }
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok
    assert spec.files == ()
    assert len(spec.mcp_batch) == 2
    assert spec.mcp_batch[0]["tool"] == "entity_create"
    assert spec.mcp_batch[0]["args"]["name"] == "Spawn"


def test_mcp_batch_takes_priority_over_files_when_both_present():
    """If LLM emits both, mcp_batch wins (level_designer mode)."""
    payload = {
        "ok": True,
        "summary": "x",
        "files": [{"path": "a", "content": "b"}],
        "mcp_batch": [{"tool": "entity_create", "args": {"name": "A"}}],
    }
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok
    assert spec.files == ()
    assert len(spec.mcp_batch) == 1


def test_mcp_batch_not_a_list_refused():
    payload = {"ok": True, "summary": "x", "mcp_batch": "not a list"}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is False
    assert "mcp_batch" in spec.refusal_reason


def test_mcp_batch_drops_invalid_ops_keeps_valid():
    payload = {
        "ok": True,
        "summary": "x",
        "mcp_batch": [
            "not a dict",
            {"tool": "", "args": {}},                 # empty tool
            {"tool": "entity_create"},                 # no args (treated as {})
            {"tool": "entity_create", "args": "no"},   # args wrong type
            {"tool": "entity_create", "args": {"name": "Real"}},
        ],
    }
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok
    assert len(spec.mcp_batch) == 2     # entity_create-no-args + entity_create-with-name
    assert all(op["tool"] == "entity_create" for op in spec.mcp_batch)


def test_mcp_batch_all_invalid_refuses():
    payload = {
        "ok": True,
        "summary": "x",
        "mcp_batch": [
            "not a dict",
            {"tool": ""},
            {"tool": "x", "args": "bad"},
        ],
    }
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok is False
    assert "all mcp_batch" in spec.refusal_reason


def test_mcp_batch_empty_list_is_legal_zero_ops():
    """Empty mcp_batch is legal (specialist explicitly said 'no scene
    mutations needed'). Apply layer treats it as a no-op."""
    payload = {"ok": True, "summary": "noop", "mcp_batch": []}
    spec = LLMSpecialist(llm_client=_client(content=json.dumps(payload))).produce_spec(_ctx())
    assert spec.ok
    assert spec.mcp_batch == ()
