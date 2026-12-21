@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
set "PY=.venv-demo\Scripts\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -B -X utf8 scripts\gt_editor\app.py
if errorlevel 1 pause
popd
endlocal
