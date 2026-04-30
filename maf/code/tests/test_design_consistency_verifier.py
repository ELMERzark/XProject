"""Tests for DesignConsistencyVerifier.

We inject a mock LLM client (same shape as ``tools.llm._MockClient``) so
no real network calls happen. Coverage targets:
  - happy path: LLM returns clean JSON verdict, ok=True
  - LLM transport error / empty content -> ok=False
  - unparseable verdict -> ok=False
  - issues -> store opens corresponding Issue rows with right severities
  - audit dump lands at maf/reports/verify/<task>/<ts>/design.md
  - misconfiguration (no docs / no code) -> aborts cleanly
  - prompt content includes the design + code excerpts
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from xxproject_maf import paths as _paths
from xxproject_maf.memory import IssueSeverity, ProjectStateStore, VerifyKind
from xxproject_maf.verifiers import DesignConsistencyVerifier, VerifyContext


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    _paths.reload_from_env()
    _paths.MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _paths.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    yield
    monkeypatch.delenv("MAF_PROJECT_ROOT", raising=False)
    _paths.reload_from_env()


def _seed_task() -> str:
    s = ProjectStateStore(_paths.MEMORY_FILE)
    f = s.append_feature("F")
    return s.add_task(f.id, title="design check").id


def _seed_files(tmp_path: Path) -> tuple[Path, Path]:
    design = tmp_path / "design.md"
    design.write_text("# Player\n移动: WASD + roll\nstamina: 100\n", encoding="utf-8")
    code = tmp_path / "Player.h"
    code.write_text(
        "#pragma once\nclass Player {\n  void Move();\n  float stamina = 100.0f;\n};\n",
        encoding="utf-8",
    )
    return design, code


# --- mock LLM client ---


@dataclass
class _MockMessage:
    content: str


@dataclass
class _MockChoice:
    message: _MockMessage
    finish_reason: str = "stop"


@dataclass
class _MockResponse:
    choices: list[_MockChoice]
    usage: Any = None


class _MockCompletions:
    def __init__(self, *, response=None, exc=None, capture=None):
        self._response = response
        self._exc = exc
        self.capture = capture if capture is not None else {}

    def create(self, **kwargs):
        self.capture.update(kwargs)
        if self._exc is not None:
            raise self._exc
        return self._response


def _client(*, content: str = "", exc: Exception | None = None) -> Any:
    response = _MockResponse(choices=[_MockChoice(message=_MockMessage(content=content))])
    return type("C", (), {
        "chat": type("Chat", (), {
            "completions": _MockCompletions(response=response, exc=exc, capture={}),
        })(),
        "_completions": None,
    })()


# --- happy path ---


def test_pass_verdict_no_issues(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    client = _client(content='```json\n{"ok": true, "rationale": "matches", "issues": []}\n```')
    out = DesignConsistencyVerifier(
        design_doc_paths=[design],
        code_paths=[code],
        module_id="player",
        llm_client=client,
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert out.errors == ()
    assert "PASS" in out.summary
    assert "matches" in out.summary
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert any(r.id == out.verify_run_id and r.ok for r in state.verify_runs)
    assert [i for i in state.issues if i.open] == []


def test_pass_verdict_with_warning_issues_logged_but_ok_stays_true(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    content = '```json\n{"ok": true, "rationale": "mostly OK", "issues": ' \
              '[{"severity": "warning", "summary": "minor naming drift"}]}\n```'
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code], llm_client=_client(content=content),
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is True
    assert any("naming drift" in e for e in out.errors)
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = [i for i in state.issues if i.open]
    assert len(issues) == 1
    assert issues[0].severity is IssueSeverity.WARNING


# --- failing verdict ---


def test_fail_verdict_records_issues_with_correct_severities(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    content = (
        '```json\n'
        '{"ok": false, "rationale": "missing roll",'
        ' "issues": ['
        '  {"severity": "error", "summary": "no Roll() method in Player.h"},'
        '  {"severity": "warning", "summary": "stamina cap hardcoded"},'
        '  {"severity": "info", "summary": "consider sub-state machine later"}'
        ']}\n```'
    )
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code], llm_client=_client(content=content),
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "FAIL" in out.summary
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    issues = sorted([i for i in state.issues if i.open], key=lambda i: i.severity.value)
    by_sev = {i.severity: i for i in issues}
    assert IssueSeverity.ERROR in by_sev
    assert IssueSeverity.WARNING in by_sev
    assert IssueSeverity.INFO in by_sev
    assert "no Roll()" in by_sev[IssueSeverity.ERROR].summary


def test_max_issue_count_caps(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    big_issues = ", ".join(
        f'{{"severity":"error","summary":"e{i}"}}' for i in range(20)
    )
    content = f'```json\n{{"ok": false, "rationale": "many", "issues":[{big_issues}]}}\n```'
    DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        max_issue_count=4,
        llm_client=_client(content=content),
    ).verify(VerifyContext(task_id=task_id))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert len([i for i in state.issues if i.open]) == 4


def test_open_issues_disabled_by_ctx(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    content = '```json\n{"ok":false,"rationale":"x","issues":[{"severity":"error","summary":"missing"}]}\n```'
    DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        llm_client=_client(content=content),
    ).verify(VerifyContext(task_id=task_id, open_issues_on_failure=False))
    state = ProjectStateStore(_paths.MEMORY_FILE).load()
    assert [i for i in state.issues if i.open] == []


# --- LLM error paths ---


def test_llm_transport_error(tmp_path: Path):
    import socket
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        llm_client=_client(exc=socket.timeout("net down")),
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "LLM_ERROR" in out.summary
    assert any("net down" in e for e in out.errors)


def test_llm_empty_response_treated_as_failure(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        llm_client=_client(content=""),
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "LLM_ERROR" in out.summary or "empty response" in str(out.errors).lower()


def test_unparseable_verdict_returns_failure(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        llm_client=_client(content="hello, I refuse to follow your format"),
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "UNPARSEABLE_VERDICT" in out.summary


def test_partially_invalid_json_falls_to_unparseable(tmp_path: Path):
    """``ok`` field of wrong type -> unparseable."""
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    content = '```json\n{"ok": "yes", "rationale":"x", "issues":[]}\n```'  # ok must be bool
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        llm_client=_client(content=content),
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "UNPARSEABLE_VERDICT" in out.summary


def test_invalid_severity_strings_filtered(tmp_path: Path):
    """Issues with bogus severity drop silently rather than abort the verdict."""
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    content = (
        '```json\n'
        '{"ok": false, "rationale": "x", "issues":['
        '  {"severity": "panic", "summary": "bad sev"},'
        '  {"severity": "error", "summary": "real one"}'
        ']}\n```'
    )
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        llm_client=_client(content=content),
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert any("real one" in e for e in out.errors)
    assert not any("bad sev" in e for e in out.errors)


# --- misconfiguration ---


def test_no_design_paths_aborts():
    task_id = _seed_task()
    out = DesignConsistencyVerifier(
        design_doc_paths=[], code_paths=["x.cpp"],
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "CONFIG_ERROR" in out.summary
    assert "design_doc_paths" in (out.errors[0] if out.errors else "")


def test_no_code_paths_aborts():
    task_id = _seed_task()
    out = DesignConsistencyVerifier(
        design_doc_paths=["d.md"], code_paths=[],
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "CONFIG_ERROR" in out.summary


def test_missing_design_file_aborts(tmp_path: Path):
    task_id = _seed_task()
    code = tmp_path / "x.cpp"
    code.write_text("// stub", encoding="utf-8")
    out = DesignConsistencyVerifier(
        design_doc_paths=[tmp_path / "no-such-design.md"],
        code_paths=[code],
    ).verify(VerifyContext(task_id=task_id))
    assert out.ok is False
    assert "CONFIG_ERROR" in out.summary
    assert "no-such-design.md" in str(out.errors)


# --- prompt content + audit dump ---


def test_prompt_includes_design_and_code_text(tmp_path: Path):
    task_id = _seed_task()
    design = tmp_path / "design.md"
    design.write_text("DESIGN_MARKER_42\n", encoding="utf-8")
    code = tmp_path / "Foo.h"
    code.write_text("// CODE_MARKER_42\n", encoding="utf-8")
    captured = {}

    class _Cap:
        chat = type("Chat", (), {
            "completions": type("C", (), {
                "create": staticmethod(lambda **kw: (
                    captured.update(kw),
                    _MockResponse(choices=[_MockChoice(message=_MockMessage(content='{"ok":true,"rationale":"ok","issues":[]}'))]),
                )[1])
            })()
        })()

    DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code],
        llm_client=_Cap(),
    ).verify(VerifyContext(task_id=task_id))
    user_msg = next(m for m in captured["messages"] if m["role"] == "user")
    assert "DESIGN_MARKER_42" in user_msg["content"]
    assert "CODE_MARKER_42" in user_msg["content"]
    assert "== DESIGN DOCUMENTS ==" in user_msg["content"]
    assert "== IMPLEMENTATION FILES ==" in user_msg["content"]


def test_audit_doc_landed(tmp_path: Path):
    task_id = _seed_task()
    design, code = _seed_files(tmp_path)
    content = '```json\n{"ok":true,"rationale":"ok","issues":[]}\n```'
    out = DesignConsistencyVerifier(
        design_doc_paths=[design], code_paths=[code], module_id="player",
        llm_client=_client(content=content),
    ).verify(VerifyContext(task_id=task_id))
    assert out.artifacts_dir is not None
    audit_dir = Path(out.artifacts_dir)
    audit_md = audit_dir / "design.md"
    assert audit_md.exists()
    text = audit_md.read_text(encoding="utf-8-sig")
    assert "Design Consistency Verifier Audit" in text
    assert task_id in text
    assert "player" in text
    # CRLF + no BOM (ADR-008).
    data = audit_md.read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in data


def test_long_doc_truncated_in_prompt(tmp_path: Path):
    task_id = _seed_task()
    big_doc = tmp_path / "huge.md"
    big_doc.write_text("X" * 20000, encoding="utf-8")
    code = tmp_path / "x.cpp"
    code.write_text("// stub\n", encoding="utf-8")
    captured = {}

    class _Cap:
        chat = type("Chat", (), {
            "completions": type("C", (), {
                "create": staticmethod(lambda **kw: (
                    captured.update(kw),
                    _MockResponse(choices=[_MockChoice(message=_MockMessage(content='{"ok":true,"rationale":"ok","issues":[]}'))]),
                )[1])
            })()
        })()

    DesignConsistencyVerifier(
        design_doc_paths=[big_doc], code_paths=[code],
        max_doc_chars=4000,
        llm_client=_Cap(),
    ).verify(VerifyContext(task_id=task_id))
    user_msg = next(m for m in captured["messages"] if m["role"] == "user")
    assert "(truncated; original 20000 chars)" in user_msg["content"]


# --- KIND consistency ---


def test_kind_is_design_consistency():
    assert DesignConsistencyVerifier.KIND is VerifyKind.DESIGN_CONSISTENCY
