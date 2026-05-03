@echo off
:: MAF V2 Windows starter.
:: Reads run_maf.env (if present) -> probes maf_venv -> forwards to xxproject_maf.cli.main.
:: Hard constraints: ADR-001 (no git push) / ADR-002 (centralized paths) / ADR-008 (utf-8 + crlf).

setlocal EnableExtensions EnableDelayedExpansion

:: Force UTF-8 console + Python I/O encoding so Chinese feature text passes
:: cleanly through cmd.exe -> argv -> store -> stdout. Without this, chcp falls
:: back to the system OEM codepage (e.g. 936 on Chinese Windows) and garbles
:: any non-ASCII args. We restore on exit via setlocal scope.
chcp 65001 >nul 2>&1
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

set "MAF_ROOT=%~dp0"
set "MAF_CONFIG=%MAF_ROOT%run_maf.env"

:: Honor process-level env first; only fall back to run_maf.env if neither MAF_PYTHON nor MAF_VENV_DIR is set.
set "MAF_HAS_PROCESS_CONFIG="
if defined MAF_PYTHON set "MAF_HAS_PROCESS_CONFIG=1"
if defined MAF_VENV_DIR set "MAF_HAS_PROCESS_CONFIG=1"

if not defined MAF_HAS_PROCESS_CONFIG (
    if exist "%MAF_CONFIG%" (
        for /f "usebackq tokens=1,* delims==" %%A in ("%MAF_CONFIG%") do (
            set "_KEY=%%A"
            set "_VAL=%%B"
            rem Skip blank lines and comments (#) -- use rem not :: inside parens.
            if not "!_KEY!"=="" if not "!_KEY:~0,1!"=="#" (
                if /I "!_KEY!"=="MAF_PYTHON" set "MAF_PYTHON=!_VAL!"
                if /I "!_KEY!"=="MAF_VENV_DIR" set "MAF_VENV_DIR=!_VAL!"
                if /I "!_KEY!"=="MAF_ENGINE_ROOT" set "MAF_ENGINE_ROOT=!_VAL!"
                if /I "!_KEY!"=="MAF_PROJECT_ROOT" set "MAF_PROJECT_ROOT=!_VAL!"
                if /I "!_KEY!"=="MAF_LOG_LEVEL" set "MAF_LOG_LEVEL=!_VAL!"
            )
        )
    )
)

:: Resolve Python interpreter.
:: V10 fix: probe two default locations because user venvs land in
:: either spot in practice -- project-internal (XXProject/maf_venv/)
:: or sibling-of-project (Projects/maf_venv/). MAF_PYTHON / MAF_VENV_DIR
:: still take precedence when set.
if defined MAF_PYTHON (
    set "MAF_PY=%MAF_PYTHON%"
) else if defined MAF_VENV_DIR (
    set "MAF_PY=%MAF_VENV_DIR%\Scripts\python.exe"
) else (
    rem Try project-internal XXProject/maf_venv/ first; fall back to
    rem sibling-of-project Projects/maf_venv/ if missing. rem-not-:: in
    rem this nested else block, because :: is a label form that the
    rem cmd parser rejects inside parenthesized blocks.
    set "MAF_PY=%MAF_ROOT%..\maf_venv\Scripts\python.exe"
    if not exist "!MAF_PY!" set "MAF_PY=%MAF_ROOT%..\..\maf_venv\Scripts\python.exe"
)

if not exist "%MAF_PY%" (
    echo [maf] ERROR: python interpreter not found: %MAF_PY%
    echo.
    echo Searched defaults:
    echo   - %MAF_ROOT%..\maf_venv\Scripts\python.exe          (project-internal)
    echo   - %MAF_ROOT%..\..\maf_venv\Scripts\python.exe       (sibling-of-project)
    echo.
    echo Either:
    echo   1. Set MAF_PYTHON in environment or in run_maf.env, or
    echo   2. Set MAF_VENV_DIR pointing at a venv root, or
    echo   3. Place a venv at one of the searched defaults.
    echo.
    echo See docs\adr\ADR-002_engine_paths.md for path conventions.
    exit /b 1
)

:: Default engine / project roots if still unset (ADR-002 defaults).
if not defined MAF_ENGINE_ROOT set "MAF_ENGINE_ROOT=g:\AXX\O3DE\o3de"
if not defined MAF_PROJECT_ROOT set "MAF_PROJECT_ROOT=g:\AXX\O3DE\Projects\XXProject"
if not defined MAF_LOG_LEVEL set "MAF_LOG_LEVEL=INFO"

:: Make the maf/code/ folder importable so ``-m xxproject_maf.cli.main`` works
:: without installing the package. Preserve any existing PYTHONPATH.
if defined PYTHONPATH (
    set "PYTHONPATH=%MAF_ROOT%code;%PYTHONPATH%"
) else (
    set "PYTHONPATH=%MAF_ROOT%code"
)

:: Forward to CLI. -B avoids writing .pyc; -m runs the package entry.
"%MAF_PY%" -B -m xxproject_maf.cli.main %*
exit /b %ERRORLEVEL%
