"""Single shared LLM client for MAF V2 (DeepSeek over OpenAI-compatible API).

Why not use ``agent_framework_openai`` directly?
  - We only need stateless chat completions for verifiers + supervisors;
    the agent_framework abstractions add tool-call / persistence concerns
    we don't want at this layer.
  - The Phase γ supervisor will likely DO use agent_framework for its
    multi-turn tool-calling needs. ``llm.py`` stays the lower-level surface
    underneath, so unit tests of verifiers don't need agent_framework
    mocked.

Key handling:
  - DeepSeek API key lives at ``maf/KEY.txt`` (per project setup). The file
    looks like ``DeepSeek: sk-...``. We strip the prefix via :func:`_load_key`.
  - ``MAF_DEEPSEEK_KEY`` env var overrides the file (useful in CI / tests).

Error policy:
  - Network / quota / parse errors come back as ``LLMCallResult(ok=False, ...)``.
    We do NOT raise — verifiers should be able to react to a failed LLM call
    the same way they react to a build failure.
"""
from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Sequence

from .. import paths as _paths
from .files import PathLike, read_file


DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEFAULT_MODEL = "deepseek-chat"
DEFAULT_MAX_TOKENS = 4096
DEFAULT_TEMPERATURE = 0.0


@dataclass(frozen=True)
class ChatMessage:
    """One message in a chat completion request."""

    role: str           # "system" / "user" / "assistant"
    content: str


@dataclass(frozen=True)
class LLMCallResult:
    """Outcome of one chat completion."""

    ok: bool
    text: Optional[str]
    error: Optional[str]
    model: str
    elapsed_sec: float
    finish_reason: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None


# --- key handling ---


def _load_key(key_file: Optional[PathLike] = None) -> Optional[str]:
    """Look up the DeepSeek API key in this order:

      1. ``MAF_DEEPSEEK_KEY`` environment variable
      2. ``key_file`` argument (or default ``maf/KEY.txt``)

    Returns ``None`` if nothing is found. Verifiers / supervisors should
    surface that as an error rather than crash.

    File format we support: any line containing ``"sk-..."`` is recognized;
    a leading ``"DeepSeek:"`` prefix is stripped. This is permissive on
    purpose so the user can keep the file human-readable.
    """
    env = os.environ.get("MAF_DEEPSEEK_KEY")
    if env and env.strip():
        return env.strip()

    p = Path(key_file) if key_file is not None else (_paths.MAF_ROOT / "KEY.txt")
    if not p.exists():
        return None
    try:
        text = read_file(p)
    except OSError:
        return None
    # Look for an "sk-..." token; fall back to whole-file strip.
    m = re.search(r"sk-[A-Za-z0-9]{16,}", text)
    if m:
        return m.group(0)
    stripped = text.strip().split(":", 1)[-1].strip()
    return stripped or None


# --- client factory ---


def _build_client(api_key: str, *, base_url: str = DEEPSEEK_BASE_URL) -> Any:
    """Construct an ``openai.OpenAI`` client pointed at DeepSeek's endpoint.

    Imported lazily so test environments without the openai SDK installed
    can still import :mod:`xxproject_maf.tools.llm` (they just can't make
    real calls — they should inject a mock client instead).
    """
    from openai import OpenAI  # type: ignore[import-untyped]
    return OpenAI(api_key=api_key, base_url=base_url)


# --- public call surface ---


def call_llm(
    messages: Sequence[ChatMessage],
    *,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    temperature: float = DEFAULT_TEMPERATURE,
    timeout_sec: float = 120.0,
    client: Optional[Any] = None,
    key_file: Optional[PathLike] = None,
) -> LLMCallResult:
    """Make one chat-completion request and return the parsed reply.

    ``client`` lets tests inject a mock that mimics the openai SDK shape
    (``client.chat.completions.create(...)``). Real callers leave it as
    ``None`` and we'll build one from the configured API key.

    Errors (no key / transport / API rejection / empty response) are
    folded into ``LLMCallResult(ok=False, error=...)``; we never raise.
    """
    started = time.monotonic()

    if client is None:
        api_key = _load_key(key_file)
        if not api_key:
            return LLMCallResult(
                ok=False,
                text=None,
                error=(
                    "no API key: set MAF_DEEPSEEK_KEY env var or place 'sk-...' "
                    "in maf/KEY.txt"
                ),
                model=model,
                elapsed_sec=time.monotonic() - started,
            )
        try:
            client = _build_client(api_key)
        except Exception as exc:  # pragma: no cover -- import error / SDK absence
            return LLMCallResult(
                ok=False,
                text=None,
                error=f"could not build openai client: {exc}",
                model=model,
                elapsed_sec=time.monotonic() - started,
            )

    payload = [{"role": m.role, "content": m.content} for m in messages]

    try:
        response = client.chat.completions.create(
            model=model,
            messages=payload,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout_sec,
        )
    except Exception as exc:
        return LLMCallResult(
            ok=False,
            text=None,
            error=f"chat.completions.create failed: {exc}",
            model=model,
            elapsed_sec=time.monotonic() - started,
        )

    # Defensive parsing — different SDK versions return slightly different shapes.
    try:
        choice = response.choices[0]
        message = choice.message
        text = getattr(message, "content", None)
        finish_reason = getattr(choice, "finish_reason", None)
    except (AttributeError, IndexError) as exc:
        return LLMCallResult(
            ok=False,
            text=None,
            error=f"unexpected response shape: {exc}",
            model=model,
            elapsed_sec=time.monotonic() - started,
        )

    if not text:
        return LLMCallResult(
            ok=False,
            text=None,
            error="empty response content",
            model=model,
            elapsed_sec=time.monotonic() - started,
            finish_reason=finish_reason,
        )

    usage = getattr(response, "usage", None)
    return LLMCallResult(
        ok=True,
        text=text,
        error=None,
        model=model,
        elapsed_sec=time.monotonic() - started,
        finish_reason=finish_reason,
        prompt_tokens=getattr(usage, "prompt_tokens", None) if usage else None,
        completion_tokens=getattr(usage, "completion_tokens", None) if usage else None,
    )


# --- json extraction helpers (verifiers parse LLM JSON responses) ---


_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", re.DOTALL)


def extract_json_block(text: str) -> Optional[str]:
    """Pull the first JSON object / array out of a string.

    Tries (in order):
      1. ``` json ...``` fenced blocks
      2. The first balanced ``{...}`` or ``[...]`` substring

    Returns the raw JSON text (still a string, not parsed) or ``None`` if
    nothing JSON-shaped is found.
    """
    if not text:
        return None
    m = _JSON_FENCE_RE.search(text)
    if m:
        return m.group(1).strip()
    return _balanced_brace_extract(text)


def _balanced_brace_extract(text: str) -> Optional[str]:
    """Find the first balanced ``{...}`` or ``[...]`` span; return its raw text."""
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        if start < 0:
            continue
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if escape:
                escape = False
                continue
            if ch == "\\":
                escape = True
                continue
            if ch == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == opener:
                depth += 1
            elif ch == closer:
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
    return None
