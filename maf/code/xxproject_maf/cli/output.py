"""CLI output formatting helpers.

Two output modes:
  - ``human`` (default) — column-aligned tables + section headers
  - ``json``            — machine-readable for piping / scripting

Why hand-rolled instead of ``rich`` / ``tabulate``?
  - Zero new deps for alpha.4. Rich is a heavy dependency for a project that
    just needs ``maf status`` to work.
  - The output is short by design (~< 200 lines per command). Manual column
    alignment is fine at that size.

If the CLI grows interactive features (progress bars, spinners) post-Phase γ,
we can swap to ``rich`` then.
"""
from __future__ import annotations

import json
from dataclasses import is_dataclass, asdict
from enum import Enum
from typing import Any, Iterable, Sequence


class OutputMode(str, Enum):
    HUMAN = "human"
    JSON = "json"


# --- generic helpers ---


def to_json(obj: Any, *, indent: int = 2) -> str:
    """JSON-encode pydantic / dataclass / dict / enum / list values uniformly."""
    return json.dumps(_to_jsonable(obj), ensure_ascii=False, indent=indent)


def _to_jsonable(obj: Any) -> Any:
    # pydantic models expose model_dump.
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if isinstance(obj, Enum):
        return obj.value
    if is_dataclass(obj) and not isinstance(obj, type):
        return _to_jsonable(asdict(obj))
    if isinstance(obj, dict):
        return {str(k): _to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [_to_jsonable(v) for v in obj]
    # Path-like → str
    if hasattr(obj, "__fspath__"):
        return str(obj)
    return obj


def format_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    *,
    max_col_width: int = 60,
    empty_text: str = "(none)",
) -> str:
    """Column-aligned plain-text table.

    Each cell is stringified; cells longer than ``max_col_width`` get
    truncated with an ellipsis. Width-2 chars (Chinese characters) are
    counted as 2 columns so alignment looks right in a terminal.
    """
    if not rows:
        return empty_text
    str_rows: list[list[str]] = [[_truncate(str(c), max_col_width) for c in row] for row in rows]
    str_headers: list[str] = [_truncate(h, max_col_width) for h in headers]
    widths = [_display_width(h) for h in str_headers]
    for row in str_rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], _display_width(cell))
    sep = "  "
    lines = [sep.join(_pad(h, widths[i]) for i, h in enumerate(str_headers))]
    lines.append(sep.join("-" * w for w in widths))
    for row in str_rows:
        lines.append(sep.join(_pad(c, widths[i]) for i, c in enumerate(row)))
    return "\n".join(lines)


def section(title: str, body: str) -> str:
    """Header + body; used to stitch multiple sections in ``maf status``."""
    bar = "=" * len(title)
    return f"{title}\n{bar}\n{body}"


def _display_width(s: str) -> int:
    """Approximate terminal width: count CJK / fullwidth chars as 2 columns."""
    w = 0
    for ch in s:
        cp = ord(ch)
        # Rough heuristic: CJK Unified Ideographs / fullwidth ASCII / hiragana / katakana / hangul
        if (
            0x1100 <= cp <= 0x115F
            or 0x2E80 <= cp <= 0xA4CF
            or 0xAC00 <= cp <= 0xD7A3
            or 0xF900 <= cp <= 0xFAFF
            or 0xFE30 <= cp <= 0xFE4F
            or 0xFF00 <= cp <= 0xFF60
            or 0xFFE0 <= cp <= 0xFFE6
        ):
            w += 2
        else:
            w += 1
    return w


def _pad(s: str, width: int) -> str:
    pad = width - _display_width(s)
    return s + (" " * pad if pad > 0 else "")


def _truncate(s: str, max_width: int) -> str:
    if _display_width(s) <= max_width:
        return s
    out: list[str] = []
    used = 0
    for ch in s:
        cw = 2 if _display_width(ch) == 2 else 1
        if used + cw + 3 > max_width:  # +3 for "..."
            break
        out.append(ch)
        used += cw
    return "".join(out) + "..."
