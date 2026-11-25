# 0016. 检查脚本单一源码，复制进目标项目运行

- 状态：已采纳
- 日期：2026-11-24
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-24 确认
- 相关：ADR 0005、0009，需求 E7、K2、K5

## 背景与问题

Phase 1 要把零散脚本重构成 `devkit` 包。hook 与提交前检查在目标项目里怎么运行有两种做法：调用安装好的 `devkit` 命令，或运行复制进项目的脚本。Codex 的 hook 按定义内容信任，定义一变就要重新信任（`compatibility.md`）。

## 备选方案

1. hook 调用 `devkit lint --hook` 等命令：只有一条代码路径；每台机器都要装 devkit，没装时检查失效；Codex 用户级 hook 定义要改一次
2. 检查脚本单一源码在 `src/devkit/runtime/`，`init` 与 `upgrade` 把它们作为受管文件复制到目标项目 `toolkit/scripts/`，hook 调用副本；`devkit lint` 等命令导入同一模块
3. 两套代码分别维护

## 决策

选 2：

- `src/devkit/runtime/` 下每个模块只用标准库，既能作为脚本运行，也能被包导入；模块间导入写成 `try: from . import x` / `except ImportError: import x`
- 复制进目标项目的文件属于 managed 类（ADR 0009 的分类），由 `devkit upgrade` 更新；`devkit vendor --check` 检查副本是否与包内一致
- hook 命令保持现状（`python3 <仓库根>/toolkit/scripts/<脚本>.py`），已信任的 Codex 用户级 hook 不必重新信任
- 本项目自己的 `toolkit/scripts/` 也改为由 `devkit vendor` 生成，自举

## 理由

- 没装 devkit 的协作者和 CI 也能跑检查，强制不依赖安装
- hook 定义稳定，避免反复信任
- 只有一份源码，副本由命令生成并可校验

## 后果

- 运行时模块受「只用标准库、可单文件运行」约束，每个文件不超过 250 行
- 目标项目里多一个受管目录 `toolkit/scripts/`，用户改动会在升级时按 ADR 0009 处理
