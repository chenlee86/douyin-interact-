@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set "P=.venv-qwen\Scripts\python.exe"
"%P%" launcher.py check
if errorlevel 1 goto fail
echo 操作结束
pause
exit /b 0
:fail
echo 操作失败，请检查上方错误和使用说明。
pause
exit /b 1
