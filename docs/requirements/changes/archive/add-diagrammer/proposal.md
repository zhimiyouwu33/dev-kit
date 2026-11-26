# 专职架构图助手

- 状态：已归档（本机试点已验收，见[验收记录](tasks.md)）
- 更新：2026-11-26
- 负责：Codex 实验线总包

## 使用方式

建议注册一个可重复调用的 Codex 角色 `devkit-diagrammer`，默认使用 `gpt-6.2-sol / medium`。复用已有 `$devkit-diagram` 作为手动入口。主会话收到明确的绘图任务，或施工单已授权维护指定图时，可把该图交给角色；普通代码变动只标记受影响的视图。单纯从冻结图源重新渲染可直接运行命令。

拟议的手动用法为「`$devkit-diagram` 让绘图助手按当前提交画出节点派发流程，标明拒绝派发的条件，交付可离线打开的 HTML」。用户也可直接点名角色。现有技能使用 Mermaid。新入口验收要看到真实角色调用及返回，单独收到主会话的图不能证明派发成功。

## 归属与交接

Kit 的角色源位于 `toolkit/agents/`，技能源位于 `toolkit/skills/diagram/`。首轮建议沿用用户级受管角色的注册约定 E7，并为该角色提供 Codex 宿主选择；当前生成器会同时生成两端。在实际项目中只读取已授权的固定版本，写入对应图的候选输出区。图的语义、证据、源与产物由绘图助手维护，项目索引、链接和归档由文档助手接回。主线裁定架构事实的冲突。

## 图源与工具选型

已有节点依赖图以拆分树为依据。普通 Markdown 图以 Mermaid 为源；需要交互浏览时，可让 Archify JSON 成为该视图的唯一源，HTML 从它生成。同一视图需两种呈现时，登记派生方式或说明信息差异。新增 ADR 应说明交互视图对 ADR 0007 的扩展及其适用范围。手册影响为用户操作指南和 Agent 说明书。

2026-11-26 现场核对：本机共享 Archify 的包版本为 `2.16.0-dev.0`（MIT）。候选 v3.3.2 的标签指向 `a0199aab7bc1e87821c286f9b297afb8f98894ec`，包声明 Apache-2.0、Node 18 及以上。建议使用固定版本的独立工具目录，按明确路径调用并保留许可证、NOTICE 和第三方声明。本机 Node 为 v24.16.0，能找到 Chrome，PATH 中无 `mmdc`。候选版的 doctor、真实渲染、离线中文浏览均待试点。[候选发布](https://github.com/tt-a1i/archify/releases/tag/v3.3.2) · [包清单](https://github.com/tt-a1i/archify/blob/a0199aab7bc1e87821c286f9b297afb8f98894ec/archify/package.json) · [NOTICE](https://github.com/tt-a1i/archify/blob/a0199aab7bc1e87821c286f9b297afb8f98894ec/NOTICE)

建议首个真实项目用 Kit 自身。固定一次 `devkit spawn` 的提交，从源码制作派发与拒绝路径 HTML，再从已采纳的 ADR 制作一张 Markdown 目标图。用一个已知变更走增量维护。其他项目接入取决于此试点。实施与模型对照按现有约定分别限定调用次数；第一轮先测标准档，只有成本或正确性影响决策时再做同输入对照。
