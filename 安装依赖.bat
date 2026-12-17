@echo off
chcp 65001 >nul
setlocal
set PLAYWRIGHT_SKIP_BROWSER_GC=1
cd /d "%~dp0"
set PYTHONUTF8=1
set "P=.venv-qwen\Scripts\python.exe"
if exist "%P%" goto deps
py -3.11 -m venv .venv-qwen || py -3.12 -m venv .venv-qwen || (for /f "delims=" %%i in ('uv python find 3.11') do "%%i" -m venv .venv-qwen)
if not exist "%P%" goto fail
:deps
where ffmpeg >nul || winget install -e --id Gyan.FFmpeg || goto fail
"%P%" -m pip install --upgrade pip || goto fail
"%P%" -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu128 || goto fail
"%P%" -m pip install -r requirements.txt || goto fail
"%P%" -m playwright install chromium || goto fail
"%P%" launcher.py model || goto fail
"%P%" -m pip check
if errorlevel 1 goto fail
echo 操作结束
pause
exit /b 0
:fail
echo 操作失败，请检查上方错误和使用说明。
pause
exit /b 1
