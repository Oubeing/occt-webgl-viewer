@echo off
rem ===========================================================================
rem  Common environment for all build scripts.
rem
rem  Defaults assume this directory layout:
rem
rem    <parent>\
rem    |-- occt-webgl-sample\      <- this repository
rem    |-- OCCT-7_9_0\            <- OCCT 7.9.0 sources
rem    `-- _wasm_toolchain\       <- emsdk / ninja / freetype / rapidjson
rem
rem  If your layout differs, either export the variables before calling a
rem  script, or create scripts\env.local.bat (git-ignored) containing plain
rem  "set VAR=..." lines. No other file has to be edited.
rem ===========================================================================
setlocal

for %%i in ("%~dp0..") do set "ROOT=%%~fi"
for %%i in ("%ROOT%\..") do set "PARENT=%%~fi"

rem --- optional machine-specific overrides -----------------------------------
if exist "%~dp0env.local.bat" call "%~dp0env.local.bat"

rem --- toolchain root (emsdk / ninja / freetype / rapidjson sources) ---------
if not defined WASM_TOOLCHAIN set "WASM_TOOLCHAIN=%PARENT%\_wasm_toolchain"
set "EMSDK_DIR=%WASM_TOOLCHAIN%\emsdk"
set "NINJA_DIR=%WASM_TOOLCHAIN%\ninja"
set "FREETYPE_SRC=%WASM_TOOLCHAIN%\freetype-VER-2-13-3"
set "RAPIDJSON_DIR=%WASM_TOOLCHAIN%\rapidjson"

rem --- OCCT sources ---------------------------------------------------------
if not defined OCCT_SRC set "OCCT_SRC=%PARENT%\OCCT-7_9_0"

rem --- build output ---------------------------------------------------------
if not defined WASM_BUILD_DIR set "WASM_BUILD_DIR=%WASM_TOOLCHAIN%\build"
set "FT_INSTALL=%WASM_BUILD_DIR%\freetype"
set "OCCT_INSTALL=%WASM_BUILD_DIR%\occt-install"
set "SAMPLE_BUILD=%WASM_BUILD_DIR%\sample"
set "DIST_DIR=%SAMPLE_BUILD%\dist"

endlocal & (
  set "ROOT=%ROOT%"
  set "WASM_TOOLCHAIN=%WASM_TOOLCHAIN%"
  set "EMSDK_DIR=%EMSDK_DIR%"
  set "NINJA_DIR=%NINJA_DIR%"
  set "FREETYPE_SRC=%FREETYPE_SRC%"
  set "RAPIDJSON_DIR=%RAPIDJSON_DIR%"
  set "OCCT_SRC=%OCCT_SRC%"
  set "WASM_BUILD_DIR=%WASM_BUILD_DIR%"
  set "FT_INSTALL=%FT_INSTALL%"
  set "OCCT_INSTALL=%OCCT_INSTALL%"
  set "SAMPLE_BUILD=%SAMPLE_BUILD%"
  set "DIST_DIR=%DIST_DIR%"
)
