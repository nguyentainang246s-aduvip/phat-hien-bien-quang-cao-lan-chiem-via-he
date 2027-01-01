@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
if not exist ".venv-demo\Scripts\python.exe" (
    echo Can cai moi truong .venv-demo theo README.md
    pause
    popd
    exit /b 1
)
".venv-demo\Scripts\python.exe" -B -X utf8 src\dashboard\personal.py
set result=%errorlevel%
if errorlevel 1 pause
popd
exit /b %result%
