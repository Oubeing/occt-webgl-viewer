@echo off
rem ===========================================================================
rem  Step 1 / 4 : install Emscripten SDK + Ninja
rem  Requires: git, python 3, cmake (3.16+) on PATH.
rem ===========================================================================
setlocal
call "%~dp0env.bat"

if not exist "%WASM_TOOLCHAIN%" mkdir "%WASM_TOOLCHAIN%"

if not exist "%EMSDK_DIR%\emsdk.py" (
  echo [1/3] Cloning emsdk into "%EMSDK_DIR%" ...
  git clone --depth 1 https://github.com/emscripten-core/emsdk.git "%EMSDK_DIR%" || goto :error
) else (
  echo [1/3] emsdk already present.
)

echo [2/3] Installing Emscripten 3.1.74 ...
cd /d "%EMSDK_DIR%"
python emsdk.py install 3.1.74 || goto :error
python emsdk.py activate 3.1.74 || goto :error

if not exist "%NINJA_DIR%\ninja.exe" (
  echo [3/3] Downloading Ninja ...
  if not exist "%NINJA_DIR%" mkdir "%NINJA_DIR%"
  powershell -NoProfile -Command "Invoke-WebRequest -Uri 'https://github.com/ninja-build/ninja/releases/download/v1.12.1/ninja-win.zip' -OutFile '%TEMP%\ninja-win.zip'" || goto :error
  powershell -NoProfile -Command "Expand-Archive -Path '%TEMP%\ninja-win.zip' -DestinationPath '%NINJA_DIR%' -Force" || goto :error
) else (
  echo [3/3] Ninja already present.
)

if not exist "%RAPIDJSON_DIR%\include\rapidjson\document.h" (
  echo [4/4] Downloading RapidJSON headers ...
  if not exist "%RAPIDJSON_DIR%" mkdir "%RAPIDJSON_DIR%"
  rem Use master, not the v1.1.0 tag: the tag's GenericStringRef assignment
  rem fails to compile with Emscripten 3.1.74 / clang 17.
  powershell -NoProfile -Command "Invoke-WebRequest -Uri 'https://github.com/Tencent/rapidjson/archive/refs/heads/master.tar.gz' -OutFile '%TEMP%\rapidjson.tar.gz'" || goto :error
  tar -xzf "%TEMP%\rapidjson.tar.gz" -C "%RAPIDJSON_DIR%" --strip-components=1 || goto :error
) else (
  echo [4/4] RapidJSON already present.
)

echo.
echo Done. Emscripten and RapidJSON are installed in "%WASM_TOOLCHAIN%".
exit /b 0

:error
echo.
echo *** FAILED: step 1 (emsdk installation) ***
exit /b 1
