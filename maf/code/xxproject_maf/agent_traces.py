"""Append-only audit log of raw agent prompt / output pairs.

Lives at ``maf/memory/agent_traces/`` so it's git-tracked alongside the rest
of the state. One file per agent run, named with timestamp + agent role +
short id, so listing the directory tells you the run history at a glance.

Why a separate dumper from ``ProjectStateStore``?
  - Volume: a single feature can produce dozens of agent runs, each with
    multi-KB prompts and outputs. Inlining them in ``project_state.json``
    would balloon the structured state file and slow every load.
  - Format: traces are mostly long-form text (markdown / JSON spec / raw
    LLM output) — not the kind of data we want to validate with pydantic.
  - Audit: agent failures are forensically more useful with the *exact*
    prompt + raw response preserved verbatim. JSON encoding mangles whitespace.

API surface is small on purpose:
  - :func:`record_trace` writes one trace and returns its path.
  - :func:`list_traces` enumerates traces under filters (task_id / agent_role).
  - :func:`read_trace` loads one back as a structured object.

ADR-008 still applies — files land via ``tools.files.write_file`` (UTF-8 + CRLF).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from . import paths as _paths
from .tools.files import PathLike, read_file, write_file


# Filenames are sortable by timestamp prefix:
#   2026-04-30T14-23-01Z__GameplayProgrammerAgent__T1aBcDe.md
_FILENAME_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z)"
    r"__(?P<role>[A-Za-z0-9_]+)"
    r"__(?P<task>[A-Za-z0-9_]+)\.md$"
)

_HEADER_PREFIX = "<!-- maf-trace v1\n"
_HEADER_SUFFIX = "-->\n"


@dataclass(frozen=True)
class TraceMeta:
    """One trace's parsed metadata + on-disk location."""

    path: Path
    timestamp: str        # ISO with offset
    agent_role: str
    task_id: str
    feature_id: Optional[str]
    attempt: Optional[int]
    extras: dict          # arbitrary JSON metadata stored in the header


@dataclass(frozen=True)
class Trace:
    """A parsed trace including the body text."""

    meta: TraceMeta
    prompt: str
    output: str
    notes: str


def _utc_ts_filename() -> str:
    """``2026-04-30T14-23-01Z`` — colon-free for filesystem safety."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def _utc_ts_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_role(role: str) -> str:
    """Strip anything not in [A-Za-z0-9_] from a role name to keep filenames sane."""
    cleaned = re.sub(r"[^A-Za-z0-9_]", "", role)
    return cleaned or "Unknown"


def _safe_task(task_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "", task_id)
    return cleaned or "no_task"


def record_trace(
    *,
    agent_role: str,
    task_id: str,
    prompt: str,
    output: str,
    notes: str = "",
    feature_id: Optional[str] = None,
    attempt: Optional[int] = None,
    extras: Optional[dict] = None,
    traces_dir: Optional[PathLike] = None,
) -> Path:
    """Append one trace; return its full path.

    ``extras`` is a free-form dict written into the YAML-ish header comment;
    keep keys snake_case and values JSON-serializable.

    Notes section is for short auto-generated commentary (e.g. "build failed
    after this prompt"). Don't dump huge logs there — link them via extras
    paths instead.
    """
    target_dir = Path(traces_dir) if traces_dir is not None else _paths.AGENT_TRACES_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    iso = _utc_ts_iso()
    file_ts = _utc_ts_filename()
    role = _safe_role(agent_role)
    task = _safe_task(task_id)

    meta_obj: dict = {
        "timestamp": iso,
        "agent_role": agent_role,
        "task_id": task_id,
    }
    if feature_id:
        meta_obj["feature_id"] = feature_id
    if attempt is not None:
        meta_obj["attempt"] = attempt
    if extras:
        meta_obj["extras"] = extras

    body = (
        _HEADER_PREFIX
        + json.dumps(meta_obj, ensure_ascii=False, indent=2) + "\n"
        + _HEADER_SUFFIX
        + "\n"
        + "## Prompt\n\n"
        + (prompt.rstrip() if prompt else "(empty)")
        + "\n\n"
        + "## Output\n\n"
        + (output.rstrip() if output else "(empty)")
        + "\n"
    )
    if notes:
        body += "\n## Notes\n\n" + notes.rstrip() + "\n"

    # Avoid filename collisions if two traces fire in the same UTC second.
    # Try ``<ts>__role__task.md``, then ``<ts>-1``, ``-2``, etc.
    base = f"{file_ts}__{role}__{task}"
    candidate = target_dir / f"{base}.md"
    suffix = 1
    while candidate.exists():
        candidate = target_dir / f"{base}-{suffix}.md"
        suffix += 1

    write_file(candidate, body)
    return candidate.resolve()


def _parse_meta(text: str, path: Path) -> Optional[TraceMeta]:
    """Pull the JSON header out of a trace file. Returns None on malformed file."""
    if not text.startswith(_HEADER_PREFIX):
        return None
    end = text.find(_HEADER_SUFFIX, len(_HEADER_PREFIX))
    if end < 0:
        return None
    json_blob = text[len(_HEADER_PREFIX):end].strip()
    try:
        meta = json.loads(json_blob)
    except json.JSONDecodeError:
        return None
    if not isinstance(meta, dict):
        return None
    return TraceMeta(
        path=path.resolve(),
        timestamp=str(meta.get("timestamp", "")),
        agent_role=str(meta.get("agent_role", "")),
        task_id=str(meta.get("task_id", "")),
        feature_id=meta.get("feature_id"),
        attempt=meta.get("attempt"),
        extras=meta.get("extras", {}) if isinstance(meta.get("extras"), dict) else {},
    )


def list_traces(
    *,
    task_id: Optional[str] = None,
    agent_role: Optional[str] = None,
    traces_dir: Optional[PathLike] = None,
) -> list[TraceMeta]:
    """Enumerate trace metadata, sorted oldest-first by filename timestamp.

    Filters are AND-ed. Pass ``None`` for either to keep all matches.
    """
    target_dir = Path(traces_dir) if traces_dir is not None else _paths.AGENT_TRACES_DIR
    if not target_dir.exists():
        return []
    out: list[TraceMeta] = []
    for fp in sorted(target_dir.iterdir(), key=lambda p: p.name):
        if not fp.is_file() or fp.suffix.lower() != ".md":
            continue
        # Try filename pre-filter first (cheap).
        m = _FILENAME_RE.match(fp.name)
        if m:
            if task_id and m.group("task") != _safe_task(task_id):
                continue
            if agent_role and m.group("role") != _safe_role(agent_role):
                continue
        # Then parse header to confirm.
        try:
            text = read_file(fp)
        except OSError:
            continue
        meta = _parse_meta(text, fp)
        if meta is None:
            continue
        if task_id and meta.task_id != task_id:
            continue
        if agent_role and meta.agent_role != agent_role:
            continue
        out.append(meta)
    return out


def read_trace(path: PathLike) -> Trace:
    """Load one trace including its prompt + output bodies."""
    p = Path(path)
    text = read_file(p)
    meta = _parse_meta(text, p)
    if meta is None:
        raise ValueError(f"trace file is malformed (header parse failed): {p}")
    body = text[text.find(_HEADER_SUFFIX) + len(_HEADER_SUFFIX):]
    prompt = _section(body, "Prompt")
    output = _section(body, "Output")
    notes = _section(body, "Notes")
    return Trace(meta=meta, prompt=prompt, output=output, notes=notes)


def _section(body: str, name: str) -> str:
    """Extract content under ``## <name>`` up to the next ``## `` or EOF."""
    marker = f"## {name}"
    idx = body.find(marker)
    if idx < 0:
        return ""
    rest = body[idx + len(marker):]
    next_h2 = rest.find("\n## ")
    if next_h2 >= 0:
        rest = rest[:next_h2]
    return rest.strip()


def iter_recent(
    *,
    limit: int = 20,
    traces_dir: Optional[PathLike] = None,
) -> Iterator[TraceMeta]:
    """Yield the ``limit`` most recent traces, newest first."""
    metas = list_traces(traces_dir=traces_dir)
    for meta in reversed(metas[-limit:]):
        yield meta
