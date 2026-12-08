# ------------------------------------------------------------------------------
#  OCCT WebGL sample - reproduction project
#
#  Builds a WebAssembly module (occt-webgl-sample.js + .wasm) out of
#  Open CASCADE Technology visualization stack and bundles it with a small
#  HTML/JavaScript front-end.
#
#  This CMake project must be configured through Emscripten toolchain:
#     emcmake cmake -S . -B build -G Ninja ^
#        -DCMAKE_BUILD_TYPE=Release ^
#        -DOpenCASCADE_DIR=<occt-install>/lib/cmake/opencascade ^
#        -Dfreetype_DIR=<freetype-install>/lib/cmake/freetype
#     cmake --build build
# ------------------------------------------------------------------------------
cmake_minimum_required(VERSION 3.16)

project(occt-webgl-sample CXX)

set(APP_VERSION_MAJOR 1)
set(APP_VERSION_MINOR 0)
set(APP_TARGET occt-webgl-sample)

if (NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set (CMAKE_BUILD_TYPE "Release" CACHE STRING "Build type" FORCE)
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# ==============================================================================
# Build tuning knobs
# ==============================================================================
set(APP_INITIAL_MEMORY_MB 64  CACHE STRING "Initial WASM heap size, MB")
set(APP_MAX_MEMORY_MB     4096 CACHE STRING "Maximum WASM heap size, MB")
set(APP_STACK_SIZE_MB     5    CACHE STRING "WASM stack size, MB")
set(APP_ENABLE_ASSERTIONS OFF CACHE BOOL   "Enable Emscripten runtime assertions")
set(APP_SOURCE_MAP_BASE   ""   CACHE STRING "Path to source map server for debugging C++ code, e.g. http://localhost:9090/")

# Path to the post-JS file that wires the module to the HTML page.
set(APP_POST_JS "${CMAKE_CURRENT_SOURCE_DIR}/web/occt-webgl-viewer.js")

# ==============================================================================
# Compiler / linker flags
# ==============================================================================
# Embind (C++ <-> JavaScript bindings) is a *link time* option; passing it to the
# compiler produces "linker flag ignored during compilation" warnings.
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -fexceptions")

if (NOT "${APP_SOURCE_MAP_BASE}" STREQUAL "")
  set(CMAKE_CXX_FLAGS_DEBUG "-g4 --source-map-base ${APP_SOURCE_MAP_BASE}")
  set(CMAKE_EXE_LINKER_FLAGS_DEBUG "-g4")
endif()

set(APP_LINK_FLAGS "")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} --bind")                           # Embind
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sWASM=1")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sMAX_WEBGL_VERSION=2")             # WebGL 2.0 required
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sMODULARIZE=1")                    # factory function instead of globals
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sEXPORT_NAME=createOccViewerModule")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sALLOW_MEMORY_GROWTH=1")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sINITIAL_MEMORY=${APP_INITIAL_MEMORY_MB}MB")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sMAXIMUM_MEMORY=${APP_MAX_MEMORY_MB}MB")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sSTACK_SIZE=${APP_STACK_SIZE_MB}MB")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sFILESYSTEM=1")                    # needed by async file loading (cubemap)
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sEXPORTED_RUNTIME_METHODS=UTF8ToString,stringToUTF8,lengthBytesUTF8")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sEXPORTED_FUNCTIONS=_main,_malloc,_free")
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sDISABLE_EXCEPTION_CATCHING=0")    # OCCT throws Standard_Failure
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sENVIRONMENT=web")
if (APP_ENABLE_ASSERTIONS)
  set(APP_LINK_FLAGS "${APP_LINK_FLAGS} -sASSERTIONS=2")
endif()
# post-JS: appended after the generated module code, contains the page glue
set(APP_LINK_FLAGS "${APP_LINK_FLAGS} --extern-post-js ${APP_POST_JS}")

set(CMAKE_EXE_LINKER_FLAGS "${CMAKE_EXE_LINKER_FLAGS} ${APP_LINK_FLAGS}")

# ==============================================================================
# Sources
# ==============================================================================
INCLUDE_DIRECTORIES(${PROJECT_SOURCE_DIR}/src)

file(GLOB SOURCES "${PROJECT_SOURCE_DIR}/src/*.h" "${PROJECT_SOURCE_DIR}/src/*.cpp")
source_group ("Headers" FILES src/WasmOcctView.h)
source_group ("Sources" FILES src/WasmOcctView.cpp src/main.cpp)

# ==============================================================================
# FreeType (required by TKService for text rendering)
# ==============================================================================
# FreeType 2.13 installs a CMake package config exporting the "freetype" target;
# CMake's built-in FindFreetype module exports "Freetype::Freetype" instead.
# Both flavours are supported, so that the project works with any FreeType build.
find_package(freetype CONFIG QUIET)
if (NOT freetype_FOUND)
  find_package(Freetype REQUIRED)
endif()
if (TARGET freetype)
  set(APP_FREETYPE_TARGET freetype)
elseif (TARGET Freetype::Freetype)
  set(APP_FREETYPE_TARGET Freetype::Freetype)
else()
  set(APP_FREETYPE_TARGET ${FREETYPE_LIBRARIES})
endif()
message (STATUS "Using FreeType: ${APP_FREETYPE_TARGET}")

# ==============================================================================
# Open CASCADE Technology (static libraries built for WebAssembly)
# ==============================================================================
find_package(OpenCASCADE REQUIRED)
if(OpenCASCADE_FOUND)
  message (STATUS "Using OpenCASCADE ${OpenCASCADE_VERSION} from \"${OpenCASCADE_DIR}\"" )
  INCLUDE_DIRECTORIES(${OpenCASCADE_INCLUDE_DIR})
  LINK_DIRECTORIES(${OpenCASCADE_LIBRARY_DIR})
else()
  message(FATAL_ERROR "Could not find OpenCASCADE, please set OpenCASCADE_DIR variable." )
endif()

# Link order matters for static libraries: dependants first, dependencies last.
# TKDESTEP / TKDEIGES / TKDESTL pull in the Data Exchange readers for
# STEP/IGES/STL; TKDEGLTF / TKDEOBJ handle mesh formats via XCAF.
set(OpenCASCADE_LIBS
  TKRWMesh TKDEGLTF TKDEOBJ TKDEPLY TKDESTEP TKDEIGES TKDESTL
  TKXSBase TKDE TKBool TKBinXCAF TKBin TKBinL
  TKOpenGles TKXCAF TKVCAF TKCAF TKV3d TKHLR TKMesh TKService
  TKShHealing TKPrim TKTopAlgo TKGeomAlgo TKBRep TKGeomBase
  TKG3d TKG2d TKMath TKLCAF TKCDF TKernel)

add_executable(${APP_TARGET} ${SOURCES})
target_link_libraries(${APP_TARGET} ${OpenCASCADE_LIBS} ${APP_FREETYPE_TARGET})

set_target_properties(${APP_TARGET} PROPERTIES
  OUTPUT_NAME "${APP_TARGET}"
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/dist")

# ==============================================================================
# Deploy: javascript + wasm + html + models into a single folder
# ==============================================================================
set(APP_DIST_DIR "${CMAKE_BINARY_DIR}/dist")
add_custom_command(TARGET ${APP_TARGET} POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E make_directory "${APP_DIST_DIR}"
  COMMAND ${CMAKE_COMMAND} -E copy_if_different "${CMAKE_CURRENT_SOURCE_DIR}/web/index.html"            "${APP_DIST_DIR}/index.html"
  COMMAND ${CMAKE_COMMAND} -E copy_if_different "${CMAKE_CURRENT_SOURCE_DIR}/web/occt-webgl-viewer.js"  "${APP_DIST_DIR}/occt-webgl-viewer.js"
  COMMAND ${CMAKE_COMMAND} -E copy_directory       "${CMAKE_CURRENT_SOURCE_DIR}/web/models"             "${APP_DIST_DIR}/models"
  COMMENT "Copying web front-end into ${APP_DIST_DIR}")

install(TARGETS ${APP_TARGET} RUNTIME DESTINATION ".")
install(FILES ${CMAKE_BINARY_DIR}/dist/${APP_TARGET}.wasm DESTINATION "." OPTIONAL)
install(FILES ${CMAKE_CURRENT_SOURCE_DIR}/web/index.html DESTINATION ".")
install(DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/web/models DESTINATION ".")
