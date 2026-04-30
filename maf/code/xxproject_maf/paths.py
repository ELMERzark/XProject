"""Centralized path constants for MAF V2 (per ADR-002).

All tool / supervisor / verifier code reads paths from this module instead
of hard-coding strings. Three roots come from environment (with safe defaults
for the canonical XXProject install); everything else is derived.
"""
from __future__ import annotations

import os
from pathlib import Path


def _env_path(name: str, default: str) -> Path:
    """Read an env var as a Path; fall back to ``default`` if unset/empty."""
    raw = os.environ.get(name) or default
    return Path(raw).resolve()


# Three configurable roots. run_maf.bat / run_maf.sh seed these from run_maf.env.
ENGINE_ROOT: Path = _env_path("MAF_ENGINE_ROOT", r"g:\AXX\O3DE\o3de")
PROJECT_ROOT: Path = _env_path("MAF_PROJECT_ROOT", r"g:\AXX\O3DE\Projects\XXProject")
VENV_DIR: Path = _env_path(
    "MAF_VENV_DIR", str(PROJECT_ROOT / "maf_venv")
)

# Derived paths — NOT overridable, by design (ADR-002).
PYTHON_EXE: Path = (
    Path(os.environ["MAF_PYTHON"]).resolve()
    if os.environ.get("MAF_PYTHON")
    else VENV_DIR / "Scripts" / "python.exe"
)
BUILD_DIR: Path = PROJECT_ROOT / "build" / "windows"
GEM_ROOT: Path = PROJECT_ROOT / "Gem"
MAF_ROOT: Path = PROJECT_ROOT / "maf"
MEMORY_DIR: Path = MAF_ROOT / "memory"
MEMORY_FILE: Path = MEMORY_DIR / "project_state.json"
AGENT_TRACES_DIR: Path = MEMORY_DIR / "agent_traces"
DESIGN_DIR: Path = MAF_ROOT / "design"
REPORTS_DIR: Path = MAF_ROOT / "reports"
PROMPTS_DIR: Path = MAF_ROOT / "code" / "prompts"


def reload_from_env() -> None:
    """Re-read all path constants from current env. Used by tests that mutate env."""
    global ENGINE_ROOT, PROJECT_ROOT, VENV_DIR, PYTHON_EXE
    global BUILD_DIR, GEM_ROOT, MAF_ROOT, MEMORY_DIR, MEMORY_FILE
    global AGENT_TRACES_DIR, DESIGN_DIR, REPORTS_DIR, PROMPTS_DIR
    ENGINE_ROOT = _env_path("MAF_ENGINE_ROOT", r"g:\AXX\O3DE\o3de")
    PROJECT_ROOT = _env_path("MAF_PROJECT_ROOT", r"g:\AXX\O3DE\Projects\XXProject")
    VENV_DIR = _env_path("MAF_VENV_DIR", str(PROJECT_ROOT / "maf_venv"))
    PYTHON_EXE = (
        Path(os.environ["MAF_PYTHON"]).resolve()
        if os.environ.get("MAF_PYTHON")
        else VENV_DIR / "Scripts" / "python.exe"
    )
    BUILD_DIR = PROJECT_ROOT / "build" / "windows"
    GEM_ROOT = PROJECT_ROOT / "Gem"
    MAF_ROOT = PROJECT_ROOT / "maf"
    MEMORY_DIR = MAF_ROOT / "memory"
    MEMORY_FILE = MEMORY_DIR / "project_state.json"
    AGENT_TRACES_DIR = MEMORY_DIR / "agent_traces"
    DESIGN_DIR = MAF_ROOT / "design"
    REPORTS_DIR = MAF_ROOT / "reports"
    PROMPTS_DIR = MAF_ROOT / "code" / "prompts"
