# 设计目标：图源与派生物

此版据已采纳的 ADR 0007 绘制。它说明设计目标。固定输入为 `ba45fd824b659e83d12c1d945b8175b33664398b` 的[图源约定](../../decisions/0007-docs-as-code-with-mermaid-and-adr.md)。

```mermaid
flowchart LR
    tree["拆分树 tree.md"] -->|脚本生成| deps["节点依赖图"]
    spec["规格与契约"] -->|人工维护| mermaid["Mermaid 图源"]
```
