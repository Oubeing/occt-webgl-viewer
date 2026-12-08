@echo off
chcp 65001 >nul
rem ===========================================================================
rem  Package dist/ into a self-contained single-file executable.
rem  Requires: Python 3 + pip (PyInstaller is installed on demand).
rem ===========================================================================
setlocal

for %%i in ("%~dp0..") do set "ROOT=%%~fi"
cd /d "%ROOT%" || exit /b 1

rem --- locate a Python 3 interpreter -----------------------------------------
set "PY=%PYTHON_EXE%"
if not defined PY (
  for /f "delims=" %%p in ('where python 2^>nul') do if not defined PY set "PY=%%p"
)
if not defined PY (
  echo [ERROR] Python 3 not found.
  echo         Install it from https://www.python.org/downloads/
  echo         or set PYTHON_EXE to the full path of python.exe
  exit /b 1
)
"%PY%" -c "import sys; sys.exit(0 if sys.version_info[0] >= 3 else 1)"
if errorlevel 1 (
  echo [ERROR] "%PY%" is not Python 3
  exit /b 1
)

if not exist "dist\index.html" (
  echo [ERROR] dist\ not found. Run scripts\04_build_sample.bat first.
  exit /b 1
)

echo [1/2] Installing PyInstaller if needed...
"%PY%" -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
  "%PY%" -m pip install -i https://pypi.org/simple pyinstaller
  if errorlevel 1 exit /b 1
)

echo [2/2] Building single-file exe (this can take 1-2 minutes)...
"%PY%" -m PyInstaller --noconfirm --clean --onefile --noconsole ^
  --name "OCCT-WebGL-Viewer" ^
  --add-data "%ROOT%\dist;dist" ^
  --distpath "%ROOT%" ^
  --workpath "%ROOT%\packaging\build" ^
  --specpath "%ROOT%\packaging" ^
  --exclude-module tkinter ^
  --exclude-module numpy ^
  "%ROOT%\packaging\launcher.py"
if errorlevel 1 exit /b 1

echo.
echo [OK] %ROOT%\OCCT-WebGL-Viewer.exe
echo      Double-click it; the viewer opens in your default browser.
endlocal
