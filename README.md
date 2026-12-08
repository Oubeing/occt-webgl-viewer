# OCCT WebGL Viewer

**把 Open CASCADE Technology 7.9.0 官方 `samples/webgl` 复现成一个能直接构建、直接运行的多格式三维查看器。**

[![License: LGPL-2.1](https://img.shields.io/badge/license-LGPL--2.1%20%2B%20OCCT%20exception-blue.svg)](LICENSE)
[![OCCT](https://img.shields.io/badge/OCCT-7.9.0-1f6feb.svg)](https://dev.opencascade.org/)
[![Emscripten](https://img.shields.io/badge/Emscripten-3.1.74-f7df1e.svg)](https://emscripten.org/)
[![WebGL 2.0](https://img.shields.io/badge/WebGL-2.0-990000.svg)](https://www.khronos.org/webgl/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)](#构建)

**支持格式**：BREP · STEP · IGES · STL · OBJ · glTF / GLB
**开箱即用**：`OCCT-WebGL-Viewer.exe` 双击启动，无需 Python、emsdk 或本地服务脚本

![screenshot](docs/screenshot.png)

## 快速开始

| 方式 | 命令 / 操作 | 适合谁 |
|------|-------------|--------|
| **① 直接下载 exe** | 到 [Releases](../../releases/latest) 下载 `OCCT-WebGL-Viewer.exe`，双击 | 只想看模型 |
| **② 用预编译 dist** | `cd dist && python -m http.server 8080`，打开 <http://localhost:8080/> | 想改前端 |
| **③ 从源码构建** | 见下方[「构建」](#构建)，或 `build_all.bat` | 想改 C++ |



把 `OCCT-7_9_0/samples/webgl`（C++ + Emscripten + WebAssembly + WebGL 2.0 的 3D 浏览器查看器）
复现成一个**可以直接构建、直接运行**的独立工程：完整源码、CMake 脚本、构建脚本、前端页面全部内置，
并且修掉了官方样例在当前工具链下会导致「黑屏 / 编译失败 / 鼠标失效」的几处问题。

官方样例只能加载 BREP；本工程接入了 OCCT Data Exchange，**支持 BREP / STEP / IGES / STL / OBJ / glTF**
六种常用三维格式，XCAF 通道保留装配结构与零件颜色。

> **不想折腾构建？** 到 [Releases](../../releases/latest) 下载 `OCCT-WebGL-Viewer.exe`（约 15 MB）。
> 它是自包含启动器：把前端页面和 wasm 全部内嵌，自己起一个本地 HTTP 服务并打开默认浏览器，
> 不需要 Python、不需要 emsdk、不需要 `05_serve.bat`。关闭启动器窗口即停止服务。

```
浏览器 (WebGL 2.0 canvas)
   └── occt-webgl-sample.js / .wasm      ← Emscripten 产物（C++ 编译而来）
         ├── WasmOcctView        (AIS_ViewController 子类：视角、选择、ViewCube、地面)
         ├── OpenGl_GraphicDriver (OCCT 的 WebGL 后端)
         ├── Wasm_Window          (把 <canvas> 包装成 OCCT 的 Aspect_Window)
         └── TKernel/TKG3d/TKBRep/TKV3d/TKService/... (OCCT 静态库，交叉编译为 wasm)
```

---

---

## 0. 构建验证记录

本工程在下列环境中**实际构建并跑通**（不是"理论上可用"）：

| 项 | 值 |
|----|-----|
| 平台 | Windows 11 x64，20 逻辑核 |
| Emscripten | 3.1.74 (upstream, clang 17) |
| CMake / Ninja | 4.0.1 / 1.12.1 |
| FreeType | 2.13.3（wasm 静态库 `libfreetype.a`） |
| OCCT | 7.9.0（`BUILD_LIBRARY_TYPE=Static`、`USE_GLES2=ON`、`USE_RAPIDJSON=ON`，Data Exchange 全模块） |
| FreeType / RapidJSON | 2.13.3 / RapidJSON master（1.1.0 tag 在 clang 17 下编译不过，见 FAQ） |
| 产物 | `occt-webgl-sample.wasm` 约 24 MB + `.js` 约 326 KB |
| 运行验证 | CDP 逐格式实测：BREP / STEP / IGES / STL / OBJ / glTF 全部 `openFromMemory()=true` 且对象数递增；真实鼠标事件验证拖拽旋转、滚轮缩放 |
| 交互根因 | Emscripten 用 `document.querySelector()` 解析 canvas 标识，必须传 `#occViewerCanvas`；传裸 id 时事件回调静默注册失败 |

---

## 1. 目录结构

```
occt-webgl-viewer/
├── CMakeLists.txt                  # 样例工程（用 emcmake 配置）
├── dist/                           # ★ 已验证的预编译产物，可直接起服务运行
│   ├── index.html
│   ├── occt-webgl-sample.js
│   ├── occt-webgl-sample.wasm      # 约 24 MB (Release，含 Data Exchange)
│   ├── occt-webgl-viewer.js
│   └── models/                     # 各格式示例模型（见下方「支持的格式」）
├── src/
│   ├── main.cpp                    # 入口：日志重定向到浏览器控制台、启动 viewer
│   ├── WasmOcctView.h
│   └── WasmOcctView.cpp            # 核心：窗口/驱动/交互/模型加载/embind 导出
├── web/
│   ├── index.html                  # 前端页面源码（工具栏、拖放加载、日志面板）
│   ├── occt-webgl-viewer.js        # post-JS：创建 WebGL 上下文 + 实例化模块
│   └── models/                     # Ball.brep / screw.step / hammer.iges /
│                                   # shape.stl / cube.obj / triangle.gltf
├── scripts/
│   ├── env.bat                     # 所有构建脚本共用的路径配置（可用 env.local.bat 覆盖）
│   ├── 01_install_emsdk.bat        # 安装 emsdk 3.1.74 + ninja + RapidJSON 头文件
│   ├── 02_build_freetype.bat       # 交叉编译 FreeType（静态库）
│   ├── 03_build_occt.bat           # 交叉编译 OCCT（静态库）
│   ├── 04_build_sample.bat         # 编译本工程并组装 dist/
│   ├── 05_serve.bat                # （源码方式）起本地 HTTP 服务
│   └── 06_build_exe.bat            # 把 dist/ 打包成单文件 exe
├── packaging/
│   ├── launcher.py                 # 启动器源码：Win32 窗口 + 内嵌 HTTP 服务
│   └── OCCT-WebGL-Viewer.spec      # PyInstaller 配置（由 06 生成）
├── docs/
│   ├── BUILD_MANUAL.md             # 手工分步构建（Linux/macOS 同样适用）
│   ├── screenshot.png              # 界面截图
│   ├── stl_fit_fixed.png           # STL 自动适配修复验证截图
├── .github/                        # issue / PR 模板
├── build_all.bat                   # 一键跑完 01~04
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE                         # LGPL-2.1（含 OCCT 例外条款）
└── README.md
```

构建产物集中在 `dist/`：

```
dist/
├── index.html
├── occt-webgl-sample.js
├── occt-webgl-sample.wasm
└── models/
    ├── Ball.brep       151 KB
    ├── screw.step       88 KB
    ├── hammer.iges    1014 KB
    ├── shape.stl       130 KB
    ├── cube.obj        146 B
    └── triangle.gltf   959 B
```

### 支持的格式

| 格式 | 扩展名 | OCCT Reader | 颜色 / 装配 |
|------|--------|-------------|-------------|
| BREP | `.brep` `.brp` | `BRepTools::Read` | — |
| STEP | `.step` `.stp` | `STEPCAFControl_Reader` | ✅ 保留 |
| IGES | `.iges` `.igs` | `IGESCAFControl_Reader` | ✅ 保留 |
| STL | `.stl` | `StlAPI_Reader` | — |
| OBJ | `.obj` | `RWObj_CafReader` | ✅ 材质颜色 |
| glTF | `.gltf` `.glb` | `RWGltf_CafReader` | ✅ 保留 |

> glTF 通道依赖 RapidJSON，OCCT 必须带 `USE_RAPIDJSON=ON` 编译；
> 本工程已配置好（`scripts/01` 下载头文件，`scripts/03` 传入 CMake 参数）。

---

## 2. 相对官方样例的修改（重要）

官方 `samples/webgl` 是为旧版 emsdk（fastcomp 时代）写的，直接拿来构建会遇到下面几个问题，
本工程已经全部处理：

| # | 问题 | 现象 | 本工程的修复 |
|---|------|------|--------------|
| 1 | **canvas 标识写法**：官方 `THE_CANVAS_ID "canvas"`（标签选择器）与页面 `<canvas id=occViewerCanvas>` 不一致；直接改成裸 id `occViewerCanvas` 也不行，因为 Emscripten 用 `document.querySelector()` 解析，会把它当标签名 | 前者黑屏；后者画面正常但**所有鼠标/滚轮/触摸事件静默失效** | 用 CSS 选择器 `#occViewerCanvas`，并在文件顶部注明原因 |
| 2 | 链接参数 `-s WASM=1`、`-s MAX_WEBGL_VERSION=2` 等使用空格写法 | 新版 emcc 报 `-s` 用法错误 | 改成 `-sWASM=1` 这种无空格写法，并补齐 `EXPORTED_FUNCTIONS/RUNTIME_METHODS` |
| 3 | 未关闭异常捕获 | 一旦 OCCT 抛 `Standard_Failure`，wasm 直接 trap，页面无任何提示 | 编译与链接都加 `-fexceptions -sDISABLE_EXCEPTION_CATCHING=0` |
| 4 | 默认 16MB 内存 + 固定栈 | 稍大的 BREP 模型直接 OOM / 栈溢出 | `-sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=64MB -sMAXIMUM_MEMORY=4096MB -sSTACK_SIZE=5MB` |
| 5 | 加载后立即调用 `displayGround(true)` | 此时三角化/包围盒还没算出来，地面不显示 | 前端等 `nbObjects() > 0` 之后延迟一帧再请求地面 |
| 6 | `BRepTools::Read` 后不检查 `aShape.IsNull()` | 损坏文件被当成「加载成功」 | 增加判空并输出错误信息 |
| 7 | 只暴露 `openFromMemory`，功能偏少 | 页面无法切换线框/背景 | 新增 `setWireframe`、`setBackgroundColor`、`nbObjects` 导出 |
| 8 | CMake 4.x 下 OCCT/FreeType 无法配置（`cmake_minimum_required < 3.5`） | `Compatibility with CMake < 3.5 has been removed` | 构建脚本统一加 `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` |
| 9 | 官方 HTML 用全局 `OccViewerModule`，初始化时机脆弱 | 偶发 `Module._malloc is not a function` | 改为 `window.occViewerReady` Promise，前端 `await` 后再调用 |
| 10 | 官方靠 `updateCanvasSize()` 手工设置 canvas 的 backing store，且尺寸写死 409×409 | 改布局后画面被拉伸/模糊 | 前端用 `ResizeObserver` + `devicePixelRatio` 同步 backing store；C++ 在 `run()` 里再做一次 `Wasm_Window::DoResize()` 兜底 |
| 11 | 模型加载完成即 `FitAll`，但此时 CSS 布局可能还没稳定 | 模型被裁掉一部分 | 加载完成后延迟一帧再 `displayGround` + `fitAllObjects` |
| 12 | OCCT 默认 `ToShowStats=true` | 视图左上角堆叠 FPS/内存统计，和操作提示重叠 | 关闭统计覆盖层；改为蓝色金属球 + 深灰地面 + 深蓝灰背景 + 4x MSAA |
| 13 | 官方 `openFromMemory` 只识别 BREP 文件头，其他格式直接报错 | 无法查看 STEP/IGES/STL/OBJ/glTF | 按扩展名分流到 Data Exchange reader；上传字节写入 MEMFS 供 file-based reader 读取；XCAF 遍历 free shapes 保留装配与颜色 |
| 14 | OCCT 默认 `USE_RAPIDJSON=OFF` | glTF reader 运行时报 `HAVE_RAPIDJSON undefined`，即使库已链接 | 下载 RapidJSON master 头文件并开启 `USE_RAPIDJSON` 重编 OCCT |
| 15 | 前端把 `Module.HEAPU8` 缓存到 `window.OccViewer`；大 STEP/IGES 导入会让 WASM 堆增长并替换该 typed array，旧 ArrayBuffer 被 detach | 大文件能加载成功，但**下一次**上传/加载报 `TypeError: Cannot perform %TypedArray%.prototype.set on a detached or out-of-bounds ArrayBuffer` | 不再缓存 `HEAPU8`；新增 `writeBytes()` helper，每次先 `_malloc`，再通过最新的 `Module.HEAPU8.set()` 写入 |
| 16 | 原实现启动时自动加载 `Ball.brep` | 用户一打开就看到示例模型，无法从空白场景开始 | 移除默认加载；启动为空场景并提示用户选择文件或示例模型，地面在首次成功加载后创建 |
| 17 | STL 走 `StlAPI_Reader` → `BRepBuilderAPI_MakeShapeOnMesh`，把每个三角面转成 BRep Face | 仿真导出 STL 含退化/重复三角面时报 `BRep_API: command not done`，即使文件本身合法 | 改用 `RWStl::ReadFile` 读取三角网格，直接挂到单个 BRep Face 上显示，跳过逐面 BRep 转换；容忍不完美网格 |
| 18 | 一度改用 `AIS_Triangulation` 直显 STL | 该精简 WebGL 构建里其 presentation 不进入视图包围盒，`FitAll` 算不到它 → 模型**近乎不可见，像消失了一样** | 回退到 BRep Face + `AIS_Shape`，网格原样保留且能被 `FitAll` 正确框选 |
| 19 | 加载后 `fitAllObjects(true)` = `FitAllAuto`，优先适配选中对象 | 有选中/旧选中时新模型适配范围不对，看起来像消失 | 新增 `autoFitScene()`：先重建地面，再用 `fitAllObjects(false)` 无条件适配全部对象，并在 180ms / 500ms 二次复核；F 键同样改为无条件适配 |

> 当前仓库里的 `dist/` 是一份已验证可运行的预编译产物（Emscripten 3.1.74，wasm 约 24.5 MB），
> 直接 `scripts\05_serve.bat` 就能打开，不必先装 emsdk。

---

## 3. 快速开始（Windows）

**方式 A（推荐）：双击 exe。**

```
E:\OCCT-7_9_0\occt-webgl-sample\OCCT-WebGL-Viewer.exe
```

即 **`OCCT-WebGL-Viewer.exe`**（12 MB）。双击后：

1. 出现一个小窗口，显示本机地址（如 `http://127.0.0.1:64837/`）；
2. 约 0.6 秒后自动用默认浏览器打开查看器；
3. 窗口上的「打开查看器」可再次打开，「退出」或关闭窗口即停止服务；
4. 端口是随机空闲端口，不会和已有的 8080 服务冲突。

如果 Windows SmartScreen 提示「未知发布者」，点 **更多信息 → 仍要运行**
（PyInstaller 打包的程序没有代码签名，属于正常现象）。

**方式 B：源码产物 + 脚本服务**（本仓库已带预编译产物）：

```bat
cd /d E:\OCCT-7_9_0\occt-webgl-sample
scripts\05_serve.bat
:: 自动打开 http://localhost:8080/
```

**从源码完整构建**，前置：

* **git**、**Python 3**、**CMake ≥ 3.16**（建议 3.20~3.31；4.x 也能用，脚本已加兼容参数）
* 磁盘 ≥ 6 GB（emsdk 约占 2 GB，OCCT 构建中间产物约 2~3 GB）
* 首次构建会下载 Emscripten 工具链（约 1.2 GB）

依次执行（cmd 或 PowerShell）：

```bat
cd /d E:\OCCT-7_9_0\occt-webgl-sample
scripts\01_install_emsdk.bat        :: 1. 装 emsdk 3.1.74 + ninja
scripts\02_build_freetype.bat       :: 2. 交叉编译 FreeType（约 1 分钟）
scripts\03_build_occt.bat           :: 3. 交叉编译 OCCT 静态库（约 20~25 分钟 / 20 核）
scripts\04_build_sample.bat         :: 4. 编译本工程（约 1 分钟）
scripts\05_serve.bat                :: 5. 启动 http://localhost:8080/
```

> FreeType 源码需要放在 `scripts\env.bat` 中 `FREETYPE_SRC` 指向的目录
> （默认 `E:\OCCT-7_9_0\_wasm_toolchain\freetype-VER-2-13-3`），
> 下载：<https://github.com/freetype/freetype/archive/refs/tags/VER-2-13-3.tar.gz>

如果三个库的安装位置不同，改 `scripts\env.bat` 里的路径即可，其它脚本无需改动。

---

## 4. 手工构建（等价命令，Linux/macOS 通用）

```bash
# 0) 环境
source <emsdk>/emsdk_env.sh        # Windows: <emsdk>\emsdk_env.bat

# 1) FreeType (wasm 静态库)
emcmake cmake -G Ninja -S freetype-2.13.3 -B build/freetype \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$PWD/build/freetype \
  -DBUILD_SHARED_LIBS=OFF -DFT_DISABLE_ZLIB=TRUE -DFT_DISABLE_BZIP2=TRUE \
  -DFT_DISABLE_PNG=TRUE -DFT_DISABLE_HARFBUZZ=TRUE -DFT_DISABLE_BROTLI=TRUE
cmake --build build/freetype --target install

# 2) OCCT (wasm 静态库，只开用得上的模块)
emcmake cmake -G Ninja -S $OCCT_SRC -B build/occt \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$PWD/build/occt-install \
  -DBUILD_LIBRARY_TYPE=Static -DBUILD_MODULE_Draw=OFF -DBUILD_DOC_Overview=OFF \
  -DUSE_GLES2=ON -DUSE_FREETYPE=ON \
  -D3RDPARTY_FREETYPE_INCLUDE_DIR_ft2build=$PWD/build/freetype/include/freetype2 \
  -D3RDPARTY_FREETYPE_INCLUDE_DIR_freetype2=$PWD/build/freetype/include/freetype2 \
  -D3RDPARTY_FREETYPE_LIBRARY=$PWD/build/freetype/lib/libfreetype.a \
  -D3RDPARTY_FREETYPE_LIBRARY_DIR=$PWD/build/freetype/lib
cmake --build build/occt --target install

# 3) 样例
emcmake cmake -G Ninja -S . -B build/sample \
  -DCMAKE_BUILD_TYPE=Release \
  -DOpenCASCADE_DIR=$PWD/build/occt-install/lib/cmake/opencascade \
  -Dfreetype_DIR=$PWD/build/freetype/lib/cmake/freetype
cmake --build build/sample
```

关键链接参数（见 `CMakeLists.txt`）：

```
--bind -fexceptions
-sWASM=1 -sMAX_WEBGL_VERSION=2 -sMODULARIZE=1 -sEXPORT_NAME=createOccViewerModule
-sALLOW_MEMORY_GROWTH=1 -sINITIAL_MEMORY=64MB -sMAXIMUM_MEMORY=4096MB -sSTACK_SIZE=5MB
-sDISABLE_EXCEPTION_CATCHING=0 -sFILESYSTEM=1 -sENVIRONMENT=web
-sEXPORTED_FUNCTIONS=_main,_malloc,_free
--extern-post-js web/occt-webgl-viewer.js
```

---

## 5. 运行与操作

必须通过 HTTP 访问（`file://` 下浏览器不允许加载 `.wasm`）：

* 用 exe：双击 `OCCT-WebGL-Viewer.exe`，它自己提供 HTTP 服务（推荐）；
* 用脚本：

```bat
scripts\05_serve.bat 8080
:: 浏览器打开 http://localhost:8080/
```

| 操作 | 说明 |
|------|------|
| 左键拖拽 | 旋转 |
| 中键拖拽 / Shift + 左键 | 平移 |
| 滚轮 | 缩放 |
| 右键拖拽 | 旋转 |
| 右下角 ViewCube | 点击面/角切换标准视角，带缓动动画 |
| `F` | Fit All |
| `Backspace` | 清空场景 |
| 小键盘 8/2/4/6 | 环视（look up/down/left/right） |
| 小键盘 1/3/9/7 | 平移 |
| `W/S/A/D`（+Shift 加速） | 前后左右移动 |
| `Q/E` | 翻滚 |
| `+/-` | 调整导航速度 |
| 工具栏「打开三维模型」/ 拖文件进窗口 | 加载 `.brep` / `.step` / `.iges` / `.stl` / `.obj` / `.gltf` / `.glb` |
| 工具栏「示例模型…」下拉 | 一键切换六种格式的内置示例，验证各 importer |

页面底部控制台会显示 OCCT 的 `Message` 输出（GL 版本、渲染参数、`OSD_MemInfo` 内存占用等），
与官方样例的 `Console output` 等价，但按级别着色、可折叠。

---

## 6. JavaScript ↔ C++ 接口

`WasmOcctView` 里用 `EMSCRIPTEN_BINDINGS` 导出，全部挂在模块对象上（`window.OccViewer`）：

| 函数 | 说明 |
|------|------|
| `openFromMemory(name, ptr, len, toFree)` | 从内存加载模型，按 `name` 扩展名自动选择 BREP/STEP/IGES/STL/OBJ/glTF reader；`ptr` 由 `_malloc` 分配 |
| `openBRepFromMemory(name, ptr, len, toFree)` | 强制按 BREP 解析 |
| `openFromUrl(name, url)` | 异步下载并加载，如 `openFromUrl('ball','models/Ball.brep')` |
| `removeObject(name)` / `eraseObject(name)` / `displayObject(name)` | 删除 / 隐藏 / 显示命名对象 |
| `removeAllObjects()` | 清空 |
| `fitAllObjects(auto)` | 适配视图（`true` = 仅选中/全部自动判定） |
| `displayGround(show)` | 显示/隐藏地面圆盘 |
| `setWireframe(on)` | 着色/线框切换 |
| `setBackgroundColor(r,g,b)` | 纯色背景（0~1） |
| `setCubemapBackground(path)` | 立方体贴图背景，`""` 关闭 |
| `nbObjects()` | 当前命名对象数量 |

注意：`openFromMemory` 的最后一个参数为 `true` 时，缓冲区所有权移交给 C++（内部 `free`），
JS 侧不要再 `_free`，否则重复释放；前端 `index.html` 中就是这么用的。

---

## 7. 常见问题

**Q：页面全黑，控制台没有报错。**
A：99% 是 canvas 标识不匹配 —— `src/WasmOcctView.cpp` 的 `THE_CANVAS_ID` 必须是
`#` 开头的 CSS 选择器（如 `#occViewerCanvas`），且与 `web/index.html` 的 `<canvas id="...">`
对应。另一个可能是浏览器不支持 WebGL 2.0。

**Q：画面正常，但鼠标拖拽 / 滚轮完全没反应。**
A：这正是 `THE_CANVAS_ID` 写成裸 id（`occViewerCanvas`）的典型症状。Emscripten 的
`emscripten_set_*_callback()` 内部调用 `document.querySelector(target)`，裸 id 会被当成
标签名，返回 `null`，回调注册失败且不报任何错。改成 `#occViewerCanvas` 即可。

**Q：`RuntimeError: memory access out of bounds` / 加载大模型崩溃。**
A：把 `CMakeLists.txt` 的 `APP_INITIAL_MEMORY_MB` 调大（如 256），并确认
`-sALLOW_MEMORY_GROWTH=1` 没被去掉。浏览器 32 位 wasm 堆上限 4GB。

**Q：`Error: EGL initialization failed`。**
A：浏览器没能创建 WebGL2 上下文。检查是否开了硬件加速，或是否在虚拟机/远程桌面里。

**Q：加载模型提示 `unsupported format`。**
A：检查扩展名是否在支持列表内（`.brep/.brp/.step/.stp/.iges/.igs/.stl/.obj/.gltf/.glb`），
C++ 侧按扩展名分流，所以文件名必须带正确后缀；BREP 例外——它按 `DBRep_DrawableShape`
文件头识别，与后缀无关。

**Q：glTF 文件报 `HAVE_RAPIDJSON undefined`。**
A：OCCT 是在没有 RapidJSON 的情况下编译的。按 `scripts\01` 下载 RapidJSON **master** 头文件，
再用 `scripts\03` 重新配置（`USE_RAPIDJSON=ON`）并**全量重编** OCCT——开启该宏会改变公共配置头，
ninja 会重编数千个单元。注意别用 `v1.1.0` tag：它的 `GenericStringRef` 赋值运算符与
Emscripten 3.1.74 的 clang 17 冲突（`cannot assign to const member 'length'`），master 已修复。
本工程交付的 exe 已开启该选项。

**Q：想改画布尺寸 / 让 3D 视口铺满页面。**
A：视口尺寸由 CSS 决定，`Wasm_Window::DoResize()` 会按 `devicePixelRatio` 自动缩放
canvas 的 backing store。改变布局后调用一次 `window.dispatchEvent(new Event('resize'))`
让 OCCT 重新计算即可（`index.html` 折叠控制台时就是这么做的）。

**Q：双击 exe 没反应 / 被 SmartScreen 拦截。**
A：这是未签名 exe 的常见提示，点「更多信息 → 仍要运行」。启动后先出现启动器小窗口，
约 0.6 秒后浏览器才打开；如果默认浏览器被最小化，回到启动器点「打开查看器」。
.exe 不写注册表、不开机自启，只在运行时监听 127.0.0.1 的随机端口。

**Q：想改 exe 里的前端 / wasm，或换一台机器用。**
A：exe 是完全自包含的，改前端要先改 `web/`（或 `dist/`）再跑 `scripts\06_build_exe.bat` 重新打包；
拷到另一台 Windows x64 机器上直接双击即可，不要求对方装 Python / emsdk / OCCT。

**Q：emsdk 下载太慢（国内网络）。**
A：emsdk 的二进制来自 `storage.googleapis.com`，本机实测单连接仅 ~100 KB/s
（1.2 GB 要数小时）。直接用工程里的 `scripts\emsdk_mirror.py`：多线程分块下载 + 本地缓存，
再用 `EMSDK_MIRROR_URL` 指过去，实测 40 分钟装完。

```bat
python scripts\emsdk_mirror.py --port 8099 --threads 32
set EMSDK_MIRROR_URL=http://127.0.0.1:8099/
set EMSDK_KEEP_DOWNLOADS=1
python %EMSDK_DIR%\emsdk.py install 3.1.74
```

细节见 `docs/BUILD_MANUAL.md`「加速下载」一节。

---

## 8. 许可

`src/` 下的代码来自 Open CASCADE Technology 官方样例（`samples/webgl`），
遵循 OCCT 的 LGPL-2.1 + 例外条款；新增的前端与脚本同样按 LGPL-2.1 发布。
