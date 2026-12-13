@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\Scripts\python.exe (
    python -m venv .venv || goto error
)
set "PY=.venv\Scripts\python.exe"
set "MODE=monitor"
echo [1] Monitor only   [2] Local speech   [3] AI preview   [4] Auto send
choice /c 1234 /m "Select a mode"
if errorlevel 255 goto error
if errorlevel 4 (set "MODE=send") else if errorlevel 3 (set "MODE=preview") else if errorlevel 2 (set "MODE=listen")
set "REQ=voice"
if "%MODE%"=="monitor" set "REQ=monitor"
if not exist .venv\%REQ%.ready (
    "%PY%" -m pip install -r requirements-%REQ%.txt || goto error
    "%PY%" -m playwright install chromium || goto error
    echo installed>.venv\%REQ%.ready
)
"%PY%" monitor.py --mode %MODE%
pause
exit /b
:error
echo Setup failed. Check Python 3.11 and network access.
pause
exit /b 1
