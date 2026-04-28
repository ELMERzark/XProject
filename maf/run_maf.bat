@echo off
setlocal
rem Keep this file in sync with run_maf.sh.
set "MAF_ROOT=%~dp0"
set "MAF_CONFIG=%MAF_ROOT%run_maf.env"
set "MAF_HAS_PROCESS_CONFIG="

pushd "%MAF_ROOT%" >nul

if defined MAF_PYTHON set "MAF_HAS_PROCESS_CONFIG=1"
if defined MAF_VENV_DIR set "MAF_HAS_PROCESS_CONFIG=1"

if not defined MAF_HAS_PROCESS_CONFIG if exist "%MAF_CONFIG%" (
    for /f "usebackq tokens=1,* delims==" %%A in ("%MAF_CONFIG%") do (
        if /I "%%A"=="MAF_PYTHON" set "MAF_PYTHON=%%B"
        if /I "%%A"=="MAF_VENV_DIR" set "MAF_VENV_DIR=%%B"
    )
)

if defined MAF_PYTHON (
    set "MAF_PY=%MAF_PYTHON%"
) else if defined MAF_VENV_DIR (
    set "MAF_PY=%MAF_VENV_DIR%\Scripts\python.exe"
) else (
    set "MAF_PY=..\maf_venv\Scripts\python.exe"
)

if not exist "%MAF_PY%" (
    echo MAF python not found: %MAF_PY%
    echo Set MAF_PYTHON or MAF_VENV_DIR in the environment, or copy run_maf.env.example to run_maf.env.
    popd >nul
    exit /b 1
)
"%MAF_PY%" -B "%MAF_ROOT%code\run_workflow.py" %*
set "MAF_EXIT=%ERRORLEVEL%"
popd >nul
exit /b %MAF_EXIT%
