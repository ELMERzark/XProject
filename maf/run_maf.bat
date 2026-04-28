@echo off
setlocal
rem Keep this file in sync with run_maf.sh.
set "MAF_ROOT=%~dp0"
set "MAF_PY=%MAF_ROOT%..\maf_venv\Scripts\python.exe"
if not exist "%MAF_PY%" (
    echo maf_venv python not found: %MAF_PY%
    exit /b 1
)
"%MAF_PY%" -B "%MAF_ROOT%code\run_workflow.py" %*
exit /b %ERRORLEVEL%
