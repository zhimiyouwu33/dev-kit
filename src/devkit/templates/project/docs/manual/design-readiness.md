# 从一包资料开始设计

- 状态：有效
- 更新：2026-12-01
- 负责：总包

把资料路径给助手，告诉它“先整理到我能判断要不要拆分，每一步给我看审核结果”。助手先登记资料和当前授权；你可以在任何停点要求补材料、请第二位助手独审或暂停。查进度用 `devkit design readiness`；查一个领域用 `devkit design readiness --area domains/billing`。

## 可离线阅读的持续架构蓝图

想知道“现在有哪些能力、为什么这样拆、改一条需求谁要重审”，在项目绑定的 CLI 运行下列命令。默认以当前 Git 提交为依据；未提交草案可用已有 readiness 入口另查。人打开导出的 `index.html`，Agent 读取同目录的 `blueprint.json`。无 `--out` 时终端直接输出相同的 JSON。

```sh
devkit design blueprint --root . --out ../blueprint-first
devkit design blueprint --root . --revision HEAD --since <上一提交> --out ../blueprint-next
devkit design blueprint --root . --revision HEAD --since <上一提交> --out ../blueprint-next --check
```

首页展示当前停点、能力和主要责任区。S0–S4 从已有阶段记录核对原件、需求覆盖、全局、领域与各区规格、独审和负责人决定。S5 展示已确认拆分树、节点写域、布局声明的公共写域、目标目录与本机独立工作树，S6 展示可核实的施工提交和交接。一个在用分支可以没有具名工单；此时只列 Git 观察。S7 对照布局和实际提交，S8 列候选测试回执及相关验收文档，S9 核对本地发布标签、锁文件和受验提交。远端发布回读与负责人签收须查原审批流程。

已有 Markdown 继续作为决定或审核的正文。在阶段的 `inputs` 引用对应文件。确认某份设计正文可向目标读者共享后，在导出命令追加 `--include-doc docs/architecture/ownership.md`。可以重复此选项。导出器只接受来自 S2 以后公开设计目录的已引用 Markdown 或 Mermaid；S0/S1 原件和收件材料留在原处。选入的简单 Mermaid 有向边及顺序消息可按参与方、标签与方向阅读，完整图源可展开。复杂分组、分支或其他不支持的语法直接显示原文。离线读者可以直接查看正文，其他引用给出 Git 路径和文件对象号，凭固定提交复核。阶段摘要字段应写可共享的设计结论，私有引文留在原件。若本机无法核实私有收件清单，可导出摘要；嵌入正文须先恢复原件与清单。

新的项目可直接在既有阶段 TOML 中填下表。旧记录保留已有层级与判据，未结构化的内容仍可通过明确选入的正文阅读。未给出父级时只呈现已登记的项目。路径名中的斜杠不能证明业务包含关系。

| 在哪里补 | 字段与关联 |
|---|---|
| S0 | 顶层 `missing` 为可共享的缺件说明列表；查齐后写 `[]`。 |
| S1 澄清 | 新版在已有 S1 增加 `clarification_policy = "v1"`，使用 ledger 与 assessment 的按 ID 澄清记录；实际字段及校验以接回版本为准。未答关键裁决阻断。 |
| S1 | 每个 `[[capabilities]]` 填唯一 `id`、可读 `title`、`requirements`。可用 `parent` 引用上级能力。能力引用须覆盖已有需求，程序检查缺项、无效引用和环。 |
| S2 | 顶层 `components` 列实际组件；`[[relationships]]` 的 `source`、`target` 引用其标识，并用 `contract` 说明传递什么。布局中的架构图和运行流沿用原件。 |
| S3 逻辑领域 | 同一份 S3 可增加 `[[domains]]`，填唯一 `id`、`title`、`areas` 和可选的 `parent`、`shared`、`requirements`、`depends_on` 与取舍字段。一域可映射多个工程区或 `areas=[]`；多个域可共用一区。引用公共责任时在原 `[[shared]]` 补唯一 `id`。未填逻辑树时仅显示既有工程范围。 |
| S3 工程区 | 在既有 `[[areas]]` 按需补 `parent`、`depends_on`、`reason`、`alternative`、`reconsider_if` 与 `decision_ref`。最后一项引用本阶段 inputs 中的正文或 ADR。共享契约和参与者沿用原 `[[shared]]`。 |
| S4 | 继续用本区的 `s4.toml`、其 `inputs` 与 SPEC，记录本区范围、验收、失败和未决问题的实际裁决。只展示与本区门禁相符的批准结果。新增未登记区域或放错区域的记录单列待处置。 |

例如本轮决定把历史查询并入订单区，在该区的 `[[areas]]` 中可填 `reason = "查询只读订单快照"`、`alternative = "独立查询区"`、`reconsider_if = "出现独立策略维护者和跨业务消费者"`。此判断随同一份阶段记录进入原独审。

比较结果的 `delta.areas` 列直接涉及的区域、依赖传播及无法定位的公共变化。它比较两版需求覆盖、归属、共享参与者和区域输入。首个失效阶段与单区门禁仍以 readiness 当次回读为准。重新导出到新目录可保留上一快照，重复相同导出或加 `--check` 可以逐字节核对两件产物。Git 对象固定，但私有收件可用性、派发分支、本机候选回执和标签取决于核对现场；换一台机器，历史记录与能复验的状态可能不同。

## 怎样知道走到了哪一步

| 当前阶段 | 助手交给你什么 | 独立审核要回答什么 |
|---|---|---|
| S0 资料接收 | 固定来源、成员清单、缺件和可读情况 | 用户给的原件是否齐全？哪一份只收到、还没看？ |
| S1 方案准备 | 归集台账、专业研判、澄清和真实裁决、功能树草案、待决与影响 | Q1 核覆盖与归集；Q2 核合理性、共识、阻断及裁决证据；是否具备进入 S2 的条件？ |
| S2 全局设计 | 目标、边界、用户旅程、失败路径、全局或局部未决项 | 一次真实操作失败后谁拥有状态、怎么核实结果？ |
| S3 领域划分 | 需求归属、领域边界、主责、共享契约、哪些已有细节 | 是否重复写同一状态？是否值得拆？单区也能通过。 |
| S4 区域设计 | 选定区域的范围、接口、验收、失败处理与当地裁决 | 该区域可否凭自己的小包继续，共享承诺是否一致？ |
| S5 施工准备 | 已有 design inspect、独审、approve、verify 与 spawn | 固定设计、骨架与写入责任是否允许派发？ |
| S6–S9 施工、集成、验收、发布 | 已有节点 SPEC 和交接、集成检查、固定候选、签收及发布回执 | 每一阶段沿用对应责任人和证据，以实际执行结果放行。 |

负责人批准本阶段的结果后，只开放紧接的一步。用户说“继续讨论”“再找个人审”“暂缓”时，助手记录这个选择并停留。独审返修或缺证时先说明具体原因，修改后重新送审。区域内部的决定归区域，公共契约的变化由相关方回到对应阶段核对。

正式派发还会对照 S5 审核所依据的区域设计。譬如订单区从“退货即退款”改成“审核后退款”，这一版订单规则须重新进入施工审核，才能派发新工作。另一已获批且依据仍一致的区域可以继续。

### S1 先发现并确认需求

采用新版澄清流程的项目，沿[逐项交接需求](requirements-handoff.md#s1-需求澄清与共识v1)在既有 S1 完成归集 → Q1 独审 → 专业研判与交互澄清（可反复）→ 定稿 → Q2 独审 → 负责人批准。独立 Q1/Q2 仍登记在 S1 的原有审核机制中，不另设阶段；S2 的 Q3 保持不变。

已明确且有充分有效证据的需求不强制问答。实质待决、未获确认的新建议或推断先保留；负责人明确认可的非阻断细节可后置到已注明的阶段和范围。未回答的关键问题、虚构决定、全局阻断和缺证不得放行，台账零入选不例外。

谈话新增决定经原 S0 来源和台账 decision 锚点登记。固定输入改变时依 readiness 实际输出刷新失效的审核和批准，定向复核变化及依赖而非重做历史。独立 Q1/Q2 都通过也不代替负责人批准，选择继续讨论不等于批准进入 S2。旧格式兼容与新版字段以接回后的固定实现为准。

### 谁对一项需求负责

先画业务责任和能力，再决定代码、部署、工单及实际工作区。领域里的一个查询即使写了很多页，也可能只是读取同一组业务证据的能力。独立边界应有实际业务规则、词义、权威状态或变化原因支撑；必要时把“独立”“并入上级”“证据不足”并列给负责人讨论。多个逻辑领域可共用一个节点，同一领域也可用多个模块实现。

S3 的 `areas` 只列本次选定、可交接的责任范围。对总包拥有的公共承诺，可用可重复的 `[[shared]]` 记录主责及参与方，例子如下。需求可影响多个领域，每项只登记一次主责；逻辑包含、跨域依赖与物理目录的关系记录在 `inputs` 引用的正文。只有总包工作时，可以显式采用 `areas=[]` 并停在无需派发的结论。

```toml
[[shared]]
owner = "总包"
requirements = ["R2"]
contract = "请求标识跨入口保持一致，遇到身份冲突由总包裁决"
participants = ["目录", "订单", "查询入口"]
```

采用结构化需求时，从[需求台账](requirements-handoff.md)进入 S1 的固定索引和单项证据。网页版分段试验可用[五个独立项目的说明](stage-projects.md)。

## 长文件和压缩包

在项目根目录用项目绑定的 devkit 接收资料。若只要求盘点，助手在盘点后给出成员、已读和待确认范围。私有原件留在资料所属区域，公开摘要遵循原有共享范围。

```sh
devkit intake --root . receive /资料/方案包.zip
devkit intake --root . read 来源号
devkit intake --root . read 来源号 --member 方案.md --offset 0 --limit 8192
```

后续读取使用输出里的 `next_offset`，对照成员、来源号与范围。遇到二进制、缺少附件、不可读页或互相矛盾的版本，记录具体位置、影响及负责裁决的人。需要转换文档时按原件核对转换后的页段。只有已经实际读过的区间才能记入覆盖记录。程序可检查范围；对内容的结论由独审回读。

## 记录、恢复与批准

总包在项目采用此流程时，将首个 `docs/architecture/readiness/s0.toml` 随实际资料索引提交。S0 至 S3 在同目录，S4 按 `areas/<完整区域名>/s4.toml` 隔离。普通小修可沿原票处理。用新的工作会话查询 `devkit brief --inspect --root .`，再用 readiness 确认固定输入、当前停点与下一动作。

首次落档时，由助手在项目的 `docs/INDEX.md` 登记 `docs/architecture/readiness/` 整个目录，后续单个阶段随该目录纳入索引。审核正文若另建目录，也要按项目约定登记。独立安装的项目保留其提交钩子。

阶段文件说明作者、实际输入和产物。独审先固定送审提交及指纹，核原文、失败反例和影响，另交独立证据与本阶段的审核记录（如 `s0-review.toml`）。负责人决定后，由负责记录的助手以新的提交保存本阶段的决定记录（如 `s0-decision.toml`），引用审核提交与真实决定出处。用户在会话里表达决定即可。名字属于项目责任记录，真实身份和授权沿用项目的访问控制与审核程序。

每次交接给出本步完成事项、固定成果位置、未解决问题及其影响、独审结论、一个推荐动作、合适的助手，以及是否正等确认。S1 交接附稳定需求 ID、问题依赖、实际裁决证据入口与变化范围；新会话先定位未决和失效依据，不把历史全文重新载入。批准前可以继续在本阶段纠正。修改受审材料后重新查状态，以输出指向的最早失效阶段为准。

## 给接手助手的登记示例

以下是同一例子的五个文件，各自只在上一步获准后建立。所有 `inputs` 引用须在该项目实际存在。示例中的需求是“货品退出目录后，历史订单仍能查到商品名”。负责人可以把整个项目先按一个区域设计。

```toml
# s0.toml
author = "总包"
inputs = ["docs/requirements/brief.md"]
[[sources]]
id = "brief"
path = "docs/requirements/brief.md"
# 私有投递用 intake = "实际来源号" 代替 path。
```

```toml
# s1.toml
author = "总包"
inputs = ["docs/requirements/candidates.md"]
requirements = ["R1"]
[[coverage]]
source = "brief"
member = "docs/requirements/brief.md"
ranges = [[0, 140]]
finding = "末段要求退市商品继续在历史订单上保留名称。"
requirements = ["R1"]
```

这里假设原件恰好 140 字节。登记真实的半开区间，右端表示下一未读字节。部分读取时还须写 `reason` 与 `effect`。仅与当前范围无关且经审查可延期的缺口标 `defer`，会改变本阶段判断的缺口标 `block` 并补证。候选文档逐项列出 R1 的原文位置、解释、冲突和待确认事项。

```toml
# s2.toml
author = "总包"
inputs = ["docs/architecture/00-overview.md"]
goal = "下单时保存当时的商品名称"
boundaries = "目录拥有当前名称，订单拥有购买时的名称"
journey = "用户选品、下单、日后打开订单"
failure = "目录条目删除后仍可显示历史名称"
# 如有未决项，逐项增加 [[questions]]，填 question、owner、scope、blocking。
```

```toml
# s3.toml
author = "总包"
inputs = ["docs/architecture/ownership.md"]
[[areas]]
id = "domains/orders"
requirements = ["R1"]
ownership = "订单负责保存与显示历史行项目"
contract = "从目录接收下单时名称，向历史查询返回该值"
maturity = "outline"
```

```toml
# areas/domains/orders/s4.toml
author = "订单区负责人"
inputs = ["modules/domains/orders/spec/SPEC.md"]
area = "domains/orders"
scope = "持久化订单名称快照并支持历史查询"
contract = "调用方提交已确认的目录名称和订单标识"
acceptance = "退出目录后重启再查仍显示当时名称"
failure = "缺少名称时拒绝创建并保留既有订单"
```

在 S4 对 S2 登记到本区的每个阻断问题增加 `[[resolutions]]`，逐条引用原问题与实际裁决。缺少公共决定或影响范围不明时先回到总包。

每阶段共用同一组审核和决定字段。先运行 readiness，将输出的完整 revision 和 fingerprint 给独立审核者。以下路径以 S0 为例，审核正文说明抽查位置、反例、未证范围与结论；审核人和产物作者有各自的责任身份。

```toml
# s0-review.toml
revision = "实际送审提交的完整 SHA"
fingerprint = "readiness 输出的完整指纹"
reviewer = "独立审核者"
result = "pass"
evidence = ["docs/architecture/reviews/intake.md"]
```

```toml
# s0-decision.toml
review_revision = "包含独审回执及证据的提交完整 SHA"
review_fingerprint = "readiness 在通过独审后给出的本阶段、本区域的审核指纹"
owner = "项目负责人"
decision = "approve-next"
basis = "填写实际会话或裁决记录定位，以及获准进入的下一步"
```

审核结果可用 `pass`、`revise`、`insufficient`、`blocked`。负责人可选 `approve-next`、`discuss`、`second-opinion`、`defer`。新会话只能从已经发生的讨论中登记决定，示例值应替换为实际依据。
