"""Hybrid-mode (V8 redo) spec / result file format for level_designer tasks.

Why this exists:
  V8 attempted live HTTP MCP from MAF subprocess → Editor's embedded
  Python. Two structural blockers (TickBus not firing in Edit Mode;
  daemon thread starvation in embedded Python) made it unreliable.

  Hybrid mode keeps MAF as a subprocess (LLM call, decompose, apply
  source files for non-level tasks) but routes ``level_designer``
  tasks through a file-based queue:

      MAF subprocess                  Editor (main thread)
      ──────────────                  ────────────────────
      write spec.json     ────►       (user runs xxproject_mcp.pump())
      poll result.json    ◄────       write result.json (atomic)

  This module is the **schema layer**: filenames, dict builders, dict
  parsers, atomic write. No I/O orchestration (that lives in apply.py
  + maf_pump.py). No knowledge of LLM / azlmbr / git.

Schema is versioned (``SCHEMA_VERSION``); a parser sees a wrong-version
file and refuses with :class:`SpecParseError` / :class:`ResultParseError`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional, Union

from .. import paths as _paths


SCHEMA_VERSION = 1

PathLike = Union[str, Path]


# --- exceptions ---


class SpecParseError(ValueError):
    """Raised when a spec dict doesn't match the v0 schema."""


class ResultParseError(ValueError):
    """Raised when a result dict doesn't match the v0 schema."""


# --- filenames + queue dir ---


def queue_dir(*, root: Optional[PathLike] = None) -> Path:
    """Resolve the queue directory; tests override via ``root=tmp_path``."""
    if root is not None:
        return Path(root)
    return _paths.MAF_ROOT / "mcp_queue"


def spec_filename(task_id: str, attempt: int) -> str:
    """``"TaO0YBn.attempt1.spec.json"``"""
    if not task_id:
        raise ValueError("task_id must be non-empty")
    if attempt < 1:
        raise ValueError(f"attempt must be >= 1, got {attempt}")
    return f"{task_id}.attempt{attempt}.spec.json"


def result_filename(task_id: str, attempt: int) -> str:
    """``"TaO0YBn.attempt1.result.json"``"""
    if not task_id:
        raise ValueError("task_id must be non-empty")
    if attempt < 1:
        raise ValueError(f"attempt must be >= 1, got {attempt}")
    return f"{task_id}.attempt{attempt}.result.json"


# --- expected name extraction ---


def derive_expected_entity_names(mcp_batch: Iterable[dict]) -> list[str]:
    """Pull every ``entity_create`` op's ``args.name`` from the batch.

    Same name appearing N times → list contains it N times. The pump's
    self_verify counts occurrences.

    Skips: non-dict ops, non-``entity_create`` tools, missing/non-string
    /empty names. v0 covers only ``entity_create`` because that's the
    only entity-creating tool whose name is user-specified (prefab
    instantiation gets engine-assigned container names).
    """
    out: list[str] = []
    for op in mcp_batch:
        if not isinstance(op, dict):
            continue
        if op.get("tool") != "entity_create":
            continue
        args = op.get("args")
        if not isinstance(args, dict):
            continue
        name = args.get("name")
        if isinstance(name, str) and name:
            out.append(name)
    return out


# --- spec dict builder ---


def build_spec_dict(
    *,
    task_id: str,
    feature_id: str,
    attempt: int,
    max_attempts: int,
    summary: str,
    mcp_batch: Iterable[dict],
    created_at: str,
    specialist_role: str = "level_designer",
    level_save: bool = True,
) -> dict:
    """Construct the spec dict MAF subprocess writes to disk.

    ``expected_entity_names`` is auto-derived from ``mcp_batch`` —
    callers don't pass it (single source of truth: the batch itself).
    """
    batch_list = [dict(op) for op in mcp_batch]   # shallow copy + materialize
    return {
        "version": SCHEMA_VERSION,
        "task_id": task_id,
        "feature_id": feature_id,
        "attempt": int(attempt),
        "max_attempts": int(max_attempts),
        "specialist_role": specialist_role,
        "summary": summary,
        "created_at": created_at,
        "mcp_batch": batch_list,
        "post_apply": {
            "level_save": bool(level_save),
            "self_verify": {
                "kind": "entity_names_present",
                "expected_entity_names": derive_expected_entity_names(batch_list),
            },
        },
    }


# --- spec parser ---


@dataclass(frozen=True)
class ParsedSpec:
    """Read-only parsed spec — what the Editor pump consumes."""

    version: int
    task_id: str
    feature_id: str
    attempt: int
    max_attempts: int
    specialist_role: str
    summary: str
    created_at: str
    mcp_batch: tuple[dict, ...]
    level_save_requested: bool
    self_verify_kind: str
    expected_entity_names: tuple[str, ...]


def parse_spec_dict(raw: Any) -> ParsedSpec:
    """Validate + convert a JSON-loaded spec dict. Raises SpecParseError."""
    if not isinstance(raw, dict):
        raise SpecParseError(f"spec must be a JSON object, got {type(raw).__name__}")

    version = raw.get("version")
    if version != SCHEMA_VERSION:
        raise SpecParseError(
            f"spec version {version!r} not supported (this build expects {SCHEMA_VERSION})"
        )

    task_id = _require_str(raw, "task_id")
    feature_id = _require_str(raw, "feature_id", allow_empty=True)
    attempt = _require_positive_int(raw, "attempt")
    max_attempts = _require_positive_int(raw, "max_attempts")
    specialist_role = _require_str(raw, "specialist_role")
    summary = str(raw.get("summary") or "")
    created_at = _require_str(raw, "created_at")

    mcp_batch_raw = raw.get("mcp_batch")
    if not isinstance(mcp_batch_raw, list):
        raise SpecParseError("mcp_batch must be a list")
    for i, op in enumerate(mcp_batch_raw):
        if not isinstance(op, dict):
            raise SpecParseError(f"mcp_batch[{i}] must be an object")
        if not isinstance(op.get("tool"), str) or not op["tool"]:
            raise SpecParseError(f"mcp_batch[{i}].tool missing or not a string")
        args = op.get("args", {})
        if not isinstance(args, dict):
            raise SpecParseError(f"mcp_batch[{i}].args must be an object (or omitted)")

    post_apply = raw.get("post_apply")
    if not isinstance(post_apply, dict):
        raise SpecParseError("post_apply must be an object")
    level_save_requested = bool(post_apply.get("level_save"))

    self_verify = post_apply.get("self_verify")
    if not isinstance(self_verify, dict):
        raise SpecParseError("post_apply.self_verify must be an object")
    sv_kind = _require_str(self_verify, "kind", _ctx="post_apply.self_verify")
    if sv_kind != "entity_names_present":
        raise SpecParseError(
            f"post_apply.self_verify.kind {sv_kind!r} not supported in v0 "
            "(only 'entity_names_present')"
        )
    expected = self_verify.get("expected_entity_names")
    if not isinstance(expected, list):
        raise SpecParseError("post_apply.self_verify.expected_entity_names must be a list")
    for i, name in enumerate(expected):
        if not isinstance(name, str) or not name:
            raise SpecParseError(
                f"post_apply.self_verify.expected_entity_names[{i}] must be a non-empty string"
            )

    return ParsedSpec(
        version=version,
        task_id=task_id,
        feature_id=feature_id,
        attempt=attempt,
        max_attempts=max_attempts,
        specialist_role=specialist_role,
        summary=summary,
        created_at=created_at,
        mcp_batch=tuple(mcp_batch_raw),
        level_save_requested=level_save_requested,
        self_verify_kind=sv_kind,
        expected_entity_names=tuple(expected),
    )


# --- result dict builder + parser ---


def build_result_dict(
    *,
    task_id: str,
    attempt: int,
    spec_file: str,
    started_at: str,
    completed_at: str,
    ok: bool,
    error: Optional[str],
    batch_count: int,
    batch_failed_at: Optional[int],
    batch_op_results: list[dict],
    level_save_attempted: bool,
    level_save_ok: bool,
    level_save_error: Optional[str],
    level_name: Optional[str],
    self_verify_ok: bool,
    self_verify_expected_count: int,
    self_verify_found_count: int,
    self_verify_missing: list[str],
    scene_snapshot: list[dict],
    editor_pid: Optional[int] = None,
    xxproject_mcp_version: Optional[str] = None,
) -> dict:
    """Construct the result dict the Editor pump writes."""
    return {
        "version": SCHEMA_VERSION,
        "task_id": task_id,
        "attempt": int(attempt),
        "spec_file": spec_file,
        "started_at": started_at,
        "completed_at": completed_at,
        "ok": bool(ok),
        "error": error,
        "batch": {
            "count": int(batch_count),
            "failed_at": batch_failed_at,
            "results": list(batch_op_results),
        },
        "level_save": {
            "attempted": bool(level_save_attempted),
            "ok": bool(level_save_ok),
            "level_name": level_name,
            "error": level_save_error,
        },
        "self_verify": {
            "kind": "entity_names_present",
            "ok": bool(self_verify_ok),
            "expected_count": int(self_verify_expected_count),
            "found_count": int(self_verify_found_count),
            "missing": list(self_verify_missing),
            "scene_snapshot": list(scene_snapshot),
        },
        "editor_pid": editor_pid,
        "xxproject_mcp_version": xxproject_mcp_version,
    }


@dataclass(frozen=True)
class ParsedResult:
    """Read-only parsed result — what MAF subprocess consumes."""

    version: int
    task_id: str
    attempt: int
    spec_file: str
    started_at: str
    completed_at: str
    ok: bool
    error: Optional[str]
    batch_count: int
    batch_failed_at: Optional[int]
    batch_op_results: tuple[dict, ...]
    level_save_attempted: bool
    level_save_ok: bool
    level_save_error: Optional[str]
    level_name: Optional[str]
    self_verify_ok: bool
    self_verify_expected_count: int
    self_verify_found_count: int
    self_verify_missing: tuple[str, ...]
    scene_snapshot: tuple[dict, ...]
    editor_pid: Optional[int]
    xxproject_mcp_version: Optional[str]


def parse_result_dict(raw: Any) -> ParsedResult:
    """Validate + convert a JSON-loaded result dict. Raises ResultParseError."""
    if not isinstance(raw, dict):
        raise ResultParseError(f"result must be a JSON object, got {type(raw).__name__}")

    version = raw.get("version")
    if version != SCHEMA_VERSION:
        raise ResultParseError(
            f"result version {version!r} not supported (this build expects {SCHEMA_VERSION})"
        )

    task_id = _require_str(raw, "task_id")
    attempt = _require_positive_int(raw, "attempt")
    spec_file = _require_str(raw, "spec_file")
    started_at = _require_str(raw, "started_at")
    completed_at = _require_str(raw, "completed_at")
    if "ok" not in raw or not isinstance(raw["ok"], bool):
        raise ResultParseError("result.ok must be a bool")
    ok = raw["ok"]
    error = raw.get("error")
    if error is not None and not isinstance(error, str):
        raise ResultParseError("result.error must be string or null")

    batch = raw.get("batch")
    if not isinstance(batch, dict):
        raise ResultParseError("result.batch must be an object")
    batch_count = _require_int(batch, "count", _ctx="batch")
    failed_at = batch.get("failed_at")
    if failed_at is not None and (not isinstance(failed_at, int) or failed_at < 0):
        raise ResultParseError("batch.failed_at must be non-negative int or null")
    batch_op_results = batch.get("results") or []
    if not isinstance(batch_op_results, list):
        raise ResultParseError("batch.results must be a list")

    ls = raw.get("level_save")
    if not isinstance(ls, dict):
        raise ResultParseError("result.level_save must be an object")
    ls_attempted = bool(ls.get("attempted"))
    ls_ok = bool(ls.get("ok"))
    ls_name = ls.get("level_name")
    if ls_name is not None and not isinstance(ls_name, str):
        raise ResultParseError("level_save.level_name must be string or null")
    ls_error = ls.get("error")
    if ls_error is not None and not isinstance(ls_error, str):
        raise ResultParseError("level_save.error must be string or null")

    sv = raw.get("self_verify")
    if not isinstance(sv, dict):
        raise ResultParseError("result.self_verify must be an object")
    sv_kind = _require_str(sv, "kind", _ctx="self_verify")
    if sv_kind != "entity_names_present":
        raise ResultParseError(f"self_verify.kind {sv_kind!r} not supported in v0")
    sv_ok = bool(sv.get("ok"))
    sv_expected = _require_int(sv, "expected_count", _ctx="self_verify")
    sv_found = _require_int(sv, "found_count", _ctx="self_verify")
    sv_missing_raw = sv.get("missing", [])
    if not isinstance(sv_missing_raw, list):
        raise ResultParseError("self_verify.missing must be a list")
    snapshot_raw = sv.get("scene_snapshot", [])
    if not isinstance(snapshot_raw, list):
        raise ResultParseError("self_verify.scene_snapshot must be a list")

    editor_pid = raw.get("editor_pid")
    if editor_pid is not None and not isinstance(editor_pid, int):
        raise ResultParseError("editor_pid must be int or null")
    mcp_version = raw.get("xxproject_mcp_version")
    if mcp_version is not None and not isinstance(mcp_version, str):
        raise ResultParseError("xxproject_mcp_version must be string or null")

    return ParsedResult(
        version=version,
        task_id=task_id,
        attempt=attempt,
        spec_file=spec_file,
        started_at=started_at,
        completed_at=completed_at,
        ok=ok,
        error=error,
        batch_count=batch_count,
        batch_failed_at=failed_at,
        batch_op_results=tuple(batch_op_results),
        level_save_attempted=ls_attempted,
        level_save_ok=ls_ok,
        level_save_error=ls_error,
        level_name=ls_name,
        self_verify_ok=sv_ok,
        self_verify_expected_count=sv_expected,
        self_verify_found_count=sv_found,
        self_verify_missing=tuple(sv_missing_raw),
        scene_snapshot=tuple(snapshot_raw),
        editor_pid=editor_pid,
        xxproject_mcp_version=mcp_version,
    )


# --- atomic write ---


def atomic_write_json(path: PathLike, data: Any) -> None:
    """Write to ``{path}.tmp`` then atomic-rename. Readers polling for
    ``*.result.json`` never see a half-written file."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    # ``Path.replace`` is atomic on both POSIX and Windows (since Python 3.3).
    tmp.replace(p)


# --- internal helpers ---


def _require_str(d: dict, key: str, *, allow_empty: bool = False, _ctx: str = "spec") -> str:
    v = d.get(key)
    if not isinstance(v, str):
        raise SpecParseError(f"{_ctx}.{key} must be a string, got {type(v).__name__}")
    if not allow_empty and not v:
        raise SpecParseError(f"{_ctx}.{key} must be non-empty")
    return v


def _require_positive_int(d: dict, key: str, *, _ctx: str = "spec") -> int:
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise SpecParseError(f"{_ctx}.{key} must be a positive int, got {v!r}")
    return v


def _require_int(d: dict, key: str, *, _ctx: str = "result") -> int:
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, int):
        raise ResultParseError(f"{_ctx}.{key} must be an int, got {v!r}")
    return v
