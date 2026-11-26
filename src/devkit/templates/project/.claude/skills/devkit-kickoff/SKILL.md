---
name: devkit-kickoff
description: "启动一个新项目：先与用户讨论全局设计，写成 docs/architecture/00-overview.md，再把 Agent 入口规则写进 AGENTS.md，最后交给 devkit-split 拆分。用户说「新项目」「从零开始」「启动项目」时使用；底座就绪后启动设计讨论。"
model: sonnet
effort: medium
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 新项目启动

先核对底座。新目录用 `devkit init` 建项目；已有代码或已落档的设计用 `devkit adopt` 保留现有文件。以下步骤中“宿主初始化”专指 Claude 或 Codex 的入口设置。

启动分四步，顺序固定。每一步结束都要用户确认，再进入下一步。

在项目入口指向 docs/engineering.md，记录项目已有的架构约束。

## 步骤

1. **讨论**：先和用户讨论目标、非目标、主要使用方式、预期扩展的领域。通用能力（命令行、存储、认证等）缺技术台账登记时，先用 `devkit-select-tech` 选型。先确认目标，再按第 3 步决定是否运行宿主初始化
2. **落档**：把讨论结论写成 `docs/architecture/00-overview.md`，格式遵循 `docs/STYLE.md`。请用户确认「全局设计可以定稿」
3. **入口文件**：需要时运行所用 Agent 自带的初始化命令（如 Claude 的 `/init`），但结论统一写进 `AGENTS.md`，不超过 80 行。`CLAUDE.md` 只保留一行 `@AGENTS.md`，不要在里面另写规则
4. **拆分**：设计定稿后调用 `devkit-split` 生成拆分树。拆分树的确认由该技能负责

## 检查

- 运行 `devkit lint` 确认文档检查通过
- 入口文件超过 80 行时，把细节移到 `docs/` 并在入口文件里放链接

## 不要做

- 设计未确认就拆分，或设计未写成文档就运行宿主初始化
- 让 Agent 的初始化命令覆盖已有的 `AGENTS.md`
- 在 `CLAUDE.md` 里重复 `AGENTS.md` 的内容

## 汇报

按 `docs/STYLE.md` 三段：结果、位置、需要你决定的事。不超过 10 行。
