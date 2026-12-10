@echo off
setlocal
chcp 65001 >nul 2>&1
set "PYTHONUTF8=1"
python "%~dp0mr47be_terminal.py" %*
if "%~1"=="" pause
