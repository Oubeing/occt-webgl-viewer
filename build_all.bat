@echo off
rem ===========================================================================
rem  One-shot build: emsdk -> FreeType -> OCCT -> sample
rem ===========================================================================
setlocal
call "%~dp0scripts\env.bat"

if not exist "%EMSDK_DIR%\emsdk.py"          call "%~dp0scripts\01_install_emsdk.bat"    || exit /b 1
if not exist "%FT_INSTALL%\lib\freetype.a"  call "%~dp0scripts\02_build_freetype.bat"   || exit /b 1
if not exist "%OCCT_INSTALL%\lib"           call "%~dp0scripts\03_build_occt.bat"       || exit /b 1
call "%~dp0scripts\04_build_sample.bat" || exit /b 1

echo.
echo All steps completed.
echo   scripts\05_serve.bat   -^>   http://localhost:8080/
