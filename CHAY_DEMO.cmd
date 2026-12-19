@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
set "DEMO_PY=.venv-demo\Scripts\python.exe"
if not exist "%DEMO_PY%" goto missing
"%DEMO_PY%" -B -X utf8 scripts\launch_demo.py
set "result=%errorlevel%"
if "%result%"=="0" goto done
echo [LOI] Kiem tra Python 3.12 va .venv-demo theo phan "Cai lan dau" trong README.md.
goto failed
:missing
echo [LOI] Chua co .venv-demo. Xem phan "Cai lan dau" trong README.md hoac chay cac lenh sau trong thu muc du an.
echo   py -3.12 -m venv .venv-demo
echo   .venv-demo\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
set "result=1"
:failed
pause
:done
popd
exit /b %result%
