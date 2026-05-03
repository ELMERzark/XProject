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

:: Resolve Python interpreter. Flat goto chain (NOT nested if/else)
:: avoids cmd's delayed-expansion + paren-block quirks that bit us
:: twice in V10. Each candidate is checked + jumps to :py_resolved
:: on hit; falls through to error block at :py_not_found.

if defined MAF_PYTHON (
    set "MAF_PY=%MAF_PYTHON%"
    goto :py_check
)
if defined MAF_VENV_DIR (
    set "MAF_PY=%MAF_VENV_DIR%\Scripts\python.exe"
    goto :py_check
)

rem Default candidate 1: project-internal XXProject\maf_venv\
set "MAF_PY=%MAF_ROOT%..\maf_venv\Scripts\python.exe"
if exist "%MAF_PY%" goto :py_resolved

rem Default candidate 2: sibling-of-project Projects\maf_venv\
set "MAF_PY=%MAF_ROOT%..\..\maf_venv\Scripts\python.exe"
if exist "%MAF_PY%" goto :py_resolved

goto :py_not_found

:py_check
if exist "%MAF_PY%" goto :py_resolved
goto :py_not_found

:py_not_found
echo [maf] ERROR: python interpreter not found.
echo MAF_PYTHON   = "%MAF_PYTHON%"
echo MAF_VENV_DIR = "%MAF_VENV_DIR%"
echo MAF_ROOT     = "%MAF_ROOT%"
echo Searched:
echo   - %MAF_ROOT%..\maf_venv\Scripts\python.exe          (project-internal default)
echo   - %MAF_ROOT%..\..\maf_venv\Scripts\python.exe       (sibling-of-project default)
echo.
echo Quick fix in PowerShell:
echo   $env:MAF_PYTHON = "g:\AXX\O3DE\Projects\XXProject\maf_venv\Scripts\python.exe"
echo   .\run_maf.bat ^<args^>
echo.
echo Or create maf\run_maf.env (template at run_maf.env.example) with:
echo   MAF_VENV_DIR=g:\AXX\O3DE\Projects\XXProject\maf_venv
exit /b 1

:py_resolved
echo [maf] using python: %MAF_PY%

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
