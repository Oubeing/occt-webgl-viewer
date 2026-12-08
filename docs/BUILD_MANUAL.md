# 手工构建手册（Windows / Linux / macOS）

`scripts/*.bat` 只是把本文的命令包了一层。理解这些命令后，在任何平台都能复现，
也方便排查「为什么脚本失败了」。

本文以如下路径为例（对应 `scripts/env.bat` 的默认值）：

| 变量 | 值 |
|------|-----|
| `WASM_TOOLCHAIN` | `E:\OCCT-7_9_0\_wasm_toolchain` |
| `EMSDK_DIR` | `%WASM_TOOLCHAIN%\emsdk` |
| `NINJA_DIR` | `%WASM_TOOLCHAIN%\ninja` |
| `FREETYPE_SRC` | `%WASM_TOOLCHAIN%\freetype-VER-2-13-3` |
| `OCCT_SRC` | `E:\OCCT-7_9_0\OCCT-7_9_0` |
| `WASM_BUILD_DIR` | `%WASM_TOOLCHAIN%\build` |

---

## 0. 工具版本

| 工具 | 版本 | 说明 |
|------|------|------|
| Emscripten (emsdk) | **3.1.74** | 与 OCCT 7.9 的 `Wasm_Window` / `emscripten_set_*` API 兼容 |
| CMake | ≥ 3.16 | CMake 4.x 需要额外加 `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` |
| Ninja | 1.12.1 | 比 Makefiles 快很多；emsdk 不自带，需单独下载 |
| FreeType | 2.13.3 | TKService 的文字渲染依赖 |
| OCCT | 7.9.0 | 本仓库 `OCCT-7_9_0` |

> 不要用 `emsdk install latest`（当前是 4.x）：OCCT 7.9 的部分 emscripten 调用
> （`emscripten_get_element_css_size`、`-sMAX_WEBGL_VERSION` 的旧写法）在 4.x 下会报警甚至失效。
> 3.1.74 是验证过的组合。

---

## 1. 安装 Emscripten SDK

```bash
# Linux / macOS
git clone --depth 1 https://github.com/emscripten-core/emsdk.git $EMSDK_DIR
cd $EMSDK_DIR
./emsdk install 3.1.74
./emsdk activate 3.1.74
source emsdk_env.sh
```

```bat
:: Windows (cmd)
git clone --depth 1 https://github.com/emscripten-core/emsdk.git %EMSDK_DIR%
cd /d %EMSDK_DIR%
python emsdk.py install 3.1.74
python emsdk.py activate 3.1.74
emsdk_env.bat
```

验证：

```bash
emcc -v      # 应显示 emscripten 3.1.74 / clang version 17.x
```

### Ninja

```bash
# Linux: apt install ninja-build  /  macOS: brew install ninja
# Windows: 下载单文件 exe
curl -L -o ninja.zip https://github.com/ninja-build/ninja/releases/download/v1.12.1/ninja-win.zip
unzip ninja.zip -d %NINJA_DIR%
```

---

## 2. 交叉编译 FreeType

FreeType 2.13 自带 CMake 工程，用 `emcmake` 包装即可：

```bash
emcmake cmake -G Ninja -S $FREETYPE_SRC -B $WASM_BUILD_DIR/freetype \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=$WASM_BUILD_DIR/freetype \
  -DBUILD_SHARED_LIBS=OFF \
  -DFT_DISABLE_ZLIB=TRUE -DFT_DISABLE_BZIP2=TRUE -DFT_DISABLE_PNG=TRUE \
  -DFT_DISABLE_HARFBUZZ=TRUE -DFT_DISABLE_BROTLI=TRUE
cmake --build $WASM_BUILD_DIR/freetype --target install
```

产物：`build/freetype/lib/libfreetype.a` 与 `build/freetype/lib/cmake/freetype/`。

关掉 zlib/png/brotli 是为了避免 wasm 下再去交叉编译一堆依赖；OCCT 只用 FreeType 的
字形轮廓与位图渲染，不需要这些可选特性。

---

## 3. 交叉编译 OCCT

```bash
emcmake cmake -G Ninja -S $OCCT_SRC -B $WASM_BUILD_DIR/occt \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=$WASM_BUILD_DIR/occt-install \
  -DBUILD_LIBRARY_TYPE=Static \
  -DBUILD_MODULE_FoundationClasses=ON \
  -DBUILD_MODULE_ModelingData=ON \
  -DBUILD_MODULE_ModelingAlgorithms=ON \
  -DBUILD_MODULE_Visualization=ON \
  -DBUILD_MODULE_ApplicationFramework=ON \
  -DBUILD_MODULE_DataExchange=ON \
  -DBUILD_MODULE_Draw=OFF \
  -DBUILD_DOC_Overview=OFF \
  -DUSE_TK=OFF -DUSE_XLIB=OFF -DUSE_GLES2=ON -DUSE_FREETYPE=ON \
  -DUSE_RAPIDJSON=ON \
  -D3RDPARTY_RAPIDJSON_INCLUDE_DIR=$WASM_TOOLCHAIN/rapidjson/include \
  -D3RDPARTY_FREETYPE_INCLUDE_DIR_ft2build=$WASM_BUILD_DIR/freetype/include/freetype2 \
  -D3RDPARTY_FREETYPE_INCLUDE_DIR_freetype2=$WASM_BUILD_DIR/freetype/include/freetype2 \
  -D3RDPARTY_FREETYPE_LIBRARY=$WASM_BUILD_DIR/freetype/lib/libfreetype.a \
  -D3RDPARTY_FREETYPE_LIBRARY_DIR=$WASM_BUILD_DIR/freetype/lib
cmake --build $WASM_BUILD_DIR/occt --target install
```

要点：

* `BUILD_LIBRARY_TYPE=Static` —— wasm 里没有动态链接，必须静态库；
* `USE_GLES2=ON` —— 让 `TKOpenGles` 走 OpenGL ES 2.0/WebGL2 后端
  （OCCT 的 `OpenGl_GraphicDriver` 在 `__EMSCRIPTEN__` 下会自动选 EGL/WebGL）；
* `BUILD_MODULE_Draw=OFF` —— DRAW 测试框架依赖一堆平台 API，wasm 下不要；
* `BUILD_MODULE_DataExchange=ON` + `USE_RAPIDJSON=ON` —— STEP/IGES/STL/OBJ/glTF 读取器所在模块。
  RapidJSON 是 header-only 库，从 GitHub 下载 **master** 分支放到 `$WASM_TOOLCHAIN/rapidjson` 即可
  （不要用 `v1.1.0` tag，其 `GenericStringRef` 在 clang 17 下编译失败）
  （`scripts\01_install_emsdk.bat` 已自动完成）。**缺少它时 glTF 会在运行时报
  `HAVE_RAPIDJSON undefined`，即使 `TKDEGLTF` 已链接**；
* 首次构建约 20~40 分钟（20 核 Release），产物在 `build/occt-install/lib/`。
  中途才打开 `USE_RAPIDJSON` 会改变公共配置头，ninja 会重编全部 3000+ 单元，需要再等约 20 分钟。

关于 `Wasm_Window`：它属于 `TKService` 包的 `Wasm` 子包
（见 `src/TKService/PACKAGES` 中的 `Wasm` 项），因此链接 `TKService` 就能拿到，
不需要额外的 toolkit。

---

## 4. 编译样例

```bash
emcmake cmake -G Ninja -S <本工程目录> -B $WASM_BUILD_DIR/sample \
  -DCMAKE_BUILD_TYPE=Release \
  -DOpenCASCADE_DIR=$WASM_BUILD_DIR/occt-install/lib/cmake/opencascade \
  -Dfreetype_DIR=$WASM_BUILD_DIR/freetype/lib/cmake/freetype
cmake --build $WASM_BUILD_DIR/sample
```

输出：

```
build/sample/dist/index.html
build/sample/dist/occt-webgl-sample.js
build/sample/dist/occt-webgl-sample.wasm
build/sample/dist/models/Ball.brep
```

`dist/` 里的四个东西必须放在同一个目录下（生成的 js 用相对路径找 `.wasm`）。

---

## 5. 起服务

```bash
python -m http.server 8080 --directory dist
# 浏览器打开 http://localhost:8080/
```

`file://` 打开一定失败：`fetch`/`WebAssembly.instantiateStreaming` 在 `file://` 下被浏览器禁止。

---

## 6. 加速 emsdk 下载（国内网络）

emsdk 的二进制全部来自 `storage.googleapis.com`，实测单连接只有 ~100 KB/s，
而整包（llvm + binaryen + node + python）约 1.2 GB，直接装要几个小时。

emsdk 支持把下载源指向镜像（`EMSDK_MIRROR_URL`），所以可以起一个「本地缓存代理」：
对每个资源用多线程 Range 请求并行下载，缓存到本地，再透明地提供给 emsdk。

```python
# 原理（脚本：scripts/emsdk_mirror.py）
#  1) HEAD 上游文件拿到 Content-Length
#  2) 切成 N 段，N 个线程各自 GET Range
#  3) 按序拼接成完整文件并缓存
#  4) 用 http.server 对外提供 /<原始相对路径>
```

```bash
python scripts\emsdk_mirror.py --port 8099 --threads 32
EMSDK_MIRROR_URL=http://127.0.0.1:8099/ EMSDK_KEEP_DOWNLOADS=1 python emsdk.py install 3.1.74
```

实测 32 线程可把 37 MB 的 node 包从 7 分钟压到 1.5 分钟；1.2 GB 主包约 40 分钟。

> 也可以直接用现成的镜像：把 `EMSDK_MIRROR_URL` 指向公司内网/校园网镜像，
> 只要它保持 `webassembly/emscripten-releases-builds` 的目录结构即可。

---

## 7. 产物检查清单

| 检查项 | 期望 |
|--------|------|
| `dist/occt-webgl-sample.wasm` 大小 | 通常 12~20 MB（Release、未压缩） |
| `emcc` 链接日志里有 `-sMAX_WEBGL_VERSION=2` | 是 |
| 浏览器 Network 面板 | `occt-webgl-sample.wasm` 200，`models/Ball.brep` 200 |
| 页面控制台（底部面板） | 出现 `GLversion: OpenGL ES 3.0 ...` 与 `Loaded file ball` |
| 画布 | 银灰色球体 + 右下角 ViewCube + 地面圆盘 |

若 `.wasm` 体积异常小（< 1 MB）或页面报 `LinkError: import object field ... is not a function`，
通常是 OCCT 静态库和样例用了不同的 emscripten 版本编译，清理 `build/occt` 重新配置即可。

---

## 8. 打包为单文件 exe（Windows）

`scripts\06_build_exe.bat` 把 `dist/` 的全部资源用 PyInstaller 内嵌进一个 exe：

```bat
cd /d E:/OCCT-7_9_0/occt-webgl-sample
scripts\06_build_exe.bat
:: 产物：OCCT-WebGL-Viewer.exe
```

前提：Python 3（首次运行脚本会自动 `pip install pyinstaller`，走 pypi.org 官方源）。

实现要点（`packaging/launcher.py`）：

* 用 `ctypes` 直接调用 Win32 API 创建窗口，**不依赖 tkinter**（便携版 Python 通常不带 tkinter）；
* `ThreadingTCPServer` 绑定 `127.0.0.1:0`，由系统分配空闲端口，避免 8080 被占用；
* 静态资源从 `_MEIPASS/dist`（onefile 解压目录）读取，`.wasm` 返回 `Content-Type: application/wasm`，
  否则浏览器会拒绝流式编译；
* `ShellExecuteW` 打开默认浏览器，窗口提供「打开查看器 / 退出」；
* 关窗口 → `PostQuitMessage` → 主线程退出 → `server.shutdown()`。

验证：启动 exe 后应出现标题为 `OCCT WebGL Viewer` 的窗口；页面底部日志出现 `Loaded file ball`，
`curl -I http://127.0.0.1:<端口>/occt-webgl-sample.wasm` 应返回 `200` 且
`Content-Type: application/wasm`，下载回来的 wasm 与 `dist/` 中的 MD5 一致。
