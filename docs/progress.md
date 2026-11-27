# 进度

- 状态：有效
- 更新：2026-11-27
- 维护：接手 Agent 每次会话结束前覆盖更新，保持在 60 行以内；历史细节写进 git 提交信息

## 当前阶段

WK-ARCH-QUALITY-01 R2 的区域派发与接回修复随实验版 `v0.2.0a4` 交付。局部规格、固定版本验证、空闲区域续派与父票据使用同一开发入口，见[操作手册](manual/how-to.md#局部规格与联合工单)。本次签收覆盖合成项目中的四项修复。专业架构方法、技能增益和真实业务宿主仍待验证。

Phase 0 到 5 已完成。`devkit v0.1.0` 已发布到 GitHub 私有仓库。轮子、远端 Git 提交和单文件程序均在干净环境完成版本、建项目和检查验收。见[发布验收](design/phase5-plan.md#私有发布验收)。

Codex 实验线完成 P6。继续实验使用 `feat/codex-phase6`，正式发行版见上述 P5 记录。

WK-DESIGN-01 从 a2 独立开发，本线为 `feat/wk-design-01`。两项负责人裁决及实际验收分项见[联合候选记录](requirements/changes/add-design/tasks.md)。

## 阶段状态

| 阶段 | 状态 |
|---|---|
| Phase 0 接手与验证 | 已完成（`docs/design/pilot-findings.md`） |
| Phase 1 可安装的命令行骨架 | 已完成 |
| Phase 2 清单与升级 | 已完成 |
| Phase 3 git 助手与全流程命令 | 已完成，含收尾包（`docs/design/flow-acceptance.md`） |
| Phase 4 语言模板 | 两个试点验收通过，已推送，CI 通过 |
| Phase 5 发布 | 已完成，`v0.1.0` 对应提交 `d5c1f53`，发布和下载验收均通过 |
| Phase 6 自举与文档 | Codex 实验线已完成，自举、首次安装和三个回归验收见[接回记录](requirements/changes/archive/fix-workflow/tasks.md) |

## 恢复工作时

1. 读 `AGENTS.md` 与本文件，核对当前分支、待推送提交和远端 `main`。新环境用 `bash scripts/dev-setup.sh` 建立并验证。
2. Codex 实验线用 `feat/codex-phase6` 施工与远端同步。对照点为 `v0.1.0`，任务和接回记录见[实验线变更单](requirements/changes/archive/fix-workflow/proposal.md)。
3. 试点保留在 `~/devkit-pilot/`、`~/devkit-pilot-p3/`、`~/devkit-pilot-p4-py/` 与 `~/devkit-pilot-p4-node/`。

## 主要决定（详细记录见 git 历史与各 ADR）

| 编号 | 决定 |
|---|---|
| Q2 | 可部署制品只指 devkit 自身（轮子、源码包、`devkit.pyz`）；目标项目由 devkit 管到 `release.lock`、tag、变更记录与人工确认，构建部署交给语言模板的 CI |
| Q3、Q4 | 支持 Linux 与 macOS，Windows 以后做；最低 Python 3.12 |
| Q5、Q6、Q7 | 本地构建安装或 GitHub 私有仓库发布，不上 PyPI；许可证公开前再定 |
| R3 | ADR 0005 收窄：目标项目内的脚本与 hook 零依赖；`devkit` 命令可以有依赖；Phase 1 前对升级引擎选型 |
| R4 | 回退语义在试点后出 ADR 草案；定案前不做 `release`、`rollback` 命令 |
| T1 | 独立测试 Agent `tester`（F5）：摘要脚本、轻量档子 Agent、规则三层；只读只报告；Phase 0 先做 Claude 端 |
| H1 | Codex hooks 与子 Agent 装在用户级，信任一次（E7，已实测） |
| P0 | ADR 0010 采纳；子 Agent 与技能统一加 `devkit-` 前缀（Q14）；试点目录保留 |
| S1 | Phase 1 选型采纳：hatchling 与 zipapp、uv、ruff、argparse、GitHub Actions（ADR 0011 到 0015）；推送在阶段结束时批量进行，推前询问 |
| N1 | 新需求设计（用户 2026-11-24 确认）：git 助手三层（脚本、低档模型只写提交信息、对外操作人工批准），节点不提交、审查后由助手提交，放 Phase 3 第一项；说明书分用户手册与 Agent 说明书，参考自动生成，`devkit-manual` 为 standard 档、自动加手动；只许手动的技能为 split、spawn、devkit-git 与 Phase 3 流程技能；项目技能不带前缀，devkit 自带技能只能停用 |
| Q13 | `adopt` 不修改已有的 `CLAUDE.md`、`AGENTS.md`：建议版本写到 `.devkit/` 下并报告，用户合并前检查对这两个文件只给警告 |
| C1 | 协作约定：Opus 设计审查并负责提交合并，Sonnet 按任务包施工，Phase 1 只用 Claude；远程是 GitHub 私有仓库 `zhimiyouwu33/workflow-kit`，本地历史推到新分支 `main`，`archive/v1` 不动 |
| L4 | Phase 4 选型（用户 2026-11-25 确认，ADR 0019 到 0021）：Python 用单根项目加 hatchling 包列表；Node 用 npm workspaces、`node:test`、TypeScript（类型剥离加 `tsc`）、Biome，Node 24 及以上；语言叠加层覆盖底座，清单记录 `lang` 与 `slug`；同时施工的子 Agent 一次 1 个 |

## 剩余需求与待裁决

- 2026-11-26 核对：远端实验线 `ad87782` 的 CI 已通过，远端 `main` 仍在 `v0.1.0`。
- I5、K13、K14 已完成本地验收；各工作包的验收结果和全量测试记录见[收件修复](requirements/changes/archive/fix-document-intake/tasks.md)、[版本更新说明](requirements/changes/archive/add-release-notes/tasks.md)与[存量项目接管](requirements/changes/archive/add-brownfield/tasks.md)。K14 仅为 Kit 夹具结果，NLY 不在本次目标内。
- K5 的[节点变更单命令](requirements/changes/archive/add-change-command/tasks.md)已在实验线完成本地验收。F7 的 [Codex 派发模型档位](requirements/changes/archive/configure-codex-dispatch/tasks.md)已通过本地验收。E6 的适配插件注册仍待排期。正式发行版仍为 `v0.1.0`。
- 已支持逻辑节点绑定旧源码路径；更复杂的真实项目映射及架构例外，待有授权项目时再核对。

- Codex 文档维护员改用 Luna/high 处理文档比对。专职绘图角色已安装，Kit 自身试点 A01–A10 已通过。[可打开的派发图](design/dispatch-view/README.md) · [验收记录](requirements/changes/archive/add-diagrammer/tasks.md)。其他项目接入和正式发布待安排。

本轮代码候选 `34bd37db4b542168c368a74f241bf0a57fa0bab4`。Kit 全量回归 438 项通过，干净环境安装、独立发布与回退负例通过。本机试点保存在 `~/.local/state/devkit/reviews/wk-bf01-isinl8if/`。用户已批准实验版 `v0.2.0a1`。远端预发布提供轮子、源码包、单文件程序与校验和，[下载与更新说明](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.2.0a1)。

K15 独立反馈助手已完成本地安装及私库实测，453 项回归通过。合成测试单已关闭，[验收记录](requirements/changes/archive/add-feedback/tasks.md)可回查。`v0.2.0a2` 版本说明、安装手册和 NLY 隔离试点操作单已整理；版本发布入口为 [GitHub v0.2.0a2](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.2.0a2)。NLY 实际项目验收仍待按[操作单](manual/how-to.md#nly-隔离试点操作单)执行。

WK-DESIGN-01 本地候选 `690392c` 已完成新旧联合施工、跨入口反例、升级与回退验证。两种 Linux Python 各 474 项通过。详细结果及宿主限制见[工作包](requirements/changes/add-design/tasks.md)。

## R2 派发与接回修复候选

从 design.2 的 061a4db 建立独立施工区，受验提交为 778030f。509 项全量和 12 项定向回归通过，四项修复已独立复核。实验线为 `feat/wk-design-01`。见[复验工单](requirements/changes/fix-delivery/tasks.md)和[实验版下载](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.2.0a4)。
