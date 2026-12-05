# 逐项交接需求

- 状态：有效
- 更新：2026-12-01
- 负责：总包

S0 保存各版本原件并登记来源。S1 摘录实际读到的主张，保留冲突、推断与淘汰项，经过归集独审、专业研判、必要的用户协商与定稿后，给下一位助手提供可分页的索引。以下命令只读已提交版本。阶段进度和授权由[原有阶段流程](design-readiness.md)裁决。

只想理清临时材料，或在设计、施工、审核中核一句原话时，直接说“先帮我把这几条理清楚”。[按需整理需求](../../toolkit/skills/requirements-triage/SKILL.md)可从现有材料开始，交回原意、依据、影响及原任务的返回点。已有批准可解答时沿原授权继续。需要改动正式承诺时，只把受影响项交原主责接入下述增量或现有变更流程。

只有已安装的 Kit、手上没有项目时，可请助手运行 `devkit skill read-builtin requirements-triage` 读取本版方法，然后提供要整理的原话或材料。单文件包使用 `python3 devkit.pyz skill read-builtin requirements-triage`（从实际路径打开包）。该入口只打印正文，不需初始化或写项目。已在 Kit 项目内时按该项目实际注册和启停情况调用；查看包内原文不会启用项目技能。

需要查看全树时，可直接说“把这些材料按业务目标、能力、功能和规则分层，列出候选领域，指出哪些还没读到”。[需求分层与候选领域](../../toolkit/skills/requirements-tree/SKILL.md)交回一份可展开的树、逐项去向、争议边界依据和未覆盖范围。项目外可请助手运行 `devkit skill read-builtin requirements-tree`，单文件包运行 `python3 devkit.pyz skill read-builtin requirements-tree`。有前版时附变化及影响，并回到调用者原来的步骤。正式 S1 草案、S2 有效功能树与 S3 责任沿本手册的固定版本和批准衔接。

## 接收与整理

1. 公共输入可放入项目 Git，私有原件用项目或区域对应的 `devkit intake --root . receive 文件` 保存。多版本或多渠道分开登记 S0 来源号。同一路径新投递的版本保留旧回执。不可读或缺失的附件登记原因与影响。
2. 旧项目先用现有 brownfield 流程固定代码基线。从真实入口找具体行为及其证据。代码、测试和运行回执分别说明观察范围，推断意图单列。S0 按证据标记来源。用户直接表达使用 `authority="user-expression"`，可追溯的负责人决定使用 `authority="owner-decision"`，实现证据使用 `authority="implementation"`。缺少标记或标记为 `unknown` 的来源只支撑观察与推断。
3. 在 S1 的 `s1.toml` 顶部加入 `ledger="docs/requirements/ledger.toml"`。每个条目给出稳定 ID、短说明、处置理由和至少一个原文位置。S1 的 `requirements` 列出所有 `selected` ID。若无入选项可填 `requirements=[]`；未解决的实质裁决仍须阻断 v1 放行，不能借零入选跳过澄清。整理完成、无此类阻断且获独审与负责人签收后，零入选仍停在 S1 的 `no-selected`，有新依据再修订。
4. S1 的每条 `coverage` 沿用原格式，登记真实已读区间、发现、该成员所支撑的入选 ID 与未读影响。台账会随 S1 纳入送审指纹。进入 S3 后，各区域要主责入选项，或按精确区域 ID 列入承担入选项的共享契约 `participants`。没有启用台账的旧项目仍按其原有阶段资料核查。

| 字段 | 填写方法 |
|---|---|
| `origin` | `user` 为可定位的用户表达，`observation` 为实现或运行观察，`inference` 为对目的的推断。两种意思相近但来源性质不同的主张分行记录。 |
| `status` | `pending` 待核，`conflict` 存在分歧，`deferred` 延期，`rejected` 淘汰，`superseded` 已替代，`selected` 提请纳入下一阶段。 |
| `summary` 和 `reason` | 分别限 300 与 500 字。写清声称的结果和处置依据。分歧注明对方 ID，替代注明接替 ID；旧项继续保留，复用同一个 ID 会破坏后续比较。 |
| `anchors` | 每个定位写 S0 来源 ID、精确成员名、完整对象摘要、已读字节半开区间及角色。Git 来源填 Git blob ID，私有来源填该成员 SHA-256。私有单文件成员名为空串。 |
| `role` | `basis` 指向主张依据；旧行为或推断入选，还须用 `decision` 指向 S0 已登记为负责人决定的实际依据。v1 中由协商解决或批准后置的实质裁决也使用该角色。审核者须回读原文，判断决定者权限、决定的范围、解释与时效。 |

Git 中只登记本项目允许共享的摘要和定位信息。需要保护的成员名、摘要或决定内容，沿原权限域保留，先制作获准共享的来源说明再登记。单项查询只验证这项所引的来源。独立克隆中即使缺少其他项的私有回执，仍可核有完整依据的公共条目。整份索引、增量、阶段审核或引用缺件的条目会报告无法核实。网页版交接时由有权读取的一方提供获准的单项摘要或证据页。

## 一个 S1 条目的写法

例如 S0 的来源 `brief` 标为 `authority="user-expression"`，指向 `docs/requirements/brief.txt`，文件内容为六个 ASCII 字节 `refund`。用下列命令查已提交文件的对象编号，把输出填入示例的 `object`。如果原件是收件回执，从 `devkit intake --root . read 来源号` 的成员清单读取摘要。

```sh
git rev-parse HEAD:docs/requirements/brief.txt
```

```toml
# docs/requirements/ledger.toml
[[items]]
id="R1"
origin="user"
status="pending"
summary="用户要求办理退款。"
reason="原话提出此目标，但金额和期限可能改变业务规则，须先研判与澄清。"
anchors=[{source="brief", member="docs/requirements/brief.txt", object="用上条命令输出的完整编号替换", range=[0,6], role="basis"}]
```

相应的 S1 文件内容如下。带有中文的原件按 UTF-8 字节计算偏移。旧版本仅在 Git 历史中存在、但仍需参与本次冲突裁决时，可将它固定为可与新版区分的 S0 来源，或以原私有回执参与同轮核对。

```toml
author="方案整理人"
inputs=["docs/requirements/ledger.toml"]
ledger="docs/requirements/ledger.toml"
requirements=[]

[[coverage]]
source="brief"
member="docs/requirements/brief.txt"
ranges=[[0,6]]
finding="用户提出退款目标，金额和期限未说明。"
requirements=[]
```

这是未定稿的旧格式摘录例，不是已获准的 v1 S1。若金额与期限属于本次关键决定，R1 保持待决；用户确认后保全原话、补 coverage 与 decision 锚点，按实际决定更新台账、入选范围及研判。不能将宽泛原话当作对具体实现的批准。

## 下一个助手怎样读

```sh
devkit requirements --root . --limit 10
devkit requirements --root . --at <本页返回的完整提交> --offset 10 --limit 10
devkit requirements --root . --at <送审提交> --id R1
devkit requirements --root . --at <本次提交> --since <先前交接提交>
devkit design readiness --root .
```

每页最多 50 条，行数据 JSON 合计最多 16 KiB；页头、缩进和单项说明另计。索引页返回 `total`、`next_offset` 和短记录。仅在 `next_offset` 有值时继续，翻页固定首次返回的 `revision`。单项页返回该主张的理由和一页原文位置，`validation_scope=item` 表明核实范围仅为该条目。历史提交的批准须回到该提交核对独审与决定。增量列出新增、变更和移除，移除项可按上一提交回读。比较覆盖同一条祖先链；初次启用时可以与启用前的基点比较。

需要核原文时，Git 文件可用固定版本和成员名取回字节；私有来源沿 `devkit intake --root . read 来源号 --member 成员名 --offset 起点 --limit 字节数` 分段回读。锚点必须能作为 UTF-8 文本从起点读到终点。二进制原件先保全，再登记可核对的文本转换件。程序核对对象、实读范围及索引关系。独立审核判断摘录含义是否准确、是否漏掉需求、原决定是否仍适用。负责人作出决定后，再按阶段状态交给下一位助手。

## S1 需求澄清与共识（v1）

新版完整流程在现有 S1 顶层增加 `clarification_policy = "v1"`，同时绑定 ledger 和 assessment。新 S1 的 readiness 提示采用 v1。未采用的旧格式可按原合同读取，查询显示 `legacy-unverified`。首次采用经负责人选择，且须重新取得本版独审与批准。已采用者移除标记或丢失历史登记的 ID 会被阻断。可达的 v1 历史中曾标为 awaiting-user 的 ID 须保留待答，或凭真实决定转为 resolved / 经批准的局部 deferred。改为 not-needed 会被阻断。仍有效的决定可继续引用，无须重新询问。使用支持 v1 的项目专用 CLI 核验本版放行。

### 归集、研判与访谈

1. S1 归集并冻结候选台账、来源覆盖与冲突关系。独立 Q1 核查原件、漏项、跨版本冲突、撤回及意图推断；返修或缺证先补，Q1 通过的范围才进入研判。Q1 是 S1 内的审核停点，先以独立证据正文记录所审固定输入和结果，不在 Q2 完成前登记整阶段 pass，不另建阶段文件或审批系统。
2. 对每个 ID 查业务结果及非目标、必要性、现有能力、技术可行性、成熟方案、成本风险、最小判别实验和改判条件，填原 assessments。沿正常和失败旅程反查遗漏功能、隐含必要条件、错误前提和范围漂移。明确的原意与可自行核查的事实直接处理；对未获确认的重大推断和新建议保持候选，不能因为“专业推荐”而转正。
3. 从仍待裁决的决定中选择前置已定的一小批独立问题。逐题标需求 ID、依赖、原意与冲突、业务影响、可回查依据（或缺证）、可选项、推荐与代价。优先查项目原件、源码、官方或固定上游资料；需要试验先获准预算。用户可接受、修改、拒绝、延期或提出其他方案。收到回复后重新研判及计算依赖；只问仍有实质影响且没有有效依据的下一批。
4. 更新台账和研判，冻结本版需求范围及功能树草案。独立 Q2 核实可行性、目标合理性、复用取舍、共识与原文决定；Q1 对当前固定材料仍有效或经定向复核。Q1/Q2 均通过后，原 S1 负责人决定才可批准进入 S2；Q3 与其他门禁不变。

### 同一句“按配置”可能涉及哪些决定

先写谁要为哪个对象声明什么，以及系统在何时产生什么结果。由目标找到上层能力、子能力和规则，再把设计或实现选项归到相应规则。用户已说多种方式都要支持时，按原话保留其适用范围；某个旧选项缺原文，只挂起依赖它的细节。若依据只支持一种固定规则，也写明成立条件。

先查现行规则、实际入口及成熟做法的适用条件。固定一次输入或事件，分别演示候选规则会改变什么、哪些约束仍成立。例如，同一笔符合条件的退款，普通门店直接到账，授权门店可能需要复核后到账；两者都要有退款权限。先核哪类门店可选哪条规则、谁有权设定；只有未设默认、规则冲突或多模式维护成本会改变业务结果时，才继续判断这些问题。无依据的推荐保持候选。

把上层任务写在原研判的 `goal`，把作用对象、可变规则及不变约束写在 `constraints`，同输入的结果对照写在 `verification`，可查依据沿用 `evidence` 或 `sources`。用 `clarifications.reason` 说明哪一问仍需谁裁决、为何已有证据不足，或为何可以结束访谈。Q2 从原话独立还原目标，再重放反例；即使字段齐全，若局部答复被放大为全局承诺、要求用户重选已定范围或擅自新增开关，按原 `topics` 退修相应 ID 并说明后果。决定原件缺失时保留缺证状态。

### 记录与状态

在 `assessment.toml` 的 `[[clarifications]]` 中填写 `requirements`（稳定 ID 数组）、`status` 和 `reason`（1–500 字）。每个台账 ID 恰好出现一次，若多项的处置、理由及所需决定锚点均相同，可合写一条。前置决定、具体问题及复查条件写进理由或原研判引用的 `evidence` / `sources`。同一 ID 有多项实质问题时，按仍未解决的事项判断状态。

| 澄清状态 | 判据与下游 |
|---|---|
| `not-needed` | 仅填三项公共字段。原表达或仍有效的既有决定足够明确，Q2 回读现有 basis 和研判依据，核实无需询问的理由。 |
| `awaiting-user` | 可选 `scope="local"` 或 `"global"`。在理由中说明未获回答的问题。此状态一律阻断 S1 放行，台账处置或已有阶段批准均不能越过此停点。 |
| `resolved` | 增填 `decision={source, member, object, range}`，四项值须与本条台账的 `role="decision"` 锚点完全相同。回读有权限的负责人实际接受、拒绝或修订的原话，台账另记真实处置。 |
| `deferred` | 增填同样的 `decision`、`scope="local"`、`stage="S2"` 至 `"S9"`、`owner`（1–100 字）和 `impact`（1–500 字）。台账可为 selected（仅后置局部细节）或 deferred（整项延期）。Q2 查后置确有依据且不影响下阶段。 |

例如，`docs/architecture/readiness/s1.toml` 在首个表之前绑定三项，原有 `author`、`inputs`、`requirements`、`coverage` 及其他必需内容照常保留。

```toml
clarification_policy = "v1"
ledger = "docs/requirements/ledger.toml"
assessment = "docs/requirements/assessment.toml"
```

以下是在已有研判文件中追加的两条处置记录。演练中，S0 的 `D` 是负责人决定原件 `answer.txt`，仅含 ASCII 字节 `Defer list sorting to S4.`（无换行）；R2 台账有相同定位的 decision 锚点。实际项目须从自己的 S0 原件取值。S1 应停在 R1 的待答问题，即使 R2 的局部后置已获准。

```toml
[[clarifications]]
requirements = ["R1"]
status = "awaiting-user"
reason = "退款超时后是否仍可重试？该决定影响全局结算规则。"
scope = "global"

[[clarifications]]
requirements = ["R2"]
status = "deferred"
reason = "负责人同意在列表区域确定排序，S4 评审时复查。"
decision = {source="D", member="answer.txt", object="511a4a2611297a3cb89954148c5b8aa8a04231c9", range=[0,25]}
scope = "local"
stage = "S4"
owner = "列表区域负责人"
impact = "列表排序不改变结算状态、接口或其他区域承诺。"
```

来源性质（origin）、需求处置（status）、澄清状态和阶段批准分别判断。明确用户要求不等于合适的实现，技术可行也不等于值得做，功能少见不能单独支持拒绝。技术证据不能代替负责人裁决。未回答、沉默、助手代答、旧代码、模拟签名或范围不符的旧决定都不能充作 resolved/deferred。

在同一个 ID 上记录不改变原承诺的澄清；语义、范围或验收承诺实质变化时登记新 ID，用 supersedes/withdraws 或原有关系表达前后，保存历史原件。真实拒绝保留被拒 ID、理由及裁决依据；新推断/隐含必要功能另列候选，在确认前不得入选。只有全部实质问题关闭或确经批准非阻断后置，才可提交请求通过的 Q2；待决稿可送审以发现阻断，但不可批准。

### 增量证据、审核与冷接手

访谈回复/修订/拒绝按原权限保存为可取得的来源，分批经 S0 增量登记：真实负责人决定标 `authority="owner-decision"`，普通用户表达标 `user-expression`，未核身份标未知。沿现有 Git/intake 取固定对象和 UTF-8 字节范围；在相应 S1 coverage 记录实读原段，台账使用 `role="decision"` 锚定实际裁决。入选项的全部锚点与 coverage 中的 requirements 一致。仅已核实且获准共享的材料进入公共 Git；私件不转发到无权环境。

新来源、改动或撤回可能改变 S0/S1 指纹及下游批准。只补读变化 ID、依赖关系与相关原段，查最早失效门禁；必要时重新固定 S0、请独立复核增量和受影响旧依据，再由负责人明确批准，不能沿用失效签字。原有效历史及无关条目无需重新摘录。最后 S1 独审记录仍用 Q1/Q2 topics 指向当前固定证据；历史 Q1 不直接转签新版。

交接卡固定本次 revision、ledger/assessment 路径、变化 ID、待决 ID、每项当前问题、依赖、推荐、可取得的决定原文、Q1/Q2 及负责人批准状态和下一允许动作。新会话先用 readiness 定位停点，以 requirements --at 与 --id/--since 取本版或增量；支持 v1 的单项输出直接附 `clarification` 与其中的 `next`。增量页用 `previous_clarification` 和 `clarification_status` 对照前后；Q2 须回查上一版待决项为何改变，尤其核实全局未决是否被误称为局部后置。仅当依据失效、发生修订或仍未回答时再问。交接卡是导航，不是新的权威决定账。

网页可用[完整 S1 项目说明](stage-projects.md#s1-需求提取与研判)；按实际可读资料做同样的研判和访谈，以待回填材料或可导出文件交接。网页不得假装调用本地技能、运行校验、核实散列或得到独立审核和负责人批准。

## 完整研判与区域接手（a21）

需要审需求取舍、功能树和区域边界时，在 S1 的固定输入增加一份研判文件，并在顶层填写 `assessment="docs/requirements/assessment.toml"`。同时保留原 `ledger`。已采用项目删掉研判引用会阻断接手。沿用旧格式的项目仍可查询原有台账。

研判文件以 `[[assessments]]` 按 `requirements=["R1"]` 关联条目。每项或一组同类项填写 goal、value、constraints、feasibility、cost、risk、verification、recommendation、reconsider_if、reuse_reason 及 reuse。reuse 取 existing/direct/adapt/combine/custom/unknown/none。evidence 列出 S1 inputs 中可共享的论据文件；需要私件时在 sources 列出 S0 来源 ID。允许保留“证据不足”，写明实际缺什么和何种证据会改判。候选处置仍归原台账。

可选的 `[[relations]]` 记录 source、target、kind。duplicates/conflicts 表示两项重复或有分歧；supersedes/withdraws 指向被替代或撤回的旧项；split-from/merged-from 指向拆分或归并的原项。被替代项的原文仍可在其原提交查询。补充论据和业务风险用固定原文支持，审核人须复查否定、例外、版本和适配条件。

现有独审记录在 S1 添 Q1 与 Q2、在 S2 添 Q3。采用 v1 时，Q1 先于正式研判，Q2 查合理性和共识，最终主题记录必须与当前固定材料一致。每个 `[[topics]]` 给 id、result、counterexample、evidence。例：Q2 抽查“过期自动关单”能否违反“过期后仍可返还”的书面决定；核真实来源，再在证据正文记录改判或退修理由。每项 evidence 指向本次顶层 evidence 所列的独立正文，负责人按原阶段决定。

在项目根定向查询，用同一固定提交回查原文和研判。

```sh
devkit requirements --at <提交> --id R1
devkit requirements --at <提交> --id R1 --section relations
devkit requirements --at <提交> --id R1 --section evidence
devkit design blueprint --revision <提交> --area <获准区域>
```

S1 的 capabilities 是冻结草案；在 S2 写 `capability_base`，其值由 `git rev-parse HEAD:docs/architecture/readiness/s1.toml` 取得。在 S2 的 `[[capability_changes]]` 中用 id/op/reason 指明单个 add、replace 或 remove。前两种写完整节点。每个最终节点含 id、title、kind（capability/feature）、可选 parent、requirements、depends_on、tier（basic/common/advanced/niche/unknown）、basis、necessity、priority、maturity。只调整父级可在本层复审；改变需求含义应回 S1。横向要求用 `[[constraints]]` 的 id、requirements、acceptance 覆盖。

S2 在 components 中登记组件，relationships 逐项填 id、source、target、contract、writer、requirements。按实际先后写 failure_sequence，逐跳填写 interface、event、recovery。单机单组件也能描述其内部状态接口。S3 的 areas 和 shared 分别列 interfaces，每个接口由一条记录负责。shared 另列参与方，domains 用 capabilities 明确逻辑主责，写清并入替代与改判条件。多个逻辑域可共用一个区域。S4 用 requirements、interfaces、target_paths 对齐获准范围，并沿原规则填写 SPEC、失败恢复和验收。

区域命令在 S3 获准后提供本区需求、功能、共享契约、组件写者、失败时序与未决项。S4 批准后附固定规格定位。查询结果与离线图描述设计目标；派发、实际运行和发布分别按既有门禁取证。
