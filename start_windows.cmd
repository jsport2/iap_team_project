@echo off
setlocal
cd /d "%~dp0"
rem Launch the Tk desktop app with the pinned requirements in an isolated uv runtime.
where uv >nul 2>nul
if not errorlevel 1 (
    uv run --python 3.12 --with-requirements requirements.txt ui.py
    goto finish
)
if not exist ".kanana-bootstrap\Scripts\python.exe" (
    py -3 -m venv .kanana-bootstrap
    if errorlevel 1 goto failed
)
if not exist ".kanana-bootstrap\Scripts\uv.exe" (
    ".kanana-bootstrap\Scripts\python.exe" -m pip install "uv==0.8.22"
    if errorlevel 1 goto failed
)
".kanana-bootstrap\Scripts\uv.exe" run --python 3.12 --with-requirements requirements.txt ui.py
:finish
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup or execution failed. Install Python 3 with the py launcher or install uv, then retry.
pause
exit /b 1
