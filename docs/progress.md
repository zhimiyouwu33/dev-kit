# 进度

- 状态：有效
- 更新：2026-11-27
- 维护：接手 Agent 每次会话结束前覆盖更新，保持在 60 行以内；历史细节写进 git 提交信息

## 当前交付

当前可安装的实验版是 `v0.2.0a4`（GitHub 预发布，发布标签指向 `0df0c711`，有四个制品）；稳定版为 `v0.1.0`（标签提交 `d5c1f53`）。当前实验施工线为 `feat/wk-design-01`。中间标签 `v0.2.0a3+design.1`、`v0.2.0a3+design.2` 没有发布包；普通 `v0.2.0a3` 指向另一工程线 `7f366e3`，不在本版祖先链，也没有 GitHub 发布。见 [README](../README.md) 与[更新说明](../CHANGELOG.md)。

a4 从 a2 基线累计 WK-DESIGN-01 的设计规范和派发写域双轴审核、七项专业技能、项目设计及联合候选流程，并包含 R2 的四项派发与接回修复。两个带 design 后缀的 a3 标签是该线中间检查点，未作为用户发布版本。509 项全量和 12 项定向验收通过，覆盖合成项目；细节见[设计记录](requirements/changes/add-design/tasks.md)与[复验工单](requirements/changes/fix-delivery/tasks.md)。

Phase 0 至 5 已完成，`v0.1.0` 的构建、安装和下载验收见[发布计划](design/phase5-plan.md#私有发布验收)。Codex P6 是历史实验线。专业技能增益、Claude 宿主与真实业务项目仍待验证。

本地候选 `0.2.0a4+followup.1` 在 `change/toolkit/a4-candidate`。统一升级、协作及回退见[升级手册](manual/update.md)和[区域交付](manual/continuity.md)。Codex 冷接手和同档替代已实跑，Claude 本轮受周额度限制。a4 已从正式发布下载并试装；同一在途 Codex 对话跨实际工具更新继续完成，并由新的冷会话复核。 本地候选补入双票 tidy 空容器释放、实例身份保护和下一张普通票回归；本轮修订后的定向复验待跑，计数以固定提交验收报告为准。

## 恢复工作

1. 核对本机仓库根、分支、HEAD、未提交文件及工作树写者；发布和远端动作由负责人确认。
2. 从 `feat/wk-design-01`、`v0.2.0a4` 接手当前实验线。历史 P6 见[归档变更单](requirements/changes/archive/fix-workflow/proposal.md)。
3. 不把 Kit 夹具结果当作 NLY 或真实业务项目验收；参见[隔离试点操作单](manual/how-to.md#nly-隔离试点操作单)。

## 已确认的决定

| 编号 | 决定 |
|---|---|
| Q2 | 可部署制品只指 devkit 自身；目标项目发布仍由目标项目流程处理 |
| Q3、Q4 | Linux/macOS；最低 Python 3.12；Windows 后续考虑 |
| Q5、Q6、Q7 | 本地或 GitHub 私有发布，不上 PyPI；公开许可证待定 |
| R3、R4 | 目标项目脚本与 hook 零依赖；发布及回退流程须经试点定案 |
| T1、H1 | 独立只读测试 Agent；Codex hooks 与子 Agent 使用用户级安装，已实测 |
| P0、Q14 | 技能与子 Agent 使用统一 `devkit-` 前缀；试点目录保留 |
| S1 | 采用 hatchling、zipapp、uv、ruff、argparse、GitHub Actions；阶段末批量推送并先询问 |
| N1 | Git 操作分为脚本、低档提交信息、对外操作审批；节点不提交；说明书分用户与 Agent，参考自动生成 |
| Q13 | `adopt` 不改既有 `CLAUDE.md`、`AGENTS.md`，只生成建议并提示合并 |
| C1 | 总包负责设计、审查、提交与合并，施工角色由当前宿主与 [ADR 0028](decisions/0028-bind-role-authority.md) 选择 |
| L4 | Python 单根包；Node 用 npm workspaces、node:test、TypeScript、Biome，最低 Node 24；并行子 Agent 一次一个 |

## 未完成事项

- 负责人于 2026-11-27 选定 Kit 发布交接为 A18 实例：入口先列当前可安装版本和 CLI 升级动作，历史说明按版本保留，施工线及中间标签单列。依据见[持续协作增量](requirements/changes/add-continuity/delta.md)。本轮文档未验证真实用户会话、外部项目升级或新版本发布。
- NLY 实际项目试点和 E6 适配插件注册仍待安排；持续协作 A01–A18 的真实会话验证未完成。
- 反馈、存量接管、版本说明、绘图及 P6 的既有验收见 `requirements/changes/archive/` 对应工作包；范围限于各工作包记载的夹具与环境。
