---
name: devkit-manual
description: "维护说明书。用户可感知的行为变化、新增或改动命令与技能之后，交接前，或用户要求更新手册时使用。先重新生成参考，再按 Diátaxis 更新 docs/manual/ 与 docs/agents/guide.md 的叙述。"
model: sonnet
effort: medium
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 维护说明书

说明书分两部分：给人读的 `docs/manual/`，给 Agent 读的 `docs/agents/`。能从代码生成的参考由脚本生成，只有叙述部分手写。

## 步骤

1. **重新生成参考**：运行 `devkit docs`（命令参考）和 `devkit gen`（技能清单），不要手改 `docs/agents/devkit-commands.md`、`docs/agents/skills.md`
2. **判断影响**：对照本次改动，确定要更新哪类文档
   - 新手怎么上手：`docs/manual/quickstart.md`（教程）
   - 完成某件事的步骤：`docs/manual/how-to.md`（操作指南）
   - 命令、字段、配置的查表信息：`docs/manual/reference.md`（参考）
   - 为什么这样设计：`docs/manual/explanation.md`（原理说明）
   - Agent 该用什么命令、哪些文件不能改：`docs/agents/guide.md`
3. **更新叙述**：只改受影响的部分。遵守 `docs/STYLE.md`：结论先行、短段落、无对话腔；不复制大段原文，链接到设计文档和 ADR
4. **登记**：新增或移动文档时更新 `docs/INDEX.md`
5. **检查**：运行 `python3 toolkit/scripts/docs_lint.py --strict` 与 `devkit docs --check`

## 汇报

按 STYLE.md 的三段格式，不超过 10 行：更新了哪些文档、哪些部分未改的原因、需要用户决定的事。
