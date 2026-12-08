# Changelog

本文件记录本工程相对官方 `OCCT-7_9_0/samples/webgl` 的演进过程。
格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循语义化版本。

## [Unreleased]

## [1.0.0] - 2026-12-08

首个可发布版本：从官方 webgl 样例复现出可独立构建、可直接运行的查看器。

### Added

* 完整工程骨架：`CMakeLists.txt`、`src/`、`web/`、`scripts/`、`packaging/`。
* 六种格式支持：BREP / STEP / IGES / STL / OBJ / glTF；
  STEP、IGES、OBJ、glTF 走 XCAF 通道，保留装配层级与零件颜色。
* 单文件启动器 `OCCT-WebGL-Viewer.exe`（PyInstaller，内嵌 HTTP 服务与全部前端资源）。
* 前端：文件选择、拖放加载、示例模型下拉、线框/地面/背景切换、操作指南、控制台面板。
* 构建脚本 `01`–`06`：emsdk 安装（含镜像回退）、FreeType、OCCT、样例、静态服务、exe 打包。
* 文档：`README.md`、`docs/BUILD_MANUAL.md`、`CONTRIBUTING.md`、`CHANGELOG.md`。
* GitHub 工程化：`.gitignore`、`.gitattributes`、issue / PR 模板、LGPL-2.1 许可证。

### Fixed

| # | 问题 | 修复 |
|---|------|------|
| 1 | canvas 标识用裸 id，被 `document.querySelector()` 当作标签名 | 改为 CSS 选择器 `#occViewerCanvas` |
| 2 | emcc `-s WASM=1` 空格写法在新版报错 | 改为 `-sWASM=1` 紧凑写法 |
| 3 | 未关闭异常捕获，OCCT 抛异常时 wasm 直接 trap | `-fexceptions -sDISABLE_EXCEPTION_CATCHING=0` |
| 4 | 默认 16 MB 堆 + 固定栈，稍大模型 OOM | `ALLOW_MEMORY_GROWTH`、`INITIAL_MEMORY=64MB`、`MAXIMUM_MEMORY=4GB`、`STACK_SIZE=5MB` |
| 5 | 地面在三角化完成前创建，导致不显示 | 等 `nbObjects() > 0` 后再建地面 |
| 6 | BREP 读取后不判空，损坏文件被当成成功 | 增加 `IsNull()` 检查与错误输出 |
| 7 | 前端缓存 `Module.HEAPU8`，堆增长后被 detach | 新增 `writeBytes()`，每次取最新视图 |
| 8 | `BRepBuilderAPI_MakeShapeOnMesh` 对退化三角面抛 `BRep_API: command not done` | STL 改为 `RWStl::ReadFile` + 挂到 BRep Face 的 `AIS_Shape` 显示 |
| 9 | 加载后 `FitAllAuto` 依赖选中对象，新模型看起来「消失」 | 新增 `autoFitScene()`，无条件 `fitAllObjects(false)` 并二次复核 |
| 10 | glTF reader 报 `HAVE_RAPIDJSON undefined` | OCCT 以 `USE_RAPIDJSON=ON` + RapidJSON master 重编 |
| 11 | 启动时自动加载 `Ball.brep`，用户以为只能看样例 | 默认空场景，首次加载后才创建地面 |

[Unreleased]: https://github.com/Oubeing/occt-webgl-viewer/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Oubeing/occt-webgl-viewer/releases/tag/v1.0.0
