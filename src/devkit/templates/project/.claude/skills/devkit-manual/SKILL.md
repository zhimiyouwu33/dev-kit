---
name: devkit-manual
description: "维护说明书。操作步骤、命令参数、技能入口变化，或用户要求更新手册时使用。已知路径的普通文字修正直接编辑并严格检查。"
model: sonnet
effort: medium
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 维护说明书

业务项目发布按本项目节点与 release.lock 执行。维护 Workflow Kit 自身 Python 包时，从 Kit 仓库 docs/manual/release.md 核对固定源码、签收制品、主线接回、发布授权与回读，安装入口按版本登记维护。

说明书分两部分：给人读的 `docs/manual/`，给 Agent 读的 `docs/agents/`。能从代码生成的参考由脚本生成，只有叙述部分手写。

## 步骤

1. **判断影响**：对照本次改动，确定要更新哪类文档
   - 新手怎么上手：`docs/manual/quickstart.md`（教程）
   - 完成某件事的步骤：`docs/manual/how-to.md`（操作指南）
   - 命令、字段、配置的查表信息：`docs/manual/reference.md`（参考）
   - 为什么这样设计：`docs/manual/explanation.md`（原理说明）
   - Agent 该用什么命令、哪些文件不能改：`docs/agents/guide.md`
2. **更新叙述**：只改受影响的部分。起草文档或调整结构、风格时参照 `docs/STYLE.md`。新增、移动或删除文档时更新所在目录的 `INDEX.md`。
3. **生成参考**：命令参考变化时运行 `devkit docs`；技能清单变化时运行 `devkit gen`。参考文件由对应命令生成。
4. **检查**：运行 `python3 toolkit/scripts/docs_lint.py --strict`。命令参考或技能清单受影响时，另用 `devkit docs --check` 或 `devkit gen --check` 检查对应生成物。

## 汇报

按 `docs/STYLE.md` 汇报实际结果、验证和适用的下一步。
