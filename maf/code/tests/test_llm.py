"""Tests for tools.llm (DeepSeek wrapper + JSON extraction).

The ``client`` parameter of :func:`call_llm` accepts any object whose
shape mimics the openai SDK (``client.chat.completions.create(...)``),
so we never need a real network call here.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from xxproject_maf.tools.llm import (
    ChatMessage,
    LLMCallResult,
    _balanced_brace_extract,
    _load_key,
    call_llm,
    extract_json_block,
)


# --- _load_key ---


def test_load_key_env_wins(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("MAF_DEEPSEEK_KEY", "sk-from-env")
    fake_file = tmp_path / "KEY.txt"
    fake_file.write_text("DeepSeek: sk-from-file", encoding="utf-8")
    assert _load_key(fake_file) == "sk-from-env"


def test_load_key_from_file_with_prefix(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.delenv("MAF_DEEPSEEK_KEY", raising=False)
    f = tmp_path / "KEY.txt"
    f.write_text("DeepSeek: sk-abcdef0123456789", encoding="utf-8")
    assert _load_key(f) == "sk-abcdef0123456789"


def test_load_key_from_raw_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.delenv("MAF_DEEPSEEK_KEY", raising=False)
    f = tmp_path / "KEY.txt"
    f.write_text("sk-rawkey1234567890", encoding="utf-8")
    assert _load_key(f) == "sk-rawkey1234567890"


def test_load_key_returns_none_when_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.delenv("MAF_DEEPSEEK_KEY", raising=False)
    assert _load_key(tmp_path / "does-not-exist.txt") is None


def test_load_key_blank_env_falls_back_to_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("MAF_DEEPSEEK_KEY", "   ")
    f = tmp_path / "KEY.txt"
    f.write_text("DeepSeek: sk-from-fallback-key", encoding="utf-8")
    assert _load_key(f) == "sk-from-fallback-key"


# --- mock client ---


@dataclass
class _MockMessage:
    content: str


@dataclass
class _MockChoice:
    message: _MockMessage
    finish_reason: str = "stop"


@dataclass
class _MockUsage:
    prompt_tokens: int
    completion_tokens: int


@dataclass
class _MockResponse:
    choices: list[_MockChoice]
    usage: _MockUsage | None = None


class _MockCompletions:
    def __init__(self, *, response: Any = None, exc: Exception | None = None, capture: dict | None = None):
        self._response = response
        self._exc = exc
        self._capture = capture if capture is not None else {}

    def create(self, **kwargs):
        # Record what was actually sent so tests can verify payload shape.
        self._capture.update(kwargs)
        if self._exc is not None:
            raise self._exc
        return self._response


class _MockClient:
    def __init__(self, *, response: Any = None, exc: Exception | None = None):
        self.capture: dict = {}
        self.chat = type("Chat", (), {"completions": _MockCompletions(response=response, exc=exc, capture=self.capture)})()


# --- call_llm happy path ---


def test_call_llm_success_returns_text():
    response = _MockResponse(
        choices=[_MockChoice(message=_MockMessage(content="hello world"), finish_reason="stop")],
        usage=_MockUsage(prompt_tokens=12, completion_tokens=3),
    )
    client = _MockClient(response=response)
    out = call_llm(
        [ChatMessage(role="user", content="hi")],
        client=client,
    )
    assert out.ok is True
    assert out.text == "hello world"
    assert out.finish_reason == "stop"
    assert out.prompt_tokens == 12
    assert out.completion_tokens == 3


def test_call_llm_forwards_messages_and_params():
    response = _MockResponse(
        choices=[_MockChoice(message=_MockMessage(content="ok"), finish_reason="stop")],
    )
    client = _MockClient(response=response)
    call_llm(
        [
            ChatMessage(role="system", content="you are a verifier"),
            ChatMessage(role="user", content="check this"),
        ],
        client=client,
        model="deepseek-chat",
        max_tokens=2048,
        temperature=0.1,
    )
    sent = client.capture
    assert sent["model"] == "deepseek-chat"
    assert sent["max_tokens"] == 2048
    assert sent["temperature"] == 0.1
    assert sent["messages"] == [
        {"role": "system", "content": "you are a verifier"},
        {"role": "user", "content": "check this"},
    ]


# --- error paths (no raise, surface as ok=False) ---


def test_call_llm_no_key_returns_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.delenv("MAF_DEEPSEEK_KEY", raising=False)
    # Point to a non-existent KEY.txt by overriding MAF_PROJECT_ROOT.
    monkeypatch.setenv("MAF_PROJECT_ROOT", str(tmp_path))
    from xxproject_maf import paths as _paths
    _paths.reload_from_env()

    out = call_llm([ChatMessage(role="user", content="hi")])
    assert out.ok is False
    assert "no API key" in (out.error or "")


def test_call_llm_transport_error():
    import socket
    err = socket.timeout("timed out")
    client = _MockClient(exc=err)
    out = call_llm([ChatMessage(role="user", content="hi")], client=client)
    assert out.ok is False
    assert "timed out" in (out.error or "")


def test_call_llm_empty_content_treated_as_failure():
    response = _MockResponse(
        choices=[_MockChoice(message=_MockMessage(content=""), finish_reason="length")],
    )
    client = _MockClient(response=response)
    out = call_llm([ChatMessage(role="user", content="hi")], client=client)
    assert out.ok is False
    assert "empty response content" in (out.error or "")
    assert out.finish_reason == "length"


def test_call_llm_unexpected_response_shape():
    class _Broken:
        choices = []  # no first choice
    client = _MockClient(response=_Broken())
    out = call_llm([ChatMessage(role="user", content="hi")], client=client)
    assert out.ok is False
    assert "unexpected response shape" in (out.error or "")


# --- elapsed_sec sanity ---


def test_call_llm_records_elapsed():
    response = _MockResponse(
        choices=[_MockChoice(message=_MockMessage(content="ok"))],
    )
    client = _MockClient(response=response)
    out = call_llm([ChatMessage(role="user", content="hi")], client=client)
    assert isinstance(out.elapsed_sec, float)
    assert out.elapsed_sec >= 0.0


# --- LLMCallResult is frozen / hashable shape ---


def test_llm_call_result_is_frozen_dataclass():
    r = LLMCallResult(ok=True, text="x", error=None, model="m", elapsed_sec=0.1)
    with pytest.raises(Exception):
        r.ok = False  # type: ignore[misc]


# --- extract_json_block ---


def test_extract_json_fenced_object():
    text = "Some text\n```json\n{\"ok\": true, \"errors\": []}\n```\nmore text"
    raw = extract_json_block(text)
    assert raw is not None
    import json
    assert json.loads(raw) == {"ok": True, "errors": []}


def test_extract_json_fenced_array():
    text = "```\n[1, 2, 3]\n```"
    raw = extract_json_block(text)
    assert raw is not None
    import json
    assert json.loads(raw) == [1, 2, 3]


def test_extract_json_balanced_fallback_object():
    text = 'pre {"a": 1, "b": [2,3]} post'
    raw = extract_json_block(text)
    assert raw is not None
    import json
    assert json.loads(raw) == {"a": 1, "b": [2, 3]}


def test_extract_json_balanced_fallback_array():
    text = "pre [1, 2, {\"x\": 3}] post"
    raw = extract_json_block(text)
    assert raw is not None


def test_extract_json_handles_strings_with_braces():
    text = '{"summary": "use { and } in code"}'
    raw = extract_json_block(text)
    assert raw == text


def test_extract_json_handles_escaped_quotes():
    text = '{"q": "he said \\"hi\\""}'
    raw = extract_json_block(text)
    assert raw == text


def test_extract_json_returns_none_when_absent():
    assert extract_json_block("no json here") is None
    assert extract_json_block("") is None


def test_balanced_brace_no_close_returns_none():
    assert _balanced_brace_extract("{ unterminated") is None


def test_extract_json_prefers_fenced_over_balanced():
    text = "first {\"a\": 1} ```json\n{\"b\": 2}\n```"
    raw = extract_json_block(text)
    import json
    # The fenced block should win — its content is {"b": 2}.
    assert json.loads(raw) == {"b": 2}
