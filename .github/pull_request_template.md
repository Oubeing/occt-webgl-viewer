## 这个 PR 做了什么

<!-- 一句话说明，例如：修复退化 STL 加载失败 -->

## 类型

- [ ] Bug fix
- [ ] New feature
- [ ] Build / toolchain
- [ ] Documentation
- [ ] Refactor

## 根因（如果是修复）

<!-- 这个项目的历史 bug 大多藏在构建参数或 OCCT 调用约定里，写清楚根因 -->

## 验证方式

<!-- 怎么确认改对了？CDP 脚本、像素统计、逐格式加载记录都可以 -->

- [ ] `scripts\04_build_sample.bat` 通过
- [ ] 手动加载 BREP / STEP / IGES / STL / OBJ / glTF 各一次
- [ ] 拖拽旋转 + 滚轮缩放正常

## 影响范围

- [ ] 需要重新编译 wasm（改了 `src/` 或 `CMakeLists.txt`）
- [ ] 需要重新打包 exe（改了 `dist/` 或 `packaging/`）
- [ ] 只改文档

## 关联 issue

Closes #
