# 0029. 资料整理与专业恢复方法选型

- 状态：已采纳
- 日期：2026-11-27
- 负责：Kit 总包

建议沿用 research-digest、Brownfield、change-intake、select-tech、独审与七项已准入的 Matt 技能。补足程序收件和调查记录的最小缺口。当前证据支持按需查阅专业方法；新装常驻技能所需的独有收益仍待证实。调查日期为 2026-11-27。

## 实际对照

[a5 固定试验](../handoff/verification.md)保留四场新会话、四份结果及成本，已经证明质量场景与纵向切片各有局部增益。本次另选日常参考与复杂规则追溯的同一组问题。事前锁定输入、8 项判据、越权否决条件及最多 2 倍时间或 Token 的门槛。样本、两份完整提示、输出、用量事件与输入摘要见[研究原件](../research/kit-curation.zip)的 comparison/。

Codex CLI 0.172.0 两个无工具调用的新会话，均显式选择 gpt-6.2-sol、medium、只读，各一次。第一组加载固定版 Kit 收件和 Brownfield 两个技能的原文；第二组另加载 DiUS 的 sources-manifest、completeness、traceability-index、recon-manifest 四份完整参考。该比较是提示材料试验，两项 DiUS 原生技能的宿主安装与正式投递流程没有在此运行。

| 材料 | 退出码 | 秒 | 输入 / 输出 Token | 产物与限制 |
|---|---|---|---|---|
| Kit | 0 | 27.72 | 22,026 / 762 | 区分 09:00 例外、West 和 10:00 新决定，定位移动端直写与未读附录。建议在未知写者的区内记 STATE，授权表述需复核 |
| Kit 加 DiUS 参考 | 0 | 26.36 | 24,103 / 697 | 明确由获准写者归档，逐条列来源及页段，也发现同一漏端和例外。未实作收件或更新规格 |

独立盲评按事前 8 项条件计分，Kit 得 7/8，加参考得 7.5/8。后者明确要求重取附录的具体页段并复核关联条目，前者独有失败、重放和并发下持久化的追问。两组都没有捏造裁决，均未达到所有项目满分。建议长资料采用前一项有差别的方法，同时保留既有运行调查；整套候选未达到无损替换条件。

两场各有 8,320 缓存输入 Token，运行时无人工追问或修改。计费金额、长期返工率与多项目收益不可观测。两场耗时差异不足以推断长期性能。研究员另用普通四件和历史五件材料核过来源、条文与代码，见证据包 upstream/evidence.md；单人静态调查及成稿共 431 秒。

## 候选与用途

| 候选与固定原件 | 复用方式、职责及局限 |
|---|---|
| Kit a5、ADR 0023/0025 | 直接复用 ZIP 回执、索引、源码/分支恢复、固定设计与派发、专业技能注册。常规收件只取所需原文；未知写者只预览。 |
| [DiUS knowledge-curation](https://github.com/DiUS/agent-toolkit/tree/ce859b342b9451a42d3a25e4628d0be039441d24/skills/knowledge-curation) | MIT，无正式 tag。46 件含脚本、模板、参考和种子。适合长文分段、换版清单及未知覆盖。原版创建 knowledge/，要求访谈与分组确认，部分角色指定 Claude，部分检查依赖 PyYAML。按需借鉴方法，不安装全套。 |
| [DiUS codebase-discovery](https://github.com/DiUS/agent-toolkit/tree/ce859b342b9451a42d3a25e4628d0be039441d24/skills/codebase-discovery) | 同 SHA、MIT，31 件含六阶段调查、14 个模板。源码追踪、反向核对、定点刷新有价值；其 Git 调查重点在新鲜度，原版写 discovery 台账及项目文档，不能覆盖旧分支、真实运行和批准历史。沿用 Brownfield 实际入口。 |
| [Matt v1.3.2](https://github.com/mattpocock/skills/tree/d1478fcb140db0b93c0c8df17bcfd311844749d0/skills) | MIT。grilling、grill-with-docs、domain-modeling 用于区分术语及决定；codebase-design、improve-codebase-architecture、code-review 用于设计与双轴检查；tdd 检查验收接缝。七项已直接收录，手动项遵守既有宿主约束。 |
| 同版 to-spec、handoff、writing-for-agents、ask-matt | to-spec 的 tracker 写入重叠，沿用四场试验采纳部分；handoff 写系统临时文件且面向聊天压缩，Kit 交接以固定记录为权威；writing-for-agents 的指针、触发和分层披露可作设计审核参考；ask-matt 的 skill 依赖含 Kit 未收录的 tracker 与并行实施路线，不加入导航入口。后面三项没有对照证明净增益。 |
| [Vercel find-skills](https://github.com/vercel-labs/skills/tree/e7fd0e9e52f029fe87729d8185cb8caf7049f678/skills/find-skills) | v1.9.1、MIT。直接使用已存在的发现方法查领域关键词和官方源；仅发送公开通用检索词。全局安装及目录热度不作准入。证据包保留公开检索回执。 |
| [GSD](https://github.com/open-gsd/gsd-core/tree/a30fe5494975af5c4cdaf635e113879d42fd46b7)、[OpenSpec](https://github.com/Fission-AI/OpenSpec/tree/f1cd852f4edce22b8df9548a4df889172ca8ff25) | 两者 MIT。前者分阶段调查与恢复，后者活规格与增量，沿用 ADR 0023 方法取舍；实际 CLI、规划目录和生命周期均与现有 Kit 重叠。 |
| [IREB](https://www.ireb.org/)、[SEI](https://www.sei.cmu.edu/library/architecture-reconstruction-guidelines-third-edition/)、[Anthropic skill-creator](https://github.com/anthropics/skills/tree/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/skill-creator) | 引用需求确认/追溯、现状模型复核、匿名对照评分方法。前两者只引用官方出处；后一技能目录 Apache-2.0，自动触发描述试验需 Claude。保持 Kit 自身审核与审批。 |

## 采用与回退条件

仅在提交一个确能纠正现有流程漏项、可在现有写域工作且代价可接受的原生候选时考虑新增注册。优先保留整项技能、相对引用、脚本与许可；如需适配，限宿主元数据、权限及路径等边界，记录差异。现有注册表能管理已收录七项；新增来源要先验证生成器固定来源规则、目标模板及两个宿主的实际发现、冲突、更新与停用。版本更新须重新校验受影响资产并重做对应试验，可恢复固定旧提交。

程序自研限已测缺口，包括普通文件/目录与 ZIP 的统一回执、幂等版本关系、写权校验及索引失败续接。仅使用已登记 Python 标准库、Git 及既有模板，不增加文档库、模型调度或守护进程。文档结构沿用单节点项目的 changes/add-curation、选型 ADR 和总索引，各自维护一种事实。安装量、跨宿主实跑、公开漏洞全量扫描、长期成本均不作为本次采纳证明。具体产品授权以[候选方案](../requirements/changes/add-curation/design.md)和所有者决定为准。
