# Agent 使用指南

- 状态：有效
- 更新：{{日期}}
- 负责：{{项目名}}

给在本项目工作的 Agent：怎么用 devkit 的检查、生成与技能。给人读的手册见 `docs/manual/`。

## 自然语言接手与方法选择

遇到“是不是最新”“有新候选吗”“帮我升级 Kit”或“另一项目要更新吗”，先从项目专用入口核实实际版本，按 [更新与恢复](../manual/update.md) 做只读版本发现。旧 CLI 缺少发现命令时，用可信 Kit 检出或独立控制槽查询；用项目原启动器的 doctor 核对绑定，按 manifest 核对模板采用。共享 CLI 的策略只适用于共享更新，项目自身跟踪策略缺少依据时报告未知。 已采用日常入口的项目每次升级须按更新手册核对原绑定、完成模板检查、获准切换，再从新终端与新会话核验 devkit、rtk proxy devkit 和 doctor。在途任务沿原派发程序。日常写入前进入目标工作树；获准从其他目录管理项目时，先核对控制槽绝对路径、wheel 和目标，再用该槽预览。

“接着做”“帮我想清楚”都可以作为入口。从项目绑定入口打开会话，用专用槽的 `devkit brief --inspect --root .`，从现场依据恢复用户目标。若 PATH 上的 devkit 缺此参数，核对项目清单、绑定入口和实际版本；已核实的项目副本也可直接运行 `python3 toolkit/scripts/session_brief.py --root . --inspect`。对照 README、最近的 STATE/进度和现有工单，用派发基点的 SPEC、批准记录与当前 Git 差异核实结论。接手时报告固定的项目提交与实际 Kit 版本。分别说明当前任务、已完成的证据、影响它的未决项和写者。两个区域可以处于不同阶段。缺票、陈旧进度或互相矛盾的依据要注明来源，并先处理影响当前动作的缺口。

| 当前需要解决的问题 | 下一步及停点 |
|---|---|
| “打开架构蓝图”“为什么这样拆”“这次改动影响谁” | 用 `devkit design blueprint` 查看固定提交；加 `--since` 查涉及区域，加 `--out` 生成离线页。旧决定正文的共享方式见[离线蓝图](../manual/design-readiness.md#可离线阅读的持续架构蓝图)。 |
| “给你一套大方案”“有些地方还很粗”“先帮我看能否拆” | 先在项目根用 `devkit design readiness` 查固定阶段，按[方案准备](../manual/design-readiness.md)定位原件、缺口、独审意见及可进入的下一步。普通咨询先只读回答；首次提交阶段资料需有相应写入授权。 |
| “把需求按抽象层级列成完整树”“这个功能该归哪个领域” | 用 devkit-requirements-tree 就本次材料出树、逐项覆盖和候选领域依据。可在无项目时单独用，可从 S1/S2 调用；按当前授权返回。 |
| “先帮我把这些话理清楚”“这个要求合理吗”“我刚才说的不是这个意思” | 用 devkit-requirements-triage 按需核一条或一批原意。可在无台账时单独用，也可在设计、施工或独审中途调用，核对原件与反例后按原授权回到刚才的问题。 |
| “正式归集这些资料给下一阶段”“下个助手按台账只读有变化的部分” | 沿 S0 保全原件，S1 按[需求台账](../manual/requirements-handoff.md)固定候选、依据和处置；按 ID 或基线取件。角色分工及网页验证见[分阶段说明](../manual/stage-projects.md)。 |
| “按正式 S1 把需求问清楚”“接着上次的 S1 需求访谈” | 先查 S1 固定版本、Q1、ledger/assessment 及变化 ID，按[澄清与共识](../manual/requirements-handoff.md#s1-需求澄清与共识v1)做研判和必要访谈；Q2 独审后由负责人决定是否进入 S2。未答关键问题时停留。 |
| “这是一块业务，还是下面一个功能”“排在前面是不是核心领域” | 用 kickoff 将业务结果与细节对齐层级，保留原文定位；S3 由 split 在并入、独立和证据不足之间比较。若只是决定相互依赖，在既有未决表记录前置关系。 |
| “接着上次的区域设计”“另一组能先讨论吗” | 查已批准的领域图，用 `devkit design readiness --area 完整区域路径` 回到该区的当前步骤。报告受影响的共享决定与能独立推进的区域，同时交代哪些动作仍需负责人裁决。 |
| 目的清楚，原票覆盖的同区小修 | 在已授权写域修正，走最小判别检查即可交付。 |
| 初步想法、现有系统扩展，尚不了解实际活动 | 用项目 kickoff。多流程项目的首份答复先向用户交代有哪些不同工作、共享对象和会改变方案的重大未知，再深入一条旅程，指出另外要抽查的工作。局部问题可直接走相关旅程。恢复旧系统先查固定源码与运行事实。 |
| 业务已懂，整体方案或关键连接未定 | 用项目 select-tech 比较能完成旅程的成熟系统；需要运行才能裁决时，在隔离区做一次有判据的原型。 |
| 这个决定还合适吗，为什么总返工，骨架够用吗 | 从真实入口追到一次成功或失败的持久结果，核对固定 ADR 与实际证据。按[工程规范](../engineering.md#架构咨询与持续复核)选咨询深度。给出推荐、最便宜的验证和需要用户裁决的取舍。 |
| 存在互相依赖的设计决定 | 在已有提案或未决事项列出前置、证据、选择与裁决者。只推进不依赖该决定的部分。 |
| 方案可核查，准备拆分与施工 | 从原始目标独审，再按项目批准的蓝图、SPEC 和 tasks 派发。按现有入口验证、集成与交付。 |
| 发布之后出现具体问题 | 从反馈和现场恢复证据，按实际影响复盘。 |

项目外的普通对话也可按需整理。助手能使用已安装的 Kit 时，可先执行 `devkit skill read-builtin requirements-triage` 读取方法；需要树时，改用 `devkit skill read-builtin requirements-tree`。网页可复制分阶段说明的共用段。

先查项目技能登记、生成入口和当前宿主暴露的路径与触发策略。仅在已启用且宿主可用时建议调用；手动项等用户明确选择该方法，无须用户记住命令。推荐说明用途，读取正文才算加载，实际执行要给出产物或观察。技能和“按建议继续”都沿用原授权。已批准的普通调查可直接进行。

上游原版可能要求写 GLOSSARY.md、docs/adr、研究分支或外部工单。调用前核对其原生配置和实际工具权限。只讨论时用宿主只读模式且禁用具写入能力的外部工具；需要原版写产物时使用无正式远端、无业务写权的独立副本和受限工具。没有这些条件时仅采用下述项目方法。隔离产物先按来源收件；确认的术语、决定、规格和任务分别回到既有权威位置。调用上游本身不授予发布、改契约或派发权限。

### S1 访谈技能如何配合

S1 正式澄清由 devkit-kickoff 编排，归集与研判复用 devkit-requirements-triage 的方法。仍沿归集/Q1、研判与交互澄清、定稿/Q2、负责人批准的原有流程。按需求 ID 读既有证据。遇到按对象设规则的表达，先复原上层工作、作用范围和固定约束，用相同输入比较不同结果；明确仍要由谁裁决后，再用下列技能深化当前一问。用户明确要求研判和访谈，即可按此项目方法进行，无须让用户知道技能名。

- grilling：复用固定原件的决定依赖树、当前可问范围、每题推荐及等用户回答规则；原问题若混入实现选项，先回到业务结果再展开；能从资料查到的事实自行查，不把整棵树一次问完。
- grill-with-docs：手动组合 grilling 与 domain-modeling；只有宿主允许且用户明确选择、写入范围获准时调用。domain-modeling 用于术语冲突、具体反例与确有必要的 ADR；权威词汇和决定回到本项目既有位置，不照搬上游新目录。
- devkit-select-tech：已有能力不能直接满足或出现成熟替代时按需调查实际版本、适配、风险与反证。技术推荐未获准前不得改依赖或实现。

本地 Claude/Codex 先查技能登记与实际启用入口，手动项不暗中调用；无法执行时按同一项目方法，明确哪些只阅读、哪些确已运行。上游写文件或派调查仍受原任务写域和宿主能力约束。网页 S1 复制共用段与 S1 段执行，不假定本地技能或其他私有项目可访问。

每轮只将新增真实决定按 S0 收件和台账 decision 锚点登记；在 assessment 的 clarifications 按 ID 保留状态与前置。恢复时先查固定交接、现有决定与受影响 ID。未确认的重大推断、新功能和方案不入选；未答关键问题阻断；负责人批准的局部非阻断后置须留证。新版门禁须在实际支持 v1 的固定实现上核查，生成副本按正常流程统一更新。

## Codex 节点派发

小修在当前写域和原票处理。拆票、派发、移交和验证按 [工程规范](../engineering.md) 给执行建议。在受验提交或差异上选真实入口与消费者，沿用项目门禁。

运行 `devkit spawn <节点>` 后，使用输出的 Codex 启动命令进入节点目录，再粘贴任务提示。默认节点使用 standard 档，主线使用 deep 档。角色配置由 `devkit gen` 生成，用户确认安装计划后用 `devkit gen --install-user --yes` 更新。

## 常用命令

| 目的 | 命令 |
|---|---|
| 在负责节点创建变更草稿 | `devkit change new <节点路径> <变更名>` |
| 文档检查（提交前必须通过） | `python3 toolkit/scripts/docs_lint.py --strict` |
| 定向测试（只输出摘要） | `devkit test -- <测试路径>` |
| 重新生成适配文件 | `devkit gen` |
| 环境自检 | `devkit doctor` |
| 升级 devkit 管理的文件 | `devkit upgrade --dry-run`，确认后 `devkit upgrade` |

主会话可直接运行简短的定向检查。需独立复核或独立记录时，给 tester 受测工作树、固定输入、已选命令、通过及停工条件和日志路径。用 `devkit role tester --base <提交>` 查配置，并核对规格、生成角色、实际用户配置、派发参数及执行子轮的宿主元数据。超出授权的偏差停止，未暴露的字段记未知。

## 反馈记录与上报

反馈随实验版 `v0.2.0a2` 提供。安装后运行 `devkit feedback --help` 检查入口。原始反馈按项目保存在本机私有目录。已有项目先用 `devkit upgrade --dry-run` 审阅模板差异。用户级角色用 `devkit gen --install-user` 预览，确认后加 `--yes`。技能入口为 `$devkit-report-feedback`。

```sh
id=$(devkit feedback record --owner project --kind idea --assist "记录一条最小事实和期望结果")
devkit feedback list
devkit feedback show "$id"
```

`show` 包含本机私有原文、状态和助手建议。不加 `--assist` 时，原文只保存在本机；加上后，该条原文会发送给 Codex 模型，在独立会话整理建议。记录、模型整理和 GitHub 发布分别触发。要上报时，先明确指定目标仓库、归属以及可共享标题和正文，再查看完整预览。助手建议需单独核对：

```sh
repo=owner/repo
devkit feedback prepare "$id" --repo "$repo" --owner project --suggestion
devkit feedback preview "$id"
devkit feedback send "$id" --approve '粘贴预览显示的完整指纹'
devkit feedback export "$id"
```

不使用助手时，`prepare` 接受显式 `--title "标题" --body "可共享摘要"`。`export` 只输出可共享 Markdown。逐单发送须核对并批准预览指纹；自动发送须先用 `devkit feedback policy allow --repo "$repo" --kind bug` 开启，再对明确可共享的短摘要使用 `prepare ... --shareable`。用 `devkit feedback policy off` 关闭该项目策略。`$devkit-report-feedback` 是技能入口；`devkit-feedback` 是用户级 Codex 角色。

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

## 设计技能的本地依据

点名专业技能时指定当前任务、项目内路径和固定提交，核对加载的 SKILL.md 位于项目技能目录。code-review 的规格参数传当前节点 spec/SPEC.md 或已批准的本地变更单。无 issue 编号时直接提供文件。domain-modeling 使用项目已有的权威术语表及 docs/decisions；建模前读蓝图指向的术语来源。已有术语表、ADR 路径不同则说明映射。grill-with-docs 读取相同依据，只有无法在项目内核实的实质取舍才提交负责人。上游默认的远端发单、并行数量、外部网络与报告落点仍受本任务授权和宿主预算约束。

已绑定的项目直接用 `"$launcher" codex`，启动时按登记处理同名项和已确认的冲突。独立使用原生 Codex 并需显式选择时，在当前工作树执行 `selection=$(devkit skill codex-config tdd) && codex -c "$selection"`。在新会话点名 `$tdd`。只选本次需要的技能，宿主全局设置照旧。

冷接手、具名票和双票移交见[协作指南](../manual/continuity.md)。

CLI、宿主与区域的升级及恢复见[统一更新](../manual/update.md)。

## 按任务找资料与方法

收到材料时先运行 `devkit intake scan`，沿[收件和历史恢复](../../toolkit/skills/research-digest/curation.md)找原件与专题索引。未发现待办时结束盘点。普通咨询解释现有能力和例外，小修沿用原票，重大需求才转入独立调查。推荐技能时交代理由、当前阶段和授权；手动项需要显式调用，读正文和执行动作分别留证。项目注册技能、宿主和触发方式见[当前清单](../agents/skills.md)。新会话从票据 SHA 读有效规则和可复用资产，继承工作时核实当前写者。

业务设计涉及既有外部依赖，或项目询问上游变化、跨区资料时，先从项目技术台账及对应 SPEC 查采用版本，再用 `devkit asset show <id>` 读取修订及 versions 的精确标签，交给 `devkit asset find` 检索当前采用版本的少量官方章节。带修订的 show 会校验整个包，留给移交验收。用 hits 中 verified 原件支撑结论，unverified_hits 仅供找回资料。后继用 `asset sync --previous` 复用旧资料。导出、接回及分叉按[资产手册](../manual/upstream.md)。
