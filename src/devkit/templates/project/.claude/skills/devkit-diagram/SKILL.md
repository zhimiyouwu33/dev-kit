---
name: devkit-diagram
description: "生成或更新架构图和流程图（Mermaid 文本）。用户要求画图，或设计、契约、拆分树发生变化需要同步图时使用。节点依赖图优先用脚本从 tree.md 生成，不要手画。"
model: haiku
effort: low
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 画图

图是文本（Mermaid，`.mmd`），和代码一起版本管理，不放截图。

## 选哪一层

对应 C4 的层级，一张图只回答一个问题：

| 要回答的问题 | 层级 | 位置 | 文件名 |
|---|---|---|---|
| 系统和外部是什么关系 | 上下文 | `docs/diagrams/` | `context.mmd` |
| 有哪些节点、谁依赖谁 | 容器 | `docs/diagrams/` | `containers.mmd` |
| 节点内部有哪些组件 | 组件 | `modules/<节点>/diagrams/` | `component.mmd` |
| 某个关键流程怎么走 | 时序 | `modules/<节点>/diagrams/` | `flow-<流程名>.mmd` |

## 步骤

1. **节点依赖图不要手画**：运行 `python3 toolkit/scripts/tree_to_mermaid.py`，由 `docs/architecture/tree.md` 生成 `docs/diagrams/containers.mmd`。要改图，改 tree.md
2. 其他图：先读相关的 SPEC 或契约，只取需要的部分，不要通读整个目录
3. 一张图不超过 15 个节点。放不下就拆成两张，或提高抽象层级
4. 命名按 `docs/NAMING.md`；文字用中文，标识符用英文
5. 校验语法：`python3 toolkit/scripts/docs_lint.py --mermaid`
6. 更新所在目录的 `INDEX.md`

## 要求

- 箭头方向统一：指向被依赖者
- 每张图第一行用 `%%` 注释写明它回答的问题
- 图里的名字必须和 tree.md、SPEC 中的名字一致
- 不画代码级细节，除非用户明确要求
