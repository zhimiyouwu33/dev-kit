# 从一包资料开始设计

- 状态：有效
- 更新：2026-11-30
- 负责：总包

把资料路径给助手，告诉它“先整理到我能判断要不要拆分，每一步给我看审核结果”。助手先登记资料和当前授权；你可以在任何停点要求补材料、请第二位助手独审或暂停。查进度用 `devkit design readiness`；查一个领域用 `devkit design readiness --area domains/billing`。

## 怎样知道走到了哪一步

| 当前阶段 | 助手交给你什么 | 独立审核要回答什么 |
|---|---|---|
| S0 资料接收 | 固定来源、成员清单、缺件和可读情况 | 用户给的原件是否齐全？哪一份只收到、还没看？ |
| S1 方案准备 | 候选需求和决定、对应原文、已读区间、冲突和未读影响 | 抽查首中尾和补充件，能否找到会改变结论的例外？ |
| S2 全局设计 | 目标、边界、用户旅程、失败路径、全局或局部未决项 | 一次真实操作失败后谁拥有状态、怎么核实结果？ |
| S3 领域划分 | 需求归属、领域边界、主责、共享契约、哪些已有细节 | 是否重复写同一状态？是否值得拆？单区也能通过。 |
| S4 区域设计 | 选定区域的范围、接口、验收、失败处理与当地裁决 | 该区域可否凭自己的小包继续，共享承诺是否一致？ |
| S5 施工准备 | 已有 design inspect、独审、approve、verify 与 spawn | 固定设计、骨架与写入责任是否允许派发？ |
| S6–S9 施工、集成、验收、发布 | 已有节点 SPEC 和交接、集成检查、固定候选、签收及发布回执 | 每一阶段沿用对应责任人和证据，以实际执行结果放行。 |

负责人批准本阶段的结果后，只开放紧接的一步。用户说“继续讨论”“再找个人审”“暂缓”时，助手记录这个选择并停留。独审返修或缺证时先说明具体原因，修改后重新送审。区域内部的决定归区域，公共契约的变化由相关方回到对应阶段核对。

正式派发还会对照 S5 审核所依据的区域设计。譬如订单区从“退货即退款”改成“审核后退款”，这一版订单规则须重新进入施工审核，才能派发新工作。另一已获批且依据仍一致的区域可以继续。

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

每次交接给出本步完成事项、固定成果位置、未解决问题及其影响、独审结论、一个推荐动作、合适的助手，以及是否正等确认。批准前可以继续在本阶段纠正。修改受审材料后重新查状态，以输出指向的最早失效阶段为准。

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
