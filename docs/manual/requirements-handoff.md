# 逐项交接需求

- 状态：有效
- 更新：2026-11-30
- 负责：总包

S0 保存各版本原件并登记来源。S1 摘录实际读到的主张，保留冲突、推断与淘汰项，给下一位助手提供可分页的索引。以下命令只读已提交版本。阶段进度和授权由[原有阶段流程](design-readiness.md)裁决。

## 接收与整理

1. 公共输入可放入项目 Git，私有原件用项目或区域对应的 `devkit intake --root . receive 文件` 保存。多版本或多渠道分开登记 S0 来源号。同一路径新投递的版本保留旧回执。不可读或缺失的附件登记原因与影响。
2. 旧项目先用现有 brownfield 流程固定代码基线。从真实入口找具体行为及其证据。代码、测试和运行回执分别说明观察范围，推断意图单列。S0 按证据标记来源。用户直接表达使用 `authority="user-expression"`，可追溯的负责人决定使用 `authority="owner-decision"`，实现证据使用 `authority="implementation"`。缺少标记或标记为 `unknown` 的来源只支撑观察与推断。
3. 在 S1 的 `s1.toml` 顶部加入 `ledger="docs/requirements/ledger.toml"`。每个条目给出稳定 ID、短说明、处置理由和至少一个原文位置。S1 的 `requirements` 列出所有 `selected` ID。若无入选项可填 `requirements=[]`。此轮可提交独审与负责人签收；批准后在 S1 显示 `no-selected`，有新依据再修订。
4. S1 的每条 `coverage` 沿用原格式，登记真实已读区间、发现、该成员所支撑的入选 ID 与未读影响。台账会随 S1 纳入送审指纹。进入 S3 后，各区域要主责入选项，或按精确区域 ID 列入承担入选项的共享契约 `participants`。没有启用台账的旧项目仍按其原有阶段资料核查。

| 字段 | 填写方法 |
|---|---|
| `origin` | `user` 为可定位的用户表达，`observation` 为实现或运行观察，`inference` 为对目的的推断。两种意思相近但来源性质不同的主张分行记录。 |
| `status` | `pending` 待核，`conflict` 存在分歧，`deferred` 延期，`rejected` 淘汰，`superseded` 已替代，`selected` 提请纳入下一阶段。 |
| `summary` 和 `reason` | 分别限 300 与 500 字。写清声称的结果和处置依据。分歧注明对方 ID，替代注明接替 ID；旧项继续保留，复用同一个 ID 会破坏后续比较。 |
| `anchors` | 每个定位写 S0 来源 ID、精确成员名、完整对象摘要、已读字节半开区间及角色。Git 来源填 Git blob ID，私有来源填该成员 SHA-256。私有单文件成员名为空串。 |
| `role` | `basis` 指向主张依据；旧行为或推断入选，还须用 `decision` 指向 S0 已登记为负责人决定的实际依据。审核者须回读原文，判断决定的范围、解释与时效。 |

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
status="selected"
summary="用户要求办理退款。"
reason="原话提出此目标，金额上限留待澄清。"
anchors=[{source="brief", member="docs/requirements/brief.txt", object="用上条命令输出的完整编号替换", range=[0,6], role="basis"}]
```

相应的 S1 文件内容如下。带有中文的原件按 UTF-8 字节计算偏移。旧版本仅在 Git 历史中存在、但仍需参与本次冲突裁决时，可将它固定为可与新版区分的 S0 来源，或以原私有回执参与同轮核对。

```toml
author="方案整理人"
inputs=["docs/requirements/ledger.toml"]
ledger="docs/requirements/ledger.toml"
requirements=["R1"]

[[coverage]]
source="brief"
member="docs/requirements/brief.txt"
ranges=[[0,6]]
finding="用户提出退款目标，金额和期限未说明。"
requirements=["R1"]
```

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

## 完整研判与区域接手（a21.dev2）

需要审需求取舍、功能树和区域边界时，在 S1 的固定输入增加一份研判文件，并在顶层填写 `assessment="docs/requirements/assessment.toml"`。同时保留原 `ledger`。已采用项目删掉研判引用会阻断接手。沿用旧格式的项目仍可查询原有台账。

研判文件以 `[[assessments]]` 按 `requirements=["R1"]` 关联条目。每项或一组同类项填写 goal、value、constraints、feasibility、cost、risk、verification、recommendation、reconsider_if、reuse_reason 及 reuse。reuse 取 existing/direct/adapt/combine/custom/unknown/none。evidence 列出 S1 inputs 中可共享的论据文件；需要私件时在 sources 列出 S0 来源 ID。允许保留“证据不足”，写明实际缺什么和何种证据会改判。候选处置仍归原台账。

可选的 `[[relations]]` 记录 source、target、kind。duplicates/conflicts 表示两项重复或有分歧；supersedes/withdraws 指向被替代或撤回的旧项；split-from/merged-from 指向拆分或归并的原项。被替代项的原文仍可在其原提交查询。补充论据和业务风险用固定原文支持，审核人须复查否定、例外、版本和适配条件。

现有独审记录在 S1 添 Q1 与 Q2、在 S2 添 Q3。每个 `[[topics]]` 给 id、result、counterexample、evidence。例：Q2 抽查“过期自动关单”能否违反“过期后仍可返还”的书面决定；核真实来源，再在证据正文记录改判或退修理由。每项 evidence 指向本次顶层 evidence 所列的独立正文，负责人按原阶段决定。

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
