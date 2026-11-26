# WK-DESIGN-01 联合候选记录

- 状态：本地联合候选已验收
- 更新：2026-11-26
- 负责：Workflow Kit 总包

产品与构建固定在 `690392c3a101640903d6676d7fc059deb1d787cc`。上游 Matt Pocock v1.3.2 固定提交 `d1478fcb140db0b93c0c8df17bcfd311844749d0`。证据路径相对本机 `~/.local/state/devkit/reviews/wk-design-01/` 或离线交付包 WK-DESIGN-01-690392c.zip 根目录。源码、两版历史标签、项目样例和校验清单一并交付。

**本地联合候选 ACCEPTED。** Linux Python 3.12.13、3.14.4 / Node 24.16.0 各自全量 474/474，失败、错误、跳过均 0。 托管 CI 状态为 NOT_RUN。本机已跑两项 Linux 测试矩阵和 lint，托管 Actions 与 macOS 待独立分支获准推送后运行。

| 编号 | 场景 | 结果 | 观察与证据 |
|---|---|---|---|
| T01 | 历史与隔离 | PASS | 从 a2 独立建分支。Git 回读 a2、a3、main 和原实验线；原 ZIP 的 SHA-256 与开工一致。 `final/history.json` |
| T02 | 直接复用 | PASS | 上游最新正式发布 v1.3.2。七个完整技能目录、MIT 和依赖文件共 22 个原件，按固定 Git SHA 逐字节核对。 `origin-provenance.json` |
| T03 | 技能原生调用 | PASS | 已安装项目分别点名设计、追问、术语建模、架构诊断、TDD 与 code-review；直接读项目原件，有实际设计、代码、测试及判定。 `final/native-invocations.json` |
| T04 | 宿主及冲突 | PASS（适配） | Codex 宿主确认七个项目副本启用、同名用户副本停用，选择只对该会话有效。Claude 适配生成已查；推理尝试返回 429 周额度耗尽，实跑 NOT_RUN。 `final/claude-host.json` |
| T05 | 短规范 | PASS | 新旧项目与 Kit 的冷读由实际源码入口找到规则；计价和鉴权试点保留兼容路径，跨端复用权威权限检查。 `cold-project.md` |
| T06 | 新项目设计 | PASS | 从需求建模，比较统一提交与多入口方案，固定设计图、目标物理路径、区域、失败语义及验收。独立 Diagrammer 渲染 Mermaid。 `design-artifacts/diagram-receipt.md` |
| T07 | 存量恢复 | PASS | 复制含冲突分支与未提交文件的仓库，核准 D3、保留旧 CLI、别名和目录。源仓与保护副本的 Git 引用、工作区状态及相关文件摘要相符。 `final/original-legacy-preserved.json` |
| T08 | 三种结构 | PASS | 两个项目按 tree、layout、ownership 分别列出逻辑、目标物理结构及施工写域；同一审核指纹下创建两棵独立工作树。 `final/existing-design/docs/architecture/layout.toml` |
| T09 | 独立设计审核 | PASS | 首轮发现鉴权顺序、金额与 ID 语义、并发持久化，以及旧别名缺验证。修正后独立复核规格和工程两轴。 `design-artifacts/design-review.md` |
| T10 | 审批门禁 | PASS | 缺布局、图、有效审核，修改合同、映射、验收用例等十组负例被拒；未批准时 force 仍失败，无关修改重新验证后可继续。 `stale-cases.json` |
| T11 | 布局与边界 | PASS | 单包一个节点、零依赖实际派发并通过费率用例。两种业务布局可用。逐边批准的真实公共导入通过，私有穿透及环失败。 `single-project.json` |
| T12 | 旧违规基线 | PASS | 在真实旧仓副本上，无关改动通过，新增旧边上的出现次数、私有新边、环、扩充或到期例外失败。Python 工具锁定，TypeScript 验证声明的静态导入。 `legacy-boundary-trials.json` |
| T13 | 多端行为 | PASS | CLI、WSGI、Agent 共用真实 SQLite 权威入口。权限、输入、同键争用、冲突、持久化及 4,301 位正整数均经跨端实跑，保留 D3 旧行为。 `final/independent-ports.json` |
| T14 | 写域与真实依赖 | PASS | 固定基点核暂存、未暂存、未跟踪、重命名两端、父子和物理多路径；实际导入由项目级锁定工具验证。完整回归含 review_scope、ownership、spawn。 `final/project-boundary-verified.log` |
| T15 | 局部重构 | PASS | TDD 实测先红后绿；复用原批准，重写内部校验后行为不变。故意丢弃布尔金额校验的候选在真实合同测试失败，主线未推进。 `internal-refactor.json` |
| T16 | 双轴审查 | PASS | 分别发现暂存的行为错误、未暂存的工程违规，以及两轴通过但交接失败。首次阳性夹具的 SHA 有误，撤销其阳性结论并修正证据后独立重审。 `final/t16-positive-review.md` |
| T17 | 联合施工 | PASS | 新旧路线各有两位实际独立施工会话、固定基点、独立工作树与提交。最终安装逐区接回，去重检查新 65 项、旧 50 项均通过。 `final/independent-counts.json` |
| T18 | 对账与下一轮 | PASS | 两条路线均实跑目标布局对账、promote、advance、tidy、设计复验及再次派发。缺少新基线直接 force 被拒；偏离批准布局的候选在回归被拒。 `final/unapproved-layout.log` |
| T19 | 升级与回退 | PASS | 从 a2 和 a3 真实生成项目。dry-run 前后文件一致，保留定制、备份及旧工作包，处理冲突后再升级零动作。项目规则新增、修改、废止可回读。 `final/upgrade-results.json` |
| T20 | 成本与触发 | PASS | 普通修复一轮 110.69 秒，复杂接口比较一轮 94.83 秒。记录实际输入、缓存、输出及读取范围。两案串行比较，无强制三人并发；缺同任务对照，无法推算节省。 `final/session-costs.json` |
| T21 | 固定安装与回归 | PASS（本地） | Linux Python 3.12.13、3.14.4 / Node 24.16.0 各自全量 474/474，失败、错误、跳过均 0。 wheel、固定 Git 与 pyz 均在干净环境安装通过；托管及 macOS 详见执行账。 `final/kit-full-runs.json` |
| T22 | 冷接手与离线交付 | PASS | 独立会话从根入口找到规则、设计、权责、反例和回退依据。漏列的必填审核字段已补到安装手册。交付包中的新旧 Git bundle 已在另一目录克隆并运行真实用例。 `final/cold-legacy.md` |

本线从 a2 开发，复用 a3 的派发写域、双轴审核基础、旧规则兼容与对应回归；七项专业技能以完整原件独立调用。项目依赖裁决见 ADR 0026、0027。Claude 模型未运行，额度恢复后可复测。真实 NLY、JBL、生产认证与外部服务另行验收。
