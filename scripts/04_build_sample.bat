@echo off
rem ===========================================================================
rem  Step 4 / 4 : build the WebGL sample itself and assemble the "dist" folder
rem ===========================================================================
setlocal
call "%~dp0env.bat"

call "%EMSDK_DIR%\emsdk_env.bat" >nul 2>&1
set "PATH=%NINJA_DIR%;%PATH%"

echo [1/2] Configuring the sample ...
emcmake cmake -G Ninja -S "%ROOT%" -B "%SAMPLE_BUILD%" ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DOpenCASCADE_DIR="%OCCT_INSTALL%\lib\cmake\opencascade" ^
  -Dfreetype_DIR="%FT_INSTALL%\lib\cmake\freetype" || goto :error

echo [2/2] Building the sample ...
cmake --build "%SAMPLE_BUILD%" || goto :error

echo.
echo Done. Open the viewer with:
echo   scripts\05_serve.bat
echo   http://localhost:8080/
exit /b 0

:error
echo.
echo *** FAILED: step 4 (sample) ***
exit /b 1
