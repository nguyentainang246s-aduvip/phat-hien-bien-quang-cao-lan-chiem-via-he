@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 2
set "PYTHONHOME="
set "PYTHONPATH="
set "PY=.venv-demo\Scripts\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
if /i "%~1"=="--no-open" goto silent
"%PY%" -B -X utf8 -m scripts.table_proof --open
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" pause
goto done
:silent
"%PY%" -B -X utf8 -m scripts.table_proof
set "RC=%ERRORLEVEL%"
:done
popd
endlocal & exit /b %RC%
