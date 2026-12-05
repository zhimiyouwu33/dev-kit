# 进度

WK-REQUIREMENTS-TREE-01 a25 固定候选已通过独审与本地验收。独立需求树可从项目外、S1/S2 或评审中调用，覆盖原件、横切约束与候选领域。产品 `7f5fd581`；[验收、下载与回退](handoff/requirement-handoff/a25-acceptance.md) · [完整借展示例](handoff/requirement-handoff/a25-example.md) · [版本登记](handoff/versions.json)。

WK-REQUIREMENTS-ON-DEMAND-01 的 a24 已签收并接回主线。需求整理支持单独使用和中途调用，原任务按既有授权接回。五个通用网页项目已采用共用说明。Linux Python 3.12 与 3.14 各通过 785 项。固定产品 `795e742`，产品与交付证据接回 `942d21e`。详见[a24 验收、采用与恢复](handoff/requirement-handoff/a24-acceptance.md)和[版本登记](handoff/versions.json)。

已用保留的 a23 客户端在独立仓库副本查询新登记，候选身份及登记均为 verified，制品与签收摘要一致。[产品接回的托管运行](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46618238918)返回失败，五个作业的步骤清单均为空，正式发布待另行裁决。

WK-S1-INTENT-01 a23 已签收并接回主线。JBL 反馈 #13 对应的访谈和 Q2 入口已更新，实际网页 S1 项目完成设置回读与首答复验。Linux 两个 Python 版本各通过 775 个用例。固定受测产品 `88823dd`，产品接回 `f8a62b4`。详见[a23 验收、升级与回退](handoff/requirement-handoff/a23-acceptance.md)和[版本登记](handoff/versions.json)。

WK-S1-CLARIFICATION-01 的 a22 候选已签收。固定产品 `5629fe6` 在 Linux 的 Python 3.12/3.14 各通过 775 个用例；独立验收、升级回退与网页演练见[a22 总包回执](handoff/requirement-handoff/a22-acceptance.md)。固定产品、签收与接回点以[版本登记](handoff/versions.json)为准。[网页五阶段指令](manual/stage-projects.md) · [字段及恢复](manual/requirements-handoff.md)

0.2.0a21 联合候选已签收。固定产品 `963edab`；a19 和 a21 的读取器均验证同一 wheel。Linux 的 Python 3.12/3.14 已完成全量复验，两个业务资料样本经隔离试点和独审。实际接回点见[版本登记](handoff/versions.json)，下载与发布状态见[a21 验收](handoff/requirement-handoff/a21-acceptance.md)。

PR #7 的 a21.dev2 合并 a20 固定蓝图与 a21.dev1 固定台账，实现完整研判、S2 功能树、接口写者及区域接手。固定产品 b8ab356、制品及独审结果见[联合候选交付回执](handoff/requirement-handoff/dev2-acceptance.md)。[版本设计](requirements/changes/add-requirement-handoff/delta.md) · [施工验收](requirements/changes/add-requirement-handoff/tasks.md)。

需求接手专项在 a19 主线上形成 0.2.0a21.dev1 开发分支，处理多版与存量线索、有限读取及 S0–S4 网页验证。a20 架构蓝图仍有独立交付线。接回与正式发布待各自门禁。[专项范围](requirements/changes/add-requirement-handoff/proposal.md)

WK-LIVING-BLUEPRINT-01 在 a19 主线基础上建立 0.2.0a20 开发候选。固定候选 ed831fa 通过独立复验和本地回归。[本次验收与四件制品](handoff/living-blueprint/acceptance.md)。已签收版本继续以版本登记为准。[范围与验收](requirements/changes/add-living-blueprint/proposal.md)

WK-DESIGN-READINESS-01 已签收 a19 固定候选 b3e52b0。五题首稿三份直接通过，另两份退修通过；两份长材料各经两轮退修。Linux 全量 694 过，3 项可选另测通过。固定 CI 两次五项零步骤，正式发布待恢复。a18 留给升级简化专项。[完整验收与证据](handoff/design-readiness/acceptance.md)。

WK-PROJECT-ENTRY-01 整体通过，Q1 关闭。该专项签收候选为修补版 0.2.0a17，产品 `fc3b5bb`，接回点 `d0a16da`。首份 a17 已登记替代。沿用固定产品 Linux 回归（680 通过，3 项可选跳过）。正式远端发布另行处理。[最终签收](requirements/changes/fix-project-entry/tasks.md#最终签收) · [安装入口](manual/quickstart.md)。

WK-RELEASE-LIFECYCLE-01 已整体签收并接回 main，Q1、Q2 关闭。该包签收版本为 0.2.0a16，产品 `3b2aa22e1960f786500c169321e7918cc53558d4`，接回点 `f997f6075bc7a6791d46c1f07c373e22b3898d5f`。沿用固定产品全量 679 项通过及 3 项可选插件另测通过的证据。a15、a16 正式发布余项独立保留。[签收回执、安装与升级](handoff/release-lifecycle/scope.md)。
WK-UPSTREAM-01-Q1 已形成整体签收候选。0.2.0a15 修补产品本机受测于 `4bb5bae`，GitHub 同树产品为 `f983de6`。定向 57 项通过，无参全量655 项通过、3 项可选插件跳过、0 失败、0 错误，可选插件另测 3 项通过。六个坏包被拒，双版 NT 资产及后继沿用，普通业务设计冷接手已复验。网页主审已签收并通过 PR #4 接回 main。[发布回执](handoff/upstream-assets/publication.md)。[纠偏交付及逐例证据](handoff/upstream-assets/index-review/INDEX.md)。
a14 产品 `8de779cd1d24b754a54c325a9055aa5b02e96047` 从已接回 a13 的 main 开始。真实跨进程借还、增量纠偏、在途保护、升级恢复与普通入口冷接手均已运行。追加全量 619 过、0 败、3 跳，三个可选用例另测通过，首次失败保留。注释标签 `v0.2.0a14` 与预发布草稿已建，四件附件回下载核对一致。[网页逐例证据](handoff/architecture-review/INDEX.md)。[逐项验收、安装与余项](requirements/changes/add-architecture-evolution/acceptance.md)
- 状态：有效
- 更新：2026-11-29
- 维护：接手 Agent 每次会话结束前覆盖更新，保持在 60 行以内；历史细节写进 git 提交信息

a12 网页独审已核验原制品与完整 JUnit。差额后继固定 `e0abd70`（0.2.0a13），普通 Codex 绑定启动和 a11 项目逐段采用已实测，定向 79 项通过。复杂市集末轮得分 5/6，方案前的全局发现仍部分。[五项差额与接手](requirements/changes/add-solution-discovery/followup.md)。

WK-SOLUTION-DISCOVERY-01 的 a12 产品标签 `v0.2.0a12` 固定于 `07e42be`，已交独立分支及预发布草稿，四个附件下载比对通过。25 项定向、实际制品安装恢复及 Codex 原生会话通过；跨域与盲评保留部分结果。固定产品全量 612 通过、3 个可选用例跳过，这三项在插件环境另行通过。[逐项验收与接手](requirements/changes/add-solution-discovery/acceptance.md)。

WK-PROJECT-INBOX-01 已完成 a11 固定候选交付并实装 NLY。远端标签 `v0.2.0a11` 指向产品 `1708816f22c3d42669d6edb132b17fa798081eb8`。109 项定向通过，完整套件待验。目录初始化、恢复及真实项目核验见[项目资料目录施工单](requirements/changes/add-project-inbox/tasks.md)。

WK-UPDATE-COMPAT-01 本地产品固定于 `c00d907a4f8cfef81863c33dd1fe23c7f47a6974`（0.2.0a10）。负责人选定修订后定向验收，108 项定向、12 项 R2 与实际宿主通过，最终产品的无参全量待验。已生成专用槽启动、局部升级与恢复、联合写权和宿主隔离的[逐项验收与采用步骤](requirements/changes/fix-update-compat/acceptance.md)。

a9 任务线从 a8 完整接手 4396e67 派生。a9 方案 `b1b593c` 已独审通过，按条件授权完成施工、定向验证及 C 一次复测。产品 `0.2.0a9` 固定于 `62cb555955eb130809f10116e4f04f116453756a`。61 项定向、5 项控制、真实插件 3 项、R2 12 项通过；制品逐文件一致，安装、前进与回退通过。无参全量在获准窗口通过，573 过、3 项可选插件用例跳过，具备本地候选签收条件。最终本地验收为 `e90c676`。远端任务分支保留验收父链，a9 标签固定产品，GitHub 草稿的四件附件已校验。发布等待额度恢复后的固定产品 CI 矩阵。下一步优先做真实业务试用前的环境核查。逐项证据见[验收](requirements/changes/change-workflow/acceptance.md)。

产品 `57a629229522e2c62168f5f7229425c1d0b8b0a7` 按所有者批准的 e7838bb 实现拆票后的执行建议、固定成果冷接和精准测试；本地独审、573 项全量及 12 项 R2 专项通过，3 项可选用例在插件环境通过，a7 到 a8 隔离升级已验证。验收证据见[验收与余项](requirements/changes/change-execution/acceptance.md)。

远端注释标签 `v0.2.0a8` 解引用到该产品提交，草稿 PR 为 #3。产品 CI run `46073208997` 的五个 job 均为 0 step；check-run `140754793454` 指明账户付款或支出上限阻止任务启动，故远端 CI 尚无产品测试结论。PR 保持草稿；a8 不是 GitHub Release 或可下载版本。a8 交接时可下载实验版为 `v0.2.0a5`，稳定版为 `v0.1.0`。正式发布待负责人确认。

a6 产品 `e936a00` 与标签 `547d1483` 有版本差异，a7 产品 `8c51988` 后续修订。历史试点、541 项 Linux 全量、12 项 R2 及在途升级见[固定候选](handoff/curation.md)和[逐项结果](requirements/changes/add-curation/acceptance.md)。

## 当前交付

已发布的实验版是 `v0.2.0a11`（GitHub 预发布，附 wheel、源码包、单文件程序及校验和）；稳定版为 `v0.1.0`（标签提交 `d5c1f53`）。a8 候选在独立任务分支 `change/toolkit/change-execution`；`feat/wk-design-01` 为此前施工线。中间标签 `v0.2.0a3+design.1`、`v0.2.0a3+design.2` 没有发布包；普通 `v0.2.0a3` 指向另一工程线 `7f366e3`，不在本版祖先链，也没有 GitHub 发布。见 [README](../README.md) 与[更新说明](../CHANGELOG.md)。

a4 从 a2 基线累计 WK-DESIGN-01 的设计规范和派发写域双轴审核、七项专业技能、项目设计及联合候选流程，并包含 R2 的四项派发与接回修复。两个带 design 后缀的 a3 标签是该线中间检查点，未作为用户发布版本。509 项全量和 12 项定向验收通过，覆盖合成项目；细节见[设计记录](requirements/changes/add-design/tasks.md)与[复验工单](requirements/changes/fix-delivery/tasks.md)。

Phase 0 至 5 已完成，`v0.1.0` 的构建、安装和下载验收见[发布计划](design/phase5-plan.md#私有发布验收)。Codex P6 是历史实验线。专业方法已有四场受控比较，长期增益、Claude 宿主与真实业务项目仍待验证。

a5 的功能基点为 `ec72adf`。该候选在 Linux 隔离环境通过全量 532 项、R2 专项 12 项，走通在途升级、双票共同接回与同区下一张普通票。Codex 冷接手、同档替代与独审已实跑。Claude 端受周额度限制。升级与回退见[升级手册](manual/update.md)，写权规则见[区域交付](manual/continuity.md)。

## 恢复工作

1. 核对本机仓库根、分支、HEAD、未提交文件及工作树写者；发布和远端动作由负责人确认。
2. 本分支从 [a14 接手记录](requirements/changes/add-architecture-evolution/acceptance.md)定位产品与验证父链；其他任务按负责人确认的固定提交接手。开发分支可移动。收尾材料与证据见[核查入口](handoff/verification.md)。历史 P6 见[归档变更单](requirements/changes/archive/fix-workflow/proposal.md)。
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

- 负责人于 2026-11-27 选定 Kit 发布交接为 A18 实例：入口先列当前可安装版本和 CLI 升级动作，历史说明按版本保留，施工线及中间标签单列。依据见[持续协作增量](requirements/changes/add-continuity/delta.md)。发布入口已交付，独立读者已使用。本轮已获准将普通安装入口与独审入口分开。正式派票已固定同一份交接文档，经独审和父旅程验收接回；两代派票、跨会话复用与范围见[候选验收](requirements/changes/add-curation/acceptance.md)。所有者本人试用及外部项目升级待反馈。
- 两包 51 项逐项判定见[统一升级](requirements/changes/add-update/tasks.md#a5-逐项结论)与[持续协作](requirements/changes/add-continuity/tasks.md#a5-逐项结论)。a5 跨项目共享 CLI 需人工阻断。新候选已在 Kit 项目验证三类对象、技能导航、口语指导及定向准入。双宿主继承、长期收益、NLY 试点和 E6 插件注册仍待验证。
- 反馈、存量接管、版本说明、绘图及 P6 的既有验收见 `requirements/changes/archive/` 对应工作包；范围限于各工作包记载的夹具与环境。
