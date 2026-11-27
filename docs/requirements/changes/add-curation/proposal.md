# WK-DOC-CURATION-01 资料归档与专业恢复

- 状态：已确认
- 更新：2026-11-27
- 负责：Kit 总包

用户可以把资料交给总包或独立区域。日常收件以找到原件、交代归属和状态为终点。复杂历史项目以逐条可回查的需求基线和经过独审的施工蓝图为终点。产品施工采用已独审的 f7f1dc5 及本轮所有者授权。手册影响为用户手册和 Agent 指南。

## 依据与现场

原始委托见[调查证据包](../../../research/kit-curation.zip)的 `owner-request.txt`，UTF-8 正文 SHA-256 为 `23e6ce89f0a5a73011a08bac0227bb997fbd5308efd5e012be03bea9ce0983db`。研究包内清单覆盖 125 件，整包 SHA-256 为 `fd20b6c826bc0ae4fcb908802e9737c805f4d71db773c0128a7df60b95df6e91`。D01–D16 逐条对照[需求增量](delta.md)。第六节五项共用能力与 A01–A24 的落点见[任务与验收](tasks.md)。材料、审核和所有者批准分别保留。

本轮复用 wk-a5-closeout。收尾 `44d9b079ab62ba8169fa8305f4e72c929381f80f` 是发布 `c065bddff9a4604b67654bd7c855f7f045844f46` 的直接子提交，发布的直接父提交为 `ec72adf506cef6b0bce29f8f717a0eda7483e99c`。开工前工作树干净。Orca 按路径管理此工作区，登记一个本任务 Codex 和一个空闲 shell。所属 Git 公共目录在相邻 wk-design-release-3/.git，Orca 展示的空分支不足以定位 Git 身份。本次委托指定本会话为主线总包；未登记的外部写者状态未知。

只读核对同级 13 个 Git 目录。wk-design-01 属于 orca/projects/work-kit/.git，HEAD 为 `6ab8e66a01d103a256fa015798000edd10b03965`，有 progress、STATE 和未跟踪的 R2 原件。wk-a4-followup、wk-update-01、codex-phase6 也有未提交路径。旧 wk-design-01 的未跟踪 R2 与离线包 baseline 原件字节相同，其本地开发 HEAD 比同日官方实验线少 26 个祖先提交。此目录的 origin 指向本机 wk-r2-repair；官方远端同日查询的实验开发分支及 a5 解引用标签均指向上述发布提交。没有向任一历史检出写入。本轮在原目录建 change/toolkit/add-curation，以固定提交核对将来的接回目标。

跨机 a5 bundle 通过 git bundle verify，含收尾分支和 a4/a5 两标签的完整历史。[a5 原件包](../../../handoff/acceptance.zip)整包及 179/179 个清单摘要相符。[收尾入口](../../../handoff/verification.md)保留两份原始逐条判定。24 项实际完成和 27 项部分完成仅属于那两张表。

## 既有能力与增量

| 能力 | 固定基点可复核的行为 | 本包增量 |
|---|---|---|
| 收件、索引 | research-digest 的 receive_zip.py 在临时归档成功保留 ZIP、复用重复包、分开保存同名新版；普通文本与目录各退出 1。lint_index 检查根和节点索引已登记路径，目录条目可覆盖整个子树 | 文件、目录、来源事件及真实主题链接，区分已归档、已分类、已索引 |
| 历史、规格 | brownfield start、refresh、candidate 保全 Git 和固定输入；change-intake 有唯一 proposal/delta/tasks | 文件内分段覆盖、逐条语义去向、冲突裁决、需求与设计分版 |
| 批准、接回 | design_gate.snapshot 固定 layout、规则、相关输入；ticket_lanes 核写者与代次。此 Kit 自举仓无目标项目的 tree/layout/派发票 | 自举按既有总包独审及所有者决定；目标项目继续走 design approve/verify。在新文档写入入口应用相同权限 |
| 选择、继承 | agents.toml 配置 19 项 Kit 技能、7 项原生上游技能及独立审核；a5 已有四场方法试验 | 补齐按阶段导航、自然语言指导、三类设计、分层继承和连续实测 |

## 候选方案

建议保持现有收件与 Brownfield 双入口。用一个项目命令族承接程序化收件和只读盘点，语义分析仍由获准会话调用技能，在既有 INDEX、SOURCE、变更单与 SPEC 中落档。[方案与写域](design.md)给出正常路径、异常恢复和验收接口。[选型依据](../../../decisions/0029-select-curation.md)注明成熟方法实际比较和保留条件。

A19 已获准使用本仓从固定 R2 资料及 a4 到 a5 收尾的“派发、收件和交接”复杂历史切片。输入仅含可达 Git 对象、已校验原件和受控测试数据；旧工作区的私有改动继续原地保全。在隔离目录做从历史到可施工定稿的连续旅程。普通合成样本只签收对应反例。

所有者在[独立复核](review.md)后明确确认需求，并批准按 f7f1dc5 在本工作包内串行施工与隔离验证。A19 包含真实重复、冲突、历史决定、源码差异和验收证据，补充反例单列。Kit 试点的结论仅适用于该范围。共享 CLI 的跨项目保护、真实外部业务试点及配置外宿主切换保留原限制。推送与发布仍需阶段末另行确认。
