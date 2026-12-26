@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "P=.venv\Scripts\python.exe"
if not exist "%P%" (
  echo Lan dau su dung. Can Python 3.12 x64 va ket noi Internet de cai thu vien.
  choice /C YN /M "Tao moi truong .venv rieng tai day"
  if errorlevel 2 exit /b 1
  py -3.12 -m venv .venv
  if errorlevel 1 goto error
)
"%P%" -B -c "import torch,cv2,ultralytics,onnxruntime,lap,shapely,yaml,scipy,psutil" >nul 2>&1
if errorlevel 1 (
  "%P%" -m pip install -r requirements.txt
  if errorlevel 1 goto error
)
:menu
echo.
echo [1] Phat hien tren video mau va luu ho so
echo [2] Dashboard duyet ho so
echo [3] Ve ROI tren video
echo [4] Thoat
choice /C 1234 /N /M "Chon 1-4: "
if errorlevel 4 exit /b 0
if errorlevel 3 goto roi
if errorlevel 2 goto dash
"%P%" -B demo.py monitor
if errorlevel 1 goto error
goto menu
:dash
"%P%" -B demo.py dashboard
if errorlevel 1 goto error
goto menu
:roi
"%P%" -B demo.py roi
if errorlevel 1 goto error
goto menu
:error
echo Loi. Xem huong dan README.md va thong bao ben tren.
pause
exit /b 1
