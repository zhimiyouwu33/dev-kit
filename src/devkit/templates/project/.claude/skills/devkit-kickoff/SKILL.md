---
name: devkit-kickoff
description: "启动一个新项目：先与用户讨论全局设计，写成 docs/architecture/00-overview.md，再把 Agent 入口规则写进 AGENTS.md，最后交给 devkit-split 拆分。用户说「新项目」「从零开始」「启动项目」时使用；底座就绪后启动设计讨论。"
model: sonnet
effort: medium
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 新项目启动

先核对底座。新目录用 `devkit init` 建项目；已有代码或已落档的设计用 `devkit adopt` 保留现有文件。以下步骤中“宿主初始化”专指 Claude 或 Codex 的入口设置。

从一条真实旅程开始，记录用户和失败条件。讨论时按需调用项目固定的 domain-modeling、grill-with-docs 和 codebase-design。由 Diagrammer 根据事实形成目标架构与运行流。总包与 Split 可在正式批准前反复修订物理布局、逻辑树、写域、测试与工作区预览。

## 步骤

1. **讨论**：先和用户讨论目标、非目标、主要使用方式、预期扩展的领域。通用能力（命令行、存储、认证等）缺技术台账登记时，先用 `devkit-select-tech` 选型。先确认目标，再按第 3 步决定是否运行宿主初始化
2. **落档**：把讨论结论写成 `docs/architecture/00-overview.md`，格式遵循 `docs/STYLE.md`。登记总包负责的共享资源和各端公共行为，标明开放问题
3. **入口文件**：需要时运行所用 Agent 自带的初始化命令（如 Claude 的 `/init`），但结论统一写进 `AGENTS.md`，不超过 80 行。`CLAUDE.md` 只保留一行 `@AGENTS.md`，不要在里面另写规则
4. **拆分**：有候选蓝图时调用 `devkit-split` 生成拆分树。与设计包一起提交独立 Reviewer 复核，用户确认后由 design approve 登记

## 检查

- 运行 `devkit lint` 确认文档检查通过
- 入口文件超过 80 行时，把细节移到 `docs/` 并在入口文件里放链接

## 不要做

- 批准前创建正式施工分支，或使用未经复核的蓝图派发
- 让 Agent 的初始化命令覆盖已有的 `AGENTS.md`
- 在 `CLAUDE.md` 里重复 `AGENTS.md` 的内容

## 汇报

按 `docs/STYLE.md` 三段：结果、位置、需要你决定的事。不超过 10 行。

## 讨论边界与设计取舍
只讨论时只读，不初始化、不派发，不让画图替代设计。普通已授权小修不加载完整架构流程。对重大设计，用一个用户结果和一个失败反例串起「实际入口 → 同一业务裁决 → 唯一状态写者 → 可复验依据」。独立核 CLI、网络或 Agent 入口，不仅看旧文档；记录并发、重放、失败后的状态，标记已证、目标及缺口。
对影响交付的决定，比较不加组件的方案与至少一个真实替代，解释资源/权限约束、推荐理由、何种测量结果会推翻它。已知入口遗漏先修设计输入，再画现状、目标、时序和写域。使用现有独审，不常驻加载外部架构技能。
