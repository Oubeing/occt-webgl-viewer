@echo off
rem ===========================================================================
rem  Step 2 / 4 : build a static FreeType library for WebAssembly.
rem  OCCT's TKService needs FreeType for text rendering (AIS_ViewCube, stats).
rem ===========================================================================
setlocal
call "%~dp0env.bat"

call "%EMSDK_DIR%\emsdk_env.bat" >nul 2>&1
set "PATH=%NINJA_DIR%;%PATH%"

if not exist "%FREETYPE_SRC%\CMakeLists.txt" (
  echo *** FreeType sources are not found in "%FREETYPE_SRC%"
  echo     Download https://github.com/freetype/freetype/archive/refs/tags/VER-2-13-3.tar.gz
  echo     and extract it there, or set FREETYPE_SRC in scripts\env.bat
  exit /b 1
)

echo [1/2] Configuring FreeType ...
emcmake cmake -G Ninja -S "%FREETYPE_SRC%" -B "%WASM_BUILD_DIR%\freetype" ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DCMAKE_INSTALL_PREFIX="%FT_INSTALL%" ^
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 ^
  -DBUILD_SHARED_LIBS=OFF ^
  -DFT_DISABLE_ZLIB=TRUE ^
  -DFT_DISABLE_BZIP2=TRUE ^
  -DFT_DISABLE_PNG=TRUE ^
  -DFT_DISABLE_HARFBUZZ=TRUE ^
  -DFT_DISABLE_BROTLI=TRUE || goto :error

echo [2/2] Building FreeType ...
cmake --build "%WASM_BUILD_DIR%\freetype" --target install || goto :error

echo.
echo Done. FreeType installed into "%FT_INSTALL%".
exit /b 0

:error
echo.
echo *** FAILED: step 2 (FreeType) ***
exit /b 1
