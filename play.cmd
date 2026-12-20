@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Local environment missing. See README.md for setup.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -I -B -m petforge_bridge.web --open %*
if errorlevel 1 pause
