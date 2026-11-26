# Agent 使用指南

- 状态：有效
- 更新：{{日期}}
- 负责：{{项目名}}

给在本项目工作的 Agent：怎么用 devkit 的检查、生成与技能。给人读的手册见 `docs/manual/`。

## Codex 节点派发

运行 `devkit spawn <节点>` 后，使用输出的 Codex 启动命令进入节点目录，再粘贴任务提示。默认节点使用 standard 档，主线使用 deep 档。角色配置由 `devkit gen` 生成，用户确认安装计划后用 `devkit gen --install-user --yes` 更新。

## 常用命令

| 目的 | 命令 |
|---|---|
| 在负责节点创建变更草稿 | `devkit change new <节点路径> <变更名>` |
| 文档检查（提交前必须通过） | `python3 toolkit/scripts/docs_lint.py --strict` |
| 测试（只输出摘要） | `devkit test`，或交给 `devkit-tester` 子 Agent |
| 重新生成适配文件 | `devkit gen` |
| 环境自检 | `devkit doctor` |
| 升级 devkit 管理的文件 | `devkit upgrade --dry-run`，确认后 `devkit upgrade` |

不要直接运行测试框架把原始输出读进主会话。

## 跨区任务

从接回节点的变更单读取共同目标、责任范围和相关契约，各节点在自己的工作树内实施。交接时写受测提交、命令、计数与日志路径。总包在候选提交显式运行 `devkit test -- modules/integration/tests`，核对业务用例和用户验收后关闭共同任务。

## 不能手改的文件

| 文件 | 如何更新 |
|---|---|
| `.claude/`、`.agents/`、`toolkit/generated/` | 改 `toolkit/skills/`、`toolkit/agents/`、`toolkit/agents.toml` 后运行 `devkit gen` |
| `docs/agents/skills.md` | `devkit gen` |
| `docs/agents/devkit-commands.md` | `devkit docs`（devkit 自己的命令参考） |
| `toolkit/scripts/` | 随 devkit 升级更新，不要手改 |

## 提交与推送

- 提交前文档检查必须通过；hook 会再检查一次
- 不擅自执行 `git push`、部署或发布
- 不自行合并到上级分支，交给总包

## 技能

清单见 `docs/agents/skills.md`。Claude Code 里用 `/名字` 启动，Codex 里用 `$名字` 启动，例如 `/devkit-split` 与 `$devkit-split`。

### 流程技能

| 技能 | 用途 | 启动方式 |
|---|---|---|
| `devkit-kickoff` | 新项目启动四步 | 自动或手动 |
| `devkit-add-node` | 新增节点，拆分树改回待确认 | 自动或手动 |
| `devkit-handoff` | 节点补齐交接文档，检查到「可评审」 | 自动或手动 |
| `devkit-accept` | 派发前起草验收测试；集成后验收 | 只许手动 |
| `devkit-integrate` | 评审通过后提交并合并 | 只许手动 |
| `devkit-release` | 发布与推送计划 | 只许手动 |
| `devkit-rollback` | 回退节点及其闭包 | 只许手动 |

流程有两个人工确认点：集成后验收通过时由用户确认；发布前由用户明确同意后才加 `--yes`。推送另需用户批准。

改了命令、技能或用户可感知的行为后，用 `devkit-manual` 更新说明书。

## 架构图与流程图

Codex 中可点名 `devkit-diagrammer`，或输入 `$devkit-diagram` 并说明输入版本、读者和交付格式。节点依赖图复用拆分树，交互图使用独立工具目录中的 Archify v3.3.2。图源、验证回执和离线 HTML 随项目图表放置，文档员接回索引。

存量项目在授权副本运行 `devkit brownfield status` 并使用 `$devkit-brownfield` 恢复调查。验收后使用 `$devkit-release-notes` 整理用户影响。
