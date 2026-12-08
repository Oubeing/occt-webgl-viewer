@echo off
rem ===========================================================================
rem  Step 3 / 4 : cross-compile Open CASCADE Technology (static) with Emscripten
rem  Only the toolkits required by the WebGL sample are enabled.
rem ===========================================================================
setlocal
call "%~dp0env.bat"

call "%EMSDK_DIR%\emsdk_env.bat" >nul 2>&1
set "PATH=%NINJA_DIR%;%PATH%"

if not exist "%OCCT_SRC%\CMakeLists.txt" (
  echo *** OCCT sources are not found in "%OCCT_SRC%"
  echo     Set OCCT_SRC in scripts\env.bat
  exit /b 1
)

echo [1/2] Configuring OCCT ...
emcmake cmake -G Ninja -S "%OCCT_SRC%" -B "%WASM_BUILD_DIR%\occt" ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DCMAKE_INSTALL_PREFIX="%OCCT_INSTALL%" ^
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 ^
  -DBUILD_LIBRARY_TYPE=Static ^
  -DBUILD_MODULE_FoundationClasses=ON ^
  -DBUILD_MODULE_ModelingData=ON ^
  -DBUILD_MODULE_ModelingAlgorithms=ON ^
  -DBUILD_MODULE_Visualization=ON ^
  -DBUILD_MODULE_ApplicationFramework=ON ^
  -DBUILD_MODULE_DataExchange=ON ^
  -DBUILD_MODULE_Draw=OFF ^
  -DBUILD_DOC_Overview=OFF ^
  -DBUILD_SAMPLES_QT=OFF ^
  -DUSE_TK=OFF ^
  -DUSE_XLIB=OFF ^
  -DUSE_GLES2=ON ^
  -DUSE_FREETYPE=ON ^
  -DUSE_RAPIDJSON=ON ^
  -D3RDPARTY_RAPIDJSON_INCLUDE_DIR="%RAPIDJSON_DIR%\include" ^
  -D3RDPARTY_FREETYPE_INCLUDE_DIR_ft2build="%FT_INSTALL%\include\freetype2" ^
  -D3RDPARTY_FREETYPE_INCLUDE_DIR_freetype2="%FT_INSTALL%\include\freetype2" ^
  -D3RDPARTY_FREETYPE_LIBRARY="%FT_INSTALL%\lib\libfreetype.a" ^
  -D3RDPARTY_FREETYPE_LIBRARY_DIR="%FT_INSTALL%\lib" || goto :error

echo [2/2] Building OCCT (this takes a while, ~20-40 min on 8-16 cores) ...
cmake --build "%WASM_BUILD_DIR%\occt" || goto :error
cmake --build "%WASM_BUILD_DIR%\occt" --target install || goto :error

echo.
echo Done. OCCT installed into "%OCCT_INSTALL%".
exit /b 0

:error
echo.
echo *** FAILED: step 3 (OCCT) ***
exit /b 1
