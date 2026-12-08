# Contributing / 贡献指南

Thanks for taking the time to improve this project. 欢迎提交 issue 和 pull request。

## Before you start

* 先搜索已有的 [issues](../../issues)，避免重复。
* 构建需要 **emsdk 3.1.74 + OCCT 7.9.0 源码 + FreeType 源码**，首次完整构建约 40–90 分钟；
  只想验证前端行为时，可以直接改 `dist/` 并在 `dist/` 下起一个静态服务器。
* `dist/` 中的 `.wasm` 是编译产物，改 `src/` 之后必须重新编译才会生效——
  只改 `web/index.html` 不会影响已编译的 wasm。

## Project layout

| 目录 | 职责 | 何时修改 |
|------|------|----------|
| `src/` | C++ 查看器与 embind 导出 | 新增格式、改交互/渲染逻辑 |
| `web/` | 前端页面与 post-JS（源码） | 改 UI、加载流程、日志面板 |
| `dist/` | 已验证的预编译产物 | 由 `scripts/04_build_sample.bat` 生成，勿手改 |
| `scripts/` | Windows 构建脚本 | 改构建参数 |
| `packaging/` | PyInstaller 启动器 | 改 exe 行为 |
| `docs/` | 构建手册与截图 | 补文档 |

> `web/` 与 `dist/` 下的 `index.html`、`occt-webgl-viewer.js` 是**同名源文件与副本**，
> 修改后请同步：`cp web/index.html web/occt-webgl-viewer.js dist/`。

## Development workflow

```bat
rem 1) 首次：装工具链 + 交叉编译依赖
build_all.bat

rem 2) 日常：只重编本工程（约 1–2 分钟）
scripts\04_build_sample.bat

rem 3) 起服务验证
scripts\05_serve.bat            :: http://localhost:8080/
```

Linux / macOS 请参考 `docs/BUILD_MANUAL.md` 的等价命令。

## Coding style

* **C++**：沿用 OCCT 风格（`theXxx` 参数名、`myXxx` 成员、`Standard_Boolean`），
  不引入 new/delete 裸指针管理 OCCT 对象，统一用 `Handle(...)`。
* **JavaScript**：ES5 语法（需要兼容 Emscripten post-JS 的执行环境）。
* **BAT**：所有路径加引号，`setlocal` + 显式 `endlocal` 导出，不写死用户目录。

## Submitting a pull request

1. Fork 并从 `main` 切出分支：`fix/stl-degenerate`、`feat/gltf-draco`。
2. 一个 PR 只做一件事；构建脚本与源码改动请放在同一个 PR 里。
3. 在 `CHANGELOG.md` 的 `## [Unreleased]` 下补一行说明。
4. PR 描述里写清：**复现步骤 / 根因 / 验证方式**（这个项目的历史 bug 大多藏在构建参数与
   OCCT 调用约定里，验证记录比代码 diff 更有价值）。
5. 如果改动影响 UI，附一张截图。

## Reporting a bug

请附上：

* 浏览器版本与 `chrome://gpu` 中 WebGL 2.0 是否可用；
* 控制台里从 `Emscripten SDK 3.1.74` 开始的那段输出；
* 出问题的模型文件（或它的来源格式、大小、是否含装配/颜色）；
* 是「预编译 exe / `dist/` / 自己构建」中的哪一种。

## License

提交即表示你同意以本仓库的 **LGPL-2.1（含 OCCT 例外条款）** 授权你的贡献。
