# 节点派发图

[打开离线交互流程图](dispatch.html)可查看节点派发的成功、预演和拒绝路径。点击节点看源码依据，小屏可放大或用工具栏查找节点。

| 视图 | 唯一可编辑源 | 依据与用途 |
|---|---|---|
| 派发现状 | [Archify JSON](candidate.json) | Kit 提交 `ba45fd824b659e83d12c1d945b8175b33664398b` 的 CLI 和运行脚本。图中 15 个节点、14 条关系来自静态阅读。 |
| 图源与派生物的设计目标 | [Markdown Mermaid](design.md) · [离线 SVG](design.svg) | [ADR 0007](../../decisions/0007-docs-as-code-with-mermaid-and-adr.md) 与 [ADR 0022](../../decisions/0022-select-diagram-renderer.md) 的已批准约定。原图可从提交 `5b01a04` 取回。 |

[试点实测记录](pilot-checks.json)、[输入与成品指纹](manifest.json)、[完整 finalize 回执](dispatch-finalize.json)、[交付回执](dispatch-delivery.json)与[浏览器检查](dispatch-browser-check.json)可逐项回查。回执保留上游原文，内部绝对路径对应首次验证现场。仓库文件名把 `dispatch.` 前缀换成了 `dispatch-`，可按原命名复制到独立候选目录重查。

更新和回退步骤见[用户手册](../../manual/how-to.md#调用专职绘图助手)。通过评审后整体提交，切勿在此目录直接试错。
