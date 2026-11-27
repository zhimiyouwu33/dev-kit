# 统一更新的任务与验收

- 状态：已确认
- 更新：2026-11-27
- 负责：Kit 总包

负责人已批准以下施工范围。下表保留原验收条件。本地候选的实物验收包含真实 uv 工具入口、固定提交和 wheel、混合区域、用户配置保护与恢复。候选证据按实际运行场景签收。

## 拟议任务顺序

1. 固定接回后的源码及在途写域。核对新旧安装、来源证明、模板、宿主和旧 CLI 首次引导；形成只读预览样例。验 A01、A02 的身份判定。
2. 在隔离的真实 uv 环境实现来源选择、固定目标、安装与安装后回查，验证旧工具可调用或可靠延期。验 A01、A02、A05、A12。
3. 接入总包 upgrade、阶段记录与恢复，验证项目定位、无变化快路径及合并与检查失败。验 A03、A07、A09、A10。
4. 对接后台最终交付的区域、派发及批准依据，建立只读盘点，确认哪些区域可快进。验 A04 至 A06、A08 的预览与阻断。
5. 将已确认公共基线同步至合格区域，用固定任务证据跑完旧任务接回与下一轮派发。验 A04 至 A06、A08、A09。
6. 复用宿主差异预览，验证用户定制、共享助手与重启范围。验 A07、A11。
7. 更新说明书、构建固定候选，在真实安装中复跑下列场景和既有工作流。接回人逐项记录通过、延期、阻断与证据路径。验 A01 至 A12。

## 验收场景

| 编号 | 操作及通过条件 |
|---|---|
| A01 | 从真实旧 CLI 安装起步，按首用说明进入更新。另开进程从 PATH 调用，核实可执行路径、版本及与固定目标相符的来源。 |
| A02 | 准备同版本号、不同完整提交且模板内容不同的两个候选。计划能识别差异；计划后移动实验分支，安装、模板及区域仍对应原定目标。 |
| A03 | 在未拆分项目的子目录执行一次普通更新，核查清单、实际文件和既有业务行为。全程无须重新接管。另从项目外验证只涉及本机。 |
| A04 | 已拆分项目的可同步区域全部空闲，经总包验证后逐一快进。对照实际集成分支 SHA、worktree 和基础设施内容。区分合法未派发与状态未知。 |
| A05 | 在同一项目中保留干净但已获派的工作区。更新其他安全范围后，原任务用旧版证据与程序完成、获准接回，新一轮按新版基线派发。无法保障旧程序时应延期其共享更新。 |
| A06 | 保留含未合并提交的干净区域和另一个含未提交文件的区域。核对引用、提交可达性、文件内容和 worktree 均受保护；预览后新增改动也应受保护。 |
| A07 | 分别修改受管、可合并及项目自有文件和用户角色配置。检查定制保留；产生人工项或仅有升级后检查失败时，区域引用停止在原处。 |
| A08 | 分别改变普通工具、已批准公共契约和运行验证条件。核查复核范围、实际验证提交以及旧批准证据。缺少所需批准或验证时阻断同步或续派。 |
| A09 | 分别制造下载、权限、安装、合并、验证失败与部分区域已成功后的中断。核实阶段、日志、可还原的源和备份；重试或恢复后核对各区与程序身份，保留已完成成果。 |
| A10 | 比较纯预览和无变化重复运行前后的项目、用户配置、安装路径与 Git 引用；均无新增修改，后者不重跑升级。 |
| A11 | 在隔离用户配置下真正启动新的 Codex 会话，检查实际读取的规范、技能与模型配置，并保留正在工作的旧会话。仅生成文件不能验收。 |
| A12 | 从固定候选的真实 Git 来源及 wheel 安装核对身份和兼容范围。在真实 uv 工具环境回归项目升级、派发、接回及既有门禁，留安装与运行记录。 |

## 实物证据

至少一个真实 Git 测试项目同时包含可同步空闲区、在途区和未合并成果，另设未拆分对照。记录升级前后完整提交、区域引用、实际文件内容或哈希、清单、安装器来源、PATH 和实际命令退出码。串起总包升级、部分同步、旧任务接回与下轮派发，保留真实运行日志。验收仅使用隔离 Kit 项目。模拟输出和文档检查不能计为产品通过。

A02、A05 和 A09 加验用户选定线路保持、固定版本不自动推进、同号制品差异、在途旧程序可调用、只延期受影响范围与中断后按原目标恢复。以真实安装记录、Git 引用和新进程行为核查。

本轮总包负责公共规格、共享进度、接口及接回。升级票在独立的 wk-a4-followup 工作树处理 update、模板升级、用户侧配置保护、区域盘点和其回归。运行时区域互斥由该票提供 region_lock(root)，派发方在实际写入前共用。已有独立审核核对 a4、同号制品和干净获派工作树的反例。

## 联合候选接回记录

已在隔离 uv 工具目录从 a2 走通旧 CLI 引导、新 PATH 进程、总包更新和无变化重复运行。显式实验分支在确认期间移头后仍安装原提交。人工改写或删除的角色、hook 与管理记录保留；启动器损坏、原 wheel 移走后仍能以旧轮子副本恢复。旧工作树获派两票时，脏总包先阻断，再沿原目标重试；空闲区先推进，旧写者按旧凭据完成，接回人使用当前程序复核两个原 tip、父旅程并推进。运行资料按提交和制品摘要随本地候选交付。


## 模块归属

统一升级入口负责确认、加锁与重试。`core/update_source.py` 核验选定来源，`update_install.py` 核验 uv 工具、安装槽位与恢复入口，`update_project.py` 负责模板和区域基线；原 `upgrade_plan.py` 使用 `upgrade_actions.py` 判定单个文件如何合并。各模块共同沿用原清单和回执，便于分别复验 CLI 与项目状态。

派发的工作树解析与创建归 `runtime/spawn_workspace.py`，沿用原 Git 分支和逐工作树派发记录。`spawn.py` 负责约束、授予写权与正式入口；启动提示由已有 `spawn_prompt.py` 输出。库调用、项目内脚本及安装制品均需核验。Python 与 Node 模板的写权约定来自同一底座。

## a5 逐项结论

产品固定在 `c065bdd`。下表采用[交接证据包与判定口径](../../../handoff/verification.md)，文件名是包内相对路径。`final/` 为功能候选 `ec72adf` 的运行原件，`release/` 与 `shared/` 为 a5。编号在本单内有效。验收场景与功能分别判定，单项目用例通过不能覆盖多项目共享的风险。

| 需求 | 状态 | 已观察的行为、边界 | 原件 |
|---|---|---|---|
| U01 | 实际完成 | 项目外更新 uv 工具，项目内一次确认处理总包和合格区域；a2 实装有独立控制入口。 | `final/legacy.log`、`release/idle-upgrade.log`、`final/journey-mixed.log` |
| U02 | 实际完成 | 正式 Release、指定开发分支、固定来源分别解析；同号异提交、确认中分支移头、旧清单未知和重复预览都有记录。 | `final/official.log`、`final/experimental.log`、`release/idle-upgrade.log` |
| U03 | 实际完成 | Git、wheel 和安装回执可对照，新 PATH 进程再报身份；验证覆盖 uv 管理的普通单工具安装。 | `final/packages.log`、`final/faults.log`、`release/download-install.log`、[安装核查](../../../../src/devkit/core/update_install.py) |
| U04 | 实际完成 | 从区域定位总包，保留用户改写；人工合并与仅验证失败两类都保留总包和集成引用。 | `final/template-errors.log`、`final/journey-mixed.log`、[区域定位回归](../../../../tests/test_update.py) |
| U05 | 实际完成 | **当前项目内**盘点票、worktree、脏文件和未合并提交；合法未派发与状态未知分列，多个原因可共存。 | `final/journey-mixed.log`、`release/pilot-update.log`、[盘点回归](../../../../tests/test_update.py) |
| U06 | 实际完成 | 有公共运行依据的区域逐个快进；引用锁故障解除后重试只推进剩余区域，确认后受检状态变化会拒绝。 | `final/faults.log`、`final/journey-next.log`、[状态变化回归](../../../../tests/test_update.py) |
| U07 | 部分完成 | 同项目能延期共享 CLI，也能用已绑定的独立旧程序完成旧票。跨项目共用槽位的另一项目未纳入升级或恢复盘点；该场景执行限制见升级手册。 | `final/retention.log`、`final/journey-next.log`、`shared/ticket/b-dispatch-record.json`、`shared/forward/after-restore.txt` |
| U08 | 实际完成 | 普通工具变化、局部规格和公开契约走各自门禁；直接业务提交缺推广依据时被拒。结论限 Kit 既有设计与验证规则。 | `final/regional.log`、`r2/junit.xml`、`rule-history/commands.log`、[验证回归](../../../../tests/test_update.py) |
| U09 | 部分完成 | 已保存用户定制、删除的 hook、非本项目助手，新 Codex 会话读取安装内容。跨项目仍在使用的共享宿主资源缺少全机在途盘点。 | `final/experimental.log`、`cold/live-new.md`、[用户配置回归](../../../../tests/test_update_recovery.py) |
| U10 | 部分完成 | 单项目可按日志固定目标重试、恢复模板或 CLI，安装器故障和部分区域失败已注入。共享 CLI 回退也须核实其他项目。 | `final/faults.log`、`final/template-errors.log`、`shared/ticket/b-dispatch-record.json`、`shared/forward/after-restore.txt` |
| U11 | 实际完成 | 默认预览、无变化短路、延期项目和日志可见；更新入口由调用者启动。详细运行输出为中文，含程序身份与范围。 | `release/idle-upgrade.log`、`release/pilot-update.log`、[命令入口](../../../../src/devkit/commands/update.py) |
| U12 | 实际完成 | 固定标签及制品可安装，手册覆盖引导、各来源、区域、续派与恢复；a5 使用者另需遵守本次共享槽位限制。 | `release/receipt.json`、`release/download-install.log`、[统一更新](../../../manual/update.md) |

| 验收 | 状态 | 场景、观察及仍缺的证据 | 原件 |
|---|---|---|---|
| A01 | 实际完成 | 真实旧 wheel 装入 uv，独立控制程序执行升级，新 PATH、提交和制品摘要对应。 | `final/legacy.log`、`release/idle-upgrade.log` |
| A02 | 部分完成 | 同号不同源码，确认期间移头后程序与模板仍用原 SHA；混合区域快进另有实跑。缺在同一次移头试验里对实际区域引用的核验。 | `final/experimental.log`、`final/journey-mixed.log` |
| A03 | 部分完成 | 旧项目和项目外升级均跑通，区域子目录定位另有回归。现有记录不足以逐一签收未拆分项目从子目录启动及原业务行为复测。 | `final/legacy.log`、`release/idle-upgrade.log`、[定位断言](../../../../tests/test_update.py) |
| A04 | 实际完成 | 两个空闲区域最终快进同一总包提交；记录引用、失败中间态与重试。未派发和未知另有案例。 | `final/faults.log`、`release/pilot-update.log`、[未派发断言](../../../../tests/test_update.py) |
| A05 | 实际完成 | 同项目保留原票；安全范围先更新，旧程序继续、联合接回与下一票走通。跨项目反例登记在 U07。 | `final/retention.log`、`final/journey-mixed.log`、`final/journey-next.log` |
| A06 | 部分完成 | 非快进、脏文件、检出后状态变化均有拒绝依据；未找到同一计划里两个分别脏和未合并区域的完整前后文件与引用快照。 | [并发盘点回归](../../../../tests/test_update.py)、`final/journey-mixed.log`、`suite/junit.xml` |
| A07 | 实际完成 | 项目自有、用户定制及已删除配置受到保护，合并冲突与后置检查失败时未推广。 | `final/template-errors.log`、`final/experimental.log`、`cold/live-new.md` |
| A08 | 实际完成 | 工具升级可按基础设施依据前进，公共语义变化或运行凭据失效会拒绝，局部通过仍须核验固定版本。 | `r2/junit.xml`、`rule-history/commands.log`、[运行条件反例](../../../../tests/test_update.py) |
| A09 | 实际完成 | 单项目注入来源不可达、权限、安装、合并、检查、第二个区域引用锁故障；按原目标恢复，首个成功区域保持。跨项目恢复另见 U10。 | `final/faults.log`、`final/template-errors.log` |
| A10 | 部分完成 | 重复执行无变化，过期引用、定制文件和安装结果分别有核查；缺一次完整覆盖项目树、用户配置、安装路径及 Git 引用四者的只读前后比对。 | `final/legacy.log`、`final/experimental.log`、`release/idle-upgrade.log` |
| A11 | 实际完成 | 旧 Codex 会话跨真实升级继续，同一隔离项目的新会话检查技能、规范、模型配置与用户文件；首次 hook 经宿主信任。 | `cold/live-result.log`、`cold/live-old.md`、`cold/live-new.md`、`hosts/cold-report.md` |
| A12 | 实际完成 | 已验证 wheel、指定提交 Git 安装与 zipapp，旧模板与派发、门禁、接回有隔离旅程，发布提交另有平台 CI。 | `release/download-install.log`、`final/journey-next.log`、`release/ci-test-counts.txt` |
