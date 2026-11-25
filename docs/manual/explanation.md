# 原理说明

- 状态：有效
- 更新：2026-11-24
- 负责：devkit

说明 devkit 为什么这样设计。完整方案见 [方案总览](../design/solution-overview.md)，本文只摘要。

## 工作流

devkit 把开发拆成从需求到回退的一条流程：需求先落成文档，再拆成独立节点，每个节点由独立 Agent 在独立 worktree 里施工，最后评审、合并、发布。全流程与缺口见 [workflow-lifecycle.md](../design/workflow-lifecycle.md)。

## 单一来源与生成物

技能和子 Agent 只在 `toolkit/` 里写一份，再生成 Claude Code 与 Codex 两边的适配文件。这样两家不会各自漂移，规则见 [ADR 0001](../decisions/0001-use-agents-md-as-single-source.md)。

生成物不手改，只改源再重新生成，检查命令会发现不一致。

## 强制靠检查而不是靠自觉

提示词会被忽略，所以关键规则落在 git hook 和文档检查里，不管是谁提交都要通过。依据见 [ADR 0003](../decisions/0003-enforce-by-hooks-and-lint.md)。

## 升级不覆盖用户内容

文件按归属分三类：devkit 拥有的可直接覆盖，用户可能扩展的三方合并，生成后归用户的升级不碰。任何情况下都不静默覆盖用户内容。依据见 [ADR 0009](../decisions/0009-select-upgrade-engine.md) 与 [ADR 0017](../decisions/0017-define-file-classes-and-upgrade.md)。

## 运行时脚本随项目分发

项目里的检查脚本是 devkit 运行时的副本，使项目脱离 devkit 安装也能提交检查。依据见 [ADR 0016](../decisions/0016-vendor-runtime-scripts.md)。

## 说明书的分工

说明书分两部分：给人读的 `docs/manual/` 按 Diátaxis（教程、操作指南、参考、原理说明四类）组织，给 Agent 读的 `docs/agents/` 讲命令与规矩。能从代码生成的参考由脚本生成并检查是否过期，叙述部分由技能 `devkit-manual` 维护。
