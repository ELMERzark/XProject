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

import json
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


# JSON value terminators (chars that legitimately follow a string-end ``"``).
# Used by the lenient parser to distinguish a real string-end from a stray
# unescaped quote that crept into a string body.
_JSON_TERMINATORS = ",}]:"


def parse_json_lenient(text: str, *, max_fixes: int = 100) -> Any:
    """Parse JSON, falling back to a tolerant pass for common LLM mistakes.

    The tolerant pass currently fixes ONE class of bug, but it's the one we
    see most often in real LLM output: stray double quotes inside string
    values that the model forgot to escape. Typical example — a C++ source
    snippet emitted as the value of a JSON ``content`` field::

        "content": "#include "Foo.h"\\n..."  ← LLM bug
        "content": "#include \\"Foo.h\\"\\n..."  ← what JSON requires

    Strategy: try strict ``json.loads`` first (zero overhead when the LLM
    behaves). On failure, repeatedly use ``JSONDecodeError.pos`` as a hint
    to find the offending quote and escape it, then retry. Bounded by
    ``max_fixes`` to prevent runaway loops on truly broken input.

    Returns the parsed value, or ``None`` when:
      - input is empty / whitespace
      - the leniency heuristic can't make further progress
      - the fix loop hit ``max_fixes`` without converging

    The bound of 100 is generous — a typical LLM mistake produces 2-6 stray
    quotes per file (one pair around each ``#include "Foo.h"``); 100 covers
    even pathological cases without giving an adversarial input infinite work.
    """
    if not text or not text.strip():
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Loop semantics: ``max_fixes`` is the number of edits we're willing to
    # make. We always try to parse once after the last fix, so the inner
    # body executes up to ``max_fixes + 1`` times. This way ``max_fixes=N``
    # is consistent with "N stray quotes can be auto-escaped".
    fixed = text
    fixes_done = 0
    while True:
        try:
            return json.loads(fixed)
        except json.JSONDecodeError as exc:
            if fixes_done >= max_fixes:
                return None
            new_fixed = _escape_quote_before(fixed, exc.pos)
            if new_fixed is None or new_fixed == fixed:
                return None
            fixed = new_fixed
            fixes_done += 1


def _escape_quote_before(text: str, error_pos: int) -> Optional[str]:
    """Backward scan from ``error_pos`` for the most-recent unescaped ``"``
    that ISN'T followed by a JSON value terminator; return ``text`` with a
    backslash prepended to that quote.

    The "isn't followed by terminator" check is what prevents the heuristic
    from corrupting legitimate string-ends. A real string-end ``"`` is
    always followed (skipping whitespace) by ``,``, ``}``, ``]``, or ``:``;
    a stray ``"`` inside a string is followed by something else (a letter,
    digit, slash, etc.), and that's our trigger to escape.

    Returns ``None`` when no fixable quote is found — caller should give up.
    """
    # Don't scan past end of text; clamp to len-1.
    for i in range(min(error_pos, len(text)) - 1, -1, -1):
        if text[i] != '"':
            continue
        # An odd run of preceding backslashes means this quote is already
        # escaped (e.g. ``\"``). Don't double-escape.
        bs = 0
        j = i - 1
        while j >= 0 and text[j] == '\\':
            bs += 1
            j -= 1
        if bs % 2 == 1:
            continue
        # Peek the first non-whitespace char after this quote.
        k = i + 1
        while k < len(text) and text[k] in " \t\r\n":
            k += 1
        next_ch = text[k] if k < len(text) else ""
        if next_ch in _JSON_TERMINATORS:
            # Legit string-end position; keep walking back.
            continue
        # Stray quote inside a string. Escape it.
        return text[:i] + "\\" + text[i:]
    return None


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
