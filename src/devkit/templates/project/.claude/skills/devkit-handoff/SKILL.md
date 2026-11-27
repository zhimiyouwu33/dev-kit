---
name: devkit-handoff
description: "节点施工结束时补齐 HANDOFF.md 与 CHANGELOG.md，并运行 devkit handoff 检查到「可评审」为止。节点 Agent 完成实现、准备交付时使用。"
model: haiku
effort: low
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 节点交接

在节点自己的 worktree 里做。只改本节点目录，不提交，提交与合并由总包负责。

## 步骤

1. 对照节点 `SPEC.md` 的验收标准，确认每条已满足；未满足的如实写进 HANDOFF
2. 补齐节点的 `HANDOFF.md`：做了什么、没做什么、已知问题、给集成方的注意事项、如何验证
3. 在 `CHANGELOG.md` 追加本次变更；契约相关改动单独标明
4. 运行 `devkit handoff <节点路径>`。读问题清单，逐条修复，再运行，直到输出「可评审」
5. 通知总包可以评审，不要自己提交或合并

## 不要做

- 为让检查通过而改契约、改验收标准或删除检查项
- 在 HANDOFF 里隐瞒未完成项
- 提交、合并、推送

## 汇报

按 `docs/STYLE.md` 三段：结果、位置、需要你决定的事。不超过 10 行。

基于实际工作树请独立 Reviewer 用固定规格和 code-review 评审，提交前另核暂存、未暂存和未跟踪路径。报告两轴及强制门禁。

交接正文链接已确认的规则/资产和受验 tip。收尾说明成果从哪里用、已验行为、未决与恢复条件；有实质后续时给出一步及理由，推荐技能只作导航。
