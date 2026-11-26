# 设计目标：图源与派生物

此版据已采纳的 ADR 0007 绘制。它说明设计目标。固定输入为 `ba45fd824b659e83d12c1d945b8175b33664398b` 的[图源约定](../../decisions/0007-docs-as-code-with-mermaid-and-adr.md)。

```mermaid
%% 设计目标中的图源如何生成派生图？
%% ADR 0022 依据提交 5b01a040b0d06ab571e52940d04af5921f62d61e，Archify v3.3.2 固定提交 a0199aab7bc1e87821c286f9b297afb8f98894ec
flowchart LR
    tree["拆分树 tree.md"] -->|脚本生成| deps["节点依赖图"]
    spec["规格与契约"] -->|人工维护| mermaid["Mermaid 图源"]
    interactiveJson["交互图 JSON"] -->|ADR 0022 固定渲染| offlineHtml["离线 HTML"]
```
