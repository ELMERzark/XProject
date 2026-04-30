"""Shared pytest config: make ``code/`` importable as a top-level path.

Tests run via ``pytest code/tests`` from ``maf/`` and need to ``from
xxproject_maf import ...``. Adding ``code/`` to ``sys.path`` here means we
don't need an installed package or a ``pyproject.toml`` for the alpha phase.
"""
from __future__ import annotations

import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))
