@echo off
rem ===========================================================================
rem  Serve the viewer over HTTP (WASM cannot be loaded from file://).
rem  Usage: scripts\05_serve.bat [port]
rem
rem  Serves the freshly built "dist" folder; if the project has not been built
rem  yet, the pre-built copy shipped in <project>\dist is served instead.
rem ===========================================================================
setlocal
call "%~dp0env.bat"

set "PORT=%~1"
if "%PORT%"=="" set "PORT=8080"

set "SERVE_DIR=%DIST_DIR%"
if not exist "%SERVE_DIR%\index.html" set "SERVE_DIR=%ROOT%\dist"
if not exist "%SERVE_DIR%\index.html" (
  echo *** No build found. Run scripts\04_build_sample.bat first.
  exit /b 1
)

echo Serving "%SERVE_DIR%" on http://localhost:%PORT%/
start "" http://localhost:%PORT%/
python -m http.server %PORT% --directory "%SERVE_DIR%"
