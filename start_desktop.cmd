@echo off
setlocal
cd /d "%~dp0"
rem Prefer a repository environment, then the team workspace environment.
set "PYTHON=.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=..\.venv-desktop\Scripts\python.exe"
if exist ".venv-cuda\Scripts\python.exe" set "PYTHON=.venv-cuda\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Create the Python environment first. See readme.md for the setup commands.
    pause
    exit /b 1
)
if not defined KANANA_MODEL_DIR if not exist "%LOCALAPPDATA%\KananaNotes\model\config.json" (
    if exist "..\models\kanana-1.5-2.1b-instruct-2505\config.json" set "KANANA_MODEL_DIR=%~dp0..\models\kanana-1.5-2.1b-instruct-2505"
)
"%PYTHON%" -B ui.py
if errorlevel 1 (
    echo The desktop app could not start. See readme.md for troubleshooting.
    pause
    exit /b 1
)
