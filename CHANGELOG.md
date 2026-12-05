# 更新说明

## [0.2.0a25] 开发候选

可从零散材料、多个版本或固定项目资料直接取得[需求分层树](toolkit/skills/requirements-tree/SKILL.md)，逐项回查出处、例外、缺口和候选领域依据。旧项目按[升级手册](docs/manual/update.md)预览采用技能，再由项目写者合入需要的手册段落；网页可更新[共用段](docs/manual/stage-projects.md)。

当系统临时目录使用路径别名时，`devkit asset receive` 可正常接收带索引的资产包。调用者提供的归档路径仍逐段检查符号链接。

## [0.2.0a24] 开发候选

项目讨论、区域设计和验收中都可以用自然语言临时整理需求。助手交回结论和原任务的下一步，沿现有批准处理纠偏；涉及新承诺的部分走原有变更或增量复核。旧项目按[升级与回退手册](docs/manual/update.md)预览采用技能和模板，网页项目可增补[五阶段共用说明](docs/manual/stage-projects.md)。

## [0.2.0a23] 开发候选

S1 现在会先还原要配置的业务、规则作用的对象和始终有效的约束，按同一事件比较实际结果。Q2 从原话复核，能退回将局部选择扩大为全局承诺的需求。模板按项目预览采用，网页项目单独更新 S1 说明；已派任务沿其固定版本。见[需求研判与访谈](docs/manual/requirements-handoff.md)、[网页项目说明](docs/manual/stage-projects.md)及[采用与回退](docs/manual/update.md)。

## [0.2.0a22]

S1 归集独审后可按需求 ID 研判、访谈、恢复上次决定。采用 v1 时，未答的关键问题阻止进入 S2；解决与局部后置须能回读负责人的决定。老项目可按需采用，新会话可从固定需求与变动关系接手。[澄清字段与查询](docs/manual/requirements-handoff.md) · [网页 S0–S4 项目说明](docs/manual/stage-projects.md) · [升级及回退](docs/manual/update.md)

## [0.2.0a21]

S0–S4 联合版沿用标准预发行编号，旧项目可从候选登记发现固定安装包。支持需求研判、功能树、职责与接口归属，以及获准区域的小包接手。已有项目可按[升级手册](docs/manual/update.md)预览、采用与恢复。

## 0.2.0a21.dev2 开发候选

完整流程可按需求回查研判、复用依据和替代关系，分别审核归集、取舍和功能体系。从同一固定设计导出有效功能树、失败时序与获准区域小包。旧项目按需启用。[使用与更新](docs/manual/requirements-handoff.md)

## 0.2.0a21.dev1 开发候选

S1 可选用带原件定位和处置的[结构化台账](docs/manual/requirements-handoff.md)，按 ID 或前版提交交给下一位 Agent。已有阶段记录沿原流程读取。网页验证使用[五份项目说明](docs/manual/stage-projects.md)。安装开发版使用独立槽，项目模板按更新预览采用。

## [0.2.0a20] 开发候选

项目可从固定 Git 版本导出离线全局蓝图，供人查看、供 Agent 定向读取。需求、领域边界、工程目录和交付证据沿原材料维护。已有项目可先在独立槽试用，再由项目负责人决定是否采用模板或切换绑定。[持续蓝图需求](docs/requirements/changes/add-living-blueprint/proposal.md) · [项目更新与恢复](docs/manual/update.md)

## [0.2.0a19]

大方案可按成员和区间核读。助手可区分业务领域、区内能力与施工节点；资料、全局设计、领域归属及区域设计逐步接受独立审核和负责人批准。收件支持单个文件、目录和 ZIP，遗漏或越权的方案可以退修改正。

已有项目可以在独立槽中核对版本、模板和阶段记录。在途任务保留原绑定，可按项目的更新回执恢复先前入口。[方案准备手册](docs/manual/design-readiness.md) · [固定制品及验收范围](docs/handoff/design-readiness/INDEX.md)

## [0.2.0a17]

WK-PROJECT-ENTRY-01 整体签收并接回 main。普通终端和新会话按工作树选择 devkit 入口；显式指定其他项目时，doctor 和资产查询使用目标绑定，跨工作树写入会在确认前停止。项目各自采用、升级与恢复，已派发任务沿原程序执行。签收产品为 `fc3b5bbef7b1ded087ec23073a5a3deac914bc15`，交付制品和安装步骤见[最终签收回执](docs/requirements/changes/fix-project-entry/tasks.md#最终签收)。签收 wheel SHA-256 为 `edfec8709774c21da9b0198c2d67f482b0b5d355583388ef4d794865ee7db519`，替代首份 a17 制品的 `1fe090d467b7ad05d8253bb32bdb87ae16481c5713c9f756a3ac25c68632e992`。正式远端发布仍按发布门禁单独处理。[安装与切换指南](docs/manual/update.md)

## [0.2.0a16]

WK-RELEASE-LIFECYCLE-01 已整体签收并接回 main，Q1、Q2 已关闭。共享 CLI 的 stable、fixed 与 experimental 来源策略只管理共享安装；项目启动器绑定、模板版本和项目跟踪策略归项目自身维护者及写者，缺少依据时报告未知。Kit 可查询当前程序、项目、正式发布、已验收候选与 main，并核对候选制品身份；本地快照和受限的远端查询会注明依据与限制。签收制品可下载核验，各项目按自身写权选择采用。正式 GitHub Release 仍待发布门禁及专项授权。固定制品和逐项验收见[a16 交付回执](docs/handoff/release-lifecycle/INDEX.md)。

获得采用批准后，采用者须核对固定 wheel，并在独立槽重装 CLI；CLI 重装不会自动修改项目模板或项目导航。项目自有 `AGENTS.md` 和 `docs/agents/guide.md` 导航由项目写者审阅后人工逐段采用，模板预览不代替批准。已有在途任务沿用派发时的程序、绑定、基点和写者，迁移前先核对写权。查询、切换与回退步骤见[更新手册](docs/manual/update.md)。

## [0.2.0a15]

0.2.0a15 已通过网页主审并合入 main。固定制品、对应摘要、安装验证和独立 NT 移交见[签收回执](docs/handoff/upstream-assets/publication.md)。

WK-UPSTREAM-01 的修补候选已通过主审。可在独立项目接收、查询和维护固定版本官方原件及索引；原件或索引不完整时查询会报告缺口。当前发布状态以版本登记及 GitHub Release 回读为准。

签收产品为 `f983de6a878170c3567a948bd0716c7cca058242`，wheel SHA-256 为 `ba301a57ffc54068c45df21368e128f3e815be410eb81334fe9e0c38304f83ed`。使用此前同版本号的项目，核验新 wheel 后安装到独立槽，预览所需模板差异并保留旧槽。原 NT 移交包可继续使用。

## 0.2.0a14 持续架构参谋

- 重大决定可从日常语言进入独立咨询，在现有 ADR 记录实验范围及反例。
- 设计支持可选的关键测试文件，骨架、联合候选和交付复跑相同约束。
- 新旅程推翻旧假设时，可沿原工单追溯证据、处理受影响票并形成后继决定。

## 0.2.0a13 独立审核候选

- 普通项目 Codex 启动会按登记选择同名技能，并采用已确认的项目级冲突路径。
- 多流程设计先核全局能力、共享约束及重大未知，再选代表旅程并抽查其覆盖不到的工作。
- 旧项目可通过升级预览核对需要按段合入的导航，保留自有入口和规则。

## 0.2.0a12

- 接手简报列出现场依据及项目技能登记；重大方案从真实活动和专业证据开始比较，在原设计记录中裁决。
- Codex 会话配置支持精确屏蔽异名冲突路径；项目默认将完整领域建模原版改为手动。

## a5 交付时的发布状态

当时可下载的实验版为 GitHub 预发布 `v0.2.0a5`；最新稳定版为 `v0.1.0`。a5 接续 a4，施工线为 `feat/wk-design-01`。普通 Git 标签 `v0.2.0a3` 指向另一工程线提交 `7f366e3`，不是本版祖先，也没有对应发布；`v0.2.0a3+design.1` 和 `.2` 是本工程线的中间标签，同样没有 GitHub 发布或制品。它们均不是用户安装版本；历史用户说明按实际发布版本保留。

远端注释标签 `v0.2.0a8` 解引用到产品提交 `57a629229522e2c62168f5f7229425c1d0b8b0a7`；[草稿 PR #3](https://github.com/zhimiyouwu33/workflow-kit/pull/3) 的[产品 CI](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46073208997) 因账户付款或支出上限未启动，五个 job 均为 0 step（check-run `140754793454`）。a8 当前不是 GitHub Release 或可下载版本，故 CI 未形成产品测试结论。

## 0.2.0a11 项目资料目录

新项目在 `docs/research/raw/` 接收 ZIP、文件和整个目录，可按来源号在 `extracted/` 找回整理用副本，从 `notes/` 的专题索引查阅获准分享的摘要。已接入的项目用专用 CLI 局部升级即可补齐目录。已登记的投递位置继续优先。见[资料手册](docs/manual/curation.md)与[项目更新](docs/manual/update.md)。

## 0.2.0a10 本地候选

项目可在专用槽安装固定 wheel，用自有短入口检查、更新和启动 Codex。普通更新拒绝隐式降级，局部模板支持按回执恢复。总包和区域同步核对写权并为在途任务保留旧程序。受信任的 Codex 项目可以采用自己的角色；Doctor 报告宿主实际发现的角色与技能。历史 a2 仍须通过选对项目入口避免误用。

产品和采用命令见[维修验收](docs/requirements/changes/fix-update-compat/acceptance.md)。本候选仅在本机固定并做定向验收，完整套件及发布门禁待验。

## 未发布

- 共享上游文档资产在接收与续维护时会核对索引文档清单、行、标题和类别；查询仅将核验过固定原件的命中列为可引用依据，并区分缺失或被改的原件。修补仍为 0.2.0a15，已安装项目应按修补 wheel 摘要使用独立程序槽和对应启动器。NT 首版及后继资产经核对可直接沿用。 <!-- fix-upstream-index@4bb5bae1ccc40a9a4c722408484497b80e0d2f94 -->

- 项目可按固定上游提交同步官方文档、示例和接口索引，并在本地按采用版本查到原件小节；共享资产支持校验、分叉保全、后继接回和版本比较，项目采用仍由原票记录。 <!-- upstream-assets@86b58d3d51572a38891f66ccdd85514508d7e510 -->

- 工作流小修与按需复盘：精简已授权普通任务的入口，复用本地反馈定位证据。本地候选全量验证通过。 <!-- wk-workflow-evolution-01@62cb555955eb130809f10116e4f04f116453756a -->

- 拆票后，Kit 会按实际依赖和写域推荐连续施工、换人、专业调查或独立审核。负责人可在同一区域接续多项工作；换人时从已有工单、固定提交和验证记录恢复。小修可直接运行相关检查。[日常协作](docs/manual/continuity.md) <!-- change-execution-guidance@a269f1b2932d46fe9867d34622be1df1f0d1a05c -->

- 在新拆分区域整理资料时，用户可直接给路径，也可把资料放入本区投递位置。已获准的 Agent 使用项目安装的 CLI 保全原件，并通过区域和专题索引发布摘要。修复了 Codex 给节点目录挂载空只读 .git 时误拒绝发布的问题；真实嵌套 Git 项目继续受保护。更新 CLI 并预览模板升级可取得新指引。 <!-- regional-intake-host@8c519885bd9480ee0599ad478f389cd217ced9ae -->

- 使用 `devkit test` 显式筛选没有命中时会报告未命中。Python 项目启用 pytest-testmon 时，可用指定消费者路径配合 `--testmon-noselect` 复验模板、配置和跨进程影响。已有项目先升级隔离 CLI，再预览并应用模板更新，以取得相同的脚本、角色和指引。[测试用法](docs/manual/how-to.md) <!-- change-execution-selection@57a629229522e2c62168f5f7229425c1d0b8b0a7 -->

- Python 3.12 与 3.14 下 intake verify 的命令帮助保持一致，收件按指定路径及当前写权处理。此候选需分别更新 CLI 和项目模板；模板变更先用 devkit upgrade --dry-run 审阅。定向验收、JUnit 和测试会话实际角色见[收件验收记录](docs/requirements/changes/add-curation/acceptance.md)；按实际子任务开始事件与测试命令复核，旧全量测试由 Luna/high 启动；原报告误读了随子会话复制的 Astra/high 父历史。正式发布仍待负责人确认。 <!-- fix-intake-cli-help@8bfcf59eba4aba33ffbe3429ff24f2117e9c8669 -->

- 项目和区域可用 devkit intake scan、receive、classify、publish、resume 从私有原件生成专题索引。重大恢复现在分别固定需求独审、所有者决定和设计批准。a5 起的累计变化还包括共享 CLI 使用边界和按来源、版本逐项接手的收尾证据。隔离更新 CLI 和项目模板后可用，已有在途票按原基点处理；候选工件和实际未验证范围见 docs/handoff/curation.md。 <!-- doc-curation@e936a009ac0da72c261d47530ecbdcae43664cd0 -->

## [0.2.0a6] - 2026-11-27

这是开发线的 Git 标签候选，不是 GitHub 发布或可下载版本。普通下载仍为 GitHub 预发布 `v0.2.0a5`，稳定版仍为 `v0.1.0`。标签提交包含交接说明；随候选验证的 wheel 基于产品提交 `e936a009ac0da72c261d47530ecbdcae43664cd0`，不包含标签提交上的交接文档。

项目和区域现在可用 `devkit intake scan` 盘点私有投递，用 `devkit intake receive` 保全原件，再用 `devkit intake classify`、`publish`、`resume` 组织和续办摘要。重大历史恢复分别固定需求独审、所有者决定和设计批准；按内容追溯来源与版本，并保留未确认资料。完整操作见[收件与恢复手册](docs/manual/curation.md)。

现有项目须先在隔离环境取得并安装获准的候选 CLI，再运行 `devkit upgrade --dry-run` 审阅项目模板差异；CLI 安装不会自动修改项目模板。在途票继续按派发时的基点执行。此标签没有 GitHub 制品，不能按普通下载命令安装。

Linux 独立验证通过全量 541 项、R2 发布专项 12 项和修订定向 32 项；均为零失败、错误或跳过。真实 a5 带两张在途票升级、联合接回与前进回退也已验证。共享 CLI 自动保护、NLY 与外部业务项目、Claude 冷接手及独审、远端 CI 和正式发布仍未验证或未执行；证据和限制见[候选交接](docs/handoff/curation.md)。

## [0.2.0a5] - 2026-11-27

a5 在 a4 的票据恢复与区域接回基础上加入统一升级、同区域有界双票，以及按当前宿主选择施工与审核角色。

- 双票接回后，清理会释放 Kit 创建且身份未变的空目录，保留用户目录与文件，方便同区继续派发普通票。普通节点通过正式集成并验证后可清理工作树。更新 CLI 和项目模板可获得这项修复。 <!-- followup-worktree-cleanup@0e31196bd8149bba0e56e222b587e826883a0167 -->

- 角色、能力档位、思考深度、预算及预授权同档替代由 agents.toml 管理。发布入口补全 a2 到 a4 的累计说明，并区分安装与施工线路。 <!-- followup-roles@6c22ea91327d6fe9d0d39b1bdb3755a462487de8 -->

- 新会话按固定工单只读接手。具名票支持显式停工移交，同区两票在独立分支和工作树施工，接回须核实写权并通过父旅程。 <!-- followup-continuity@11fca1008adc648dfbe667891071e8ea62ae46e6 -->

- `devkit update` 保存用户选择的来源，对照实际提交和制品更新 uv 安装与项目。遇到在途任务或人工合并时说明延期范围，日志支持重试及模板、CLI 恢复。 <!-- followup-update@1d3185e38c6fe69af29ff550cfa83bc6b13773a9 -->

### 安装或升级

需要 Python 3.12 或以上、uv 及私有仓库访问权限。有在途任务时，先按[统一更新指南](https://github.com/zhimiyouwu33/workflow-kit/blob/v0.2.0a5/docs/manual/update.md)从独立控制环境预览。首次安装或没有在途任务时，可执行：

```sh
download_dir=$(mktemp -d) &&
  gh release download v0.2.0a5 --repo github.com/zhimiyouwu33/workflow-kit --dir "$download_dir" &&
  (cd "$download_dir" && shasum -a 256 -c SHA256SUMS) &&
  uv tool install --reinstall "$download_dir/devkit-0.2.0a5-py3-none-any.whl" &&
  devkit --version
```

已有项目可先用 `devkit upgrade --dry-run` 查看模板差异。使用统一更新时，首次选择稳定版、实验分支或固定来源，后续沿用该选择。需要延期时按提示保留旧任务，错误恢复按日志固定目标重试。

### 验证范围

功能候选 `ec72adf` 在 Linux 上通过全量 532 项及 R2 专项 12 项。Codex 已实跑在途升级、冷接手及同档替代。Claude 端本轮受周额度限制，真实业务项目试点仍待验证。

## [0.2.0a4] - 2026-11-27

本实验版包含区域派发与成果接回修复。在隔离候选 `778030fda2640ce656b59da215a3073f07323017` 上，Kit 全量回归 509 项通过，定向验收 12 项通过。验收使用合成项目，不代表真实宿主或业务项目已验证。

从 `v0.2.0a2` 基线累积的设计线增量包括工程规范与区域写域的双轴审核、七项专业技能、项目设计和联合候选流程；中间标签分别记录了施工进展，不改变用户发布版本序列。项目级详细验收和范围见[WK-DESIGN-01 记录](docs/requirements/changes/add-design/tasks.md)。

### 本地设计与施工能力

可独立调用固定版本的七个专业技能。新拆分通过设计复核、负责人批准和运行基线后派发；存量项目在副本预览升级并保留既有写域。跨区用例可固定到联合候选执行。遇到 Codex 同名技能时，`devkit skill codex-config` 能为单次会话选定项目副本。见[操作指南](docs/manual/how-to.md#从总蓝图到联合候选)。

### 按唯一票据派发和接手

- 新会话与复用工作区会显示获派票号、权威工单、固定基点、写域、实际前置成果及验收范围。工单依据变化、前置文件缺失或工作树没有有效派发记录时，流程要求停止并重新核对。 <!-- r2-delivery@778030fda2640ce656b59da215a3073f07323017 -->

### 局部规格与私有实现迭代

跨入口行为承诺须经过公共边界审核，不能只凭区域确认写入有效规格。已声明的私有实现可依据真实前后源码和指定测试逐轮定点审核，再按正常候选流程接回；既有公共批准不因无关区域变化而重做。旧项目中的自由文字增量在首次复验时需根据历史原文补记边界审核。

### 依赖声明错误

漏写依赖列表标记会报告文件和行号，检查、派发和回退会拒绝错误声明；合法旧格式及无依赖项目继续工作。

### 双区成果结算

本次用两个区域各自提交的新源码复验了父票结算。缺任一必要成果，或共同旅程未通过，父票都无法结算。后续施工工作树会核实实际可读的前置文件。

### 下载、升级和源码复验

将[本版的四个附件](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.2.0a4)下载到同一目录，然后校验并安装 wheel。

```sh
shasum -a 256 -c SHA256SUMS
uv tool install --reinstall ./devkit-0.2.0a4-py3-none-any.whl
```

升级已有项目的 CLI 后，进入项目先运行 `devkit upgrade --dry-run` 审阅模板差异，再按需应用项目模板。也可检出对应源码标签运行 `uv sync --frozen` 和 `bash scripts/check-delivery.sh`，复验合成流程。[快速开始](https://github.com/zhimiyouwu33/workflow-kit/blob/v0.2.0a4/docs/manual/quickstart.md)

## [0.2.0a2] - 2026-11-26

这是从稳定版 `v0.1.0` 起的 Codex 实验版，包含独立反馈助手。Kit 本身和测试夹具通过验收，453 项测试通过。NLY 实际项目尚未验收，先按手册中的隔离试点操作单执行并记录结果。

### 新功能

- 新增 `devkit feedback`：原始反馈按项目保存在本机私有目录，可由独立 Codex 会话整理为草稿，并查看或导出可共享摘要。上报前需明确目标仓库、归属和共享字段，逐单核对预览指纹并批准发送。自动发送仅适用于已开启匹配项目策略且显式标记 `--shareable` 的短摘要。已有项目更新 CLI 后，先预览模板升级，再用 `$devkit-report-feedback` 触发反馈技能，并按需注册 `devkit-feedback` 角色。私库实测已创建并关闭测试 Issue，重复提交及中断恢复均回到同一条记录。[Issue #1](https://github.com/zhimiyouwu33/workflow-kit/issues/1)。 <!-- feedback-intake@96e6f19b87ea7f14f84b568292a3be9615ba94db -->

### 旧项目接入修复

在副本首次运行 `devkit adopt` 时，新安装的 Kit Git 钩子现在具备执行权限。已有钩子的内容与权限保持原样。用旧版接入过的项目可用 `git config --get core.hooksPath` 和 `ls -l githooks` 核对实际生效的钩子，审阅脚本后再决定是否启用。

### NLY 验证入口

本版附有 [NLY 隔离试点操作单](https://github.com/zhimiyouwu33/workflow-kit/blob/v0.2.0a2/docs/manual/how-to.md#nly-隔离试点操作单)，用于在固定版本的副本中验证既有项目接管流程。实际 NLY 验收结果需按操作单执行后另行记录。

### 下载、升级与回退

从 [GitHub v0.2.0a2 实验版页面](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.2.0a2)下载四个附件，在新目录核验 `SHA256SUMS` 后安装。详细命令见对应版本的[快速开始](https://github.com/zhimiyouwu33/workflow-kit/blob/v0.2.0a2/docs/manual/quickstart.md)；Python 需为 3.12 或更高版本。CLI 升级不会自动修改已有项目模板，先运行 `devkit upgrade --dry-run` 审阅，再决定是否应用。退回稳定版时重新安装 `v0.1.0` 制品；已应用的模板文件按项目自身 Git 记录审阅和恢复。其他操作见[操作指南](https://github.com/zhimiyouwu33/workflow-kit/blob/v0.2.0a2/docs/manual/how-to.md)。

## [0.2.0a1] - 2026-11-26

这是从稳定版 `v0.1.0` 起的实验版，适用于希望试用 Codex 协作流程和以下新增能力的维护者。稳定版仍为 `v0.1.0`；本版本已在 Kit 自身及测试夹具上验收，不代表其他项目的接入或生产流程已经验收。

### 新功能

- Codex 可按角色配置模型与思考深度：节点施工、主线、测试、文档维护和评审分别使用项目配置的档位。升级 CLI 后，先预览并更新项目模板，再安装生成的角色配置。 <!-- configure-codex-dispatch@a9436e402f3838c4c1f769acf2be2d7b7a2c1103 -->

- 新增 `devkit change new <节点路径> <变更名>`，按指定节点的模板创建变更草稿；支持嵌套节点和定制模板，遇到重名会保留原文件并报错。 <!-- add-change-command@732d5f481956453e52a40839dad3d00de1029c4f -->

- 新增专职绘图助手，可从已固定的代码与设计输入生成可离线浏览的派发流程 HTML，也可维护并渲染 Mermaid 图。Kit 自身的派发图试点已验收；其他项目需先确认图源、工具版本和适用范围。 <!-- add-diagrammer@8293daaffef4c8e779df016c1818397df62689dd -->

### 改进与修复

- 发布验收现在会核对测试确实执行并通过，重试接入时保留项目身份、文件归属和待处理建议，节点派发按实际使用的拆分树版本检查入口；拒绝或缺少通过用例时不会标记为已验证。 <!-- fix-workflow@34bd37db4b542168c368a74f241bf0a57fa0bab4 -->

- 已有 Git 项目可以在独立目录接管，保留旧入口，给旧源码分配负责人，并在接回、发布与回退时实跑批准的业务流程。升级实验线 CLI 后可用 `devkit brownfield start`；接管副本需要登记蓝图、路径与验收用例。 <!-- add-brownfield@34bd37db4b542168c368a74f241bf0a57fa0bab4 -->

- 现在可以让文档助手整理修复与新增功能，按固定提交生成发布说明。已有项目先更新 CLI，再预览模板升级并同步给 Codex 的角色。 <!-- add-release-notes@e44100d0fe260090b150cfbbd723e7cbf01416fb -->

- 文档目录收到未登记附件时，Codex 可以继续读取诊断并修复。文档员可按内容归档 ZIP，重复收件复用原件。已有项目先预览模板更新，再同步角色。 <!-- fix-document-intake@84d42c45997000e26f57bd5417247c060ea9ffbd -->

### 安装、升级与回退

从 [GitHub 实验版页面](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.2.0a1)下载四个附件，在新目录校验 `SHA256SUMS` 后安装对应轮子；具体命令见[快速开始](https://github.com/zhimiyouwu33/workflow-kit/blob/v0.2.0a1/docs/manual/quickstart.md)。使用 Python 3.12 或更高版本可直接运行 `python3 devkit.pyz --help`。此候选包版本为 `0.2.0a1`。

升级 CLI 不会自动改动已有项目模板。先运行 `devkit upgrade --dry-run` 审阅差异，再决定是否应用；配置角色时也先预览模板更新。需要退回稳定版时，重新安装 `v0.1.0` 对应制品。已应用的项目模板改动按项目自己的 Git 记录审阅和恢复；发布、业务回退和绘图成果回退仍按各自的批准流程处理，见[操作指南](https://github.com/zhimiyouwu33/workflow-kit/blob/v0.2.0a1/docs/manual/how-to.md)。

本实验版面向 Python 3.12 及以上的 devkit 安装环境，并包含 Python 与 Node 项目模板；Node 模板另需 Node.js 24 及以上。绘图 HTML/图源流程仅在 Kit 自身试点中验收，其他仓库、JBL/NLY 场景及生产运行不在本次验收范围内。

## [0.1.0]

首个正式版本提供新项目创建、既有项目接入、升级预览及自检。安装步骤见[快速开始](docs/manual/quickstart.md)。
