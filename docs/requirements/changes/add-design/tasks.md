# WK-DESIGN-01 联合候选记录

- 状态：施工验收中
- 更新：2026-11-26
- 受验产品源码：`d97ac39640708b54bd2224b01f2c8e73123db3ed`
- 上游：Matt Pocock skills v1.3.2，`d1478fcb140db0b93c0c8df17bcfd311844749d0`
- 本机原始证据：`~/.local/state/devkit/reviews/wk-design-01/`

| 编号 | 状态 | 依据与范围 |
|---|---|---|
| T01 | PASS | a2 独立分支，远端 a2、a3、main、原实验线的固定引用见 `remote-refs.txt`；seed 与 a2 无差异。 |
| T02 | PASS | 完整七个目录与许可证共 22 个原件，逐字节对照固定 Git 对象、包内模板及实际安装，见 `origin-provenance.json`。伪改或漏掉上游测试参考会阻止生成。 |
| T03 | NOT_RUN | 宿主 `skills/list` 已回读七个项目路径启用；建模追问、局部诊断及 TDD 有独立会话，代码评审取证登记中。 |
| T04 | PASS | 项目级启停及冲突有正反例。Codex 普通启动暴露同名用户选择，使用一次会话参数后回读正确路径，用户设置哈希一致。Claude 适配检查通过，模型调用 NOT_RUN，周额度用尽。 |
| T05 | NOT_RUN | Kit 本身的冷接手和新旧项目分别取证，结论需结合具体调用例。 |
| T06 | PASS | 从原始多端提交需求出发，专业技能追问幂等键的归属和权限顺序，设计给出运行图、物理目录、区域与冻结验收。独立绘图回执见 `design-artifacts/diagram-receipt.md`。 |
| T07 | PASS | 存量副本保全冲突历史，选中已批准的 D3 别名。专门诊断报告选择统一新增权威入口，保留旧 CLI、别名和原目录。见 `native-architecture-choice.md`、`design-artifacts/legacy-architecture.html`。 |
| T08 | PASS | 逻辑节点、目标源码与实际写域分别在 tree、layout、ownership 中登记。未批准时未产生施工分支，两类项目在固定验收输入后派发。 |
| T09 | PASS | 独立 Reviewer 首轮拒绝 HTTP 先写后鉴权、缺并发与重启预期、旧别名漏测；两类设计均修正后才获准派发。 |
| T10 | PASS | 正常入口及强制参数拒绝缺布局、图、审核和过期合同、映射、用例。无关修改复验当前提交后可派发，见 `stale-cases.json`。 |
| T11 | PASS | 默认依赖方向、项目逐项允许的公开依赖、物理写域与源码导入分别验证。公开入口通过，私有路径和环被拒，见 `boundary-trials.json`。 |
| T12 | PASS | 在有真实旧导入的恢复副本上，无关修改通过；新边、同边恶化、扩大例外和到期例外被拒。两种工具与项目锁绑定，见 `legacy-boundary-trials.json` 及 `boundary-project/`。 |
| T13 | NOT_RUN | 新试点已实跑 CLI、WSGI、Agent 共享 SQLite 提交以及并发唯一行；旧试点的联合测试登记中。 |
| T14 | PASS | `test_review_scope.py`、`test_ownership.py` 和 `test_spawn.py` 覆盖基点、暂存/未跟踪、重命名两端、实际多路径、父子与重复写权；门禁作用于派发和接回。 |
| T15 | NOT_RUN | 原生 TDD 正整数反例先红后绿、冻结用例与真实 SQLite 已跑，局部重构对账登记中。 |
| T16 | NOT_RUN | 待登记独立双轴裁决与机械门禁。 |
| T17 | NOT_RUN | 新项目两个独立节点已在独立工作树形成联合候选；待旧项目实码联合完成。 |
| T18 | NOT_RUN | 新项目接回、同步区域、清理及再次派发已跑；待汇总两路线。 |
| T19 | PASS | a2/a3 实际生成的项目升级完成。dry-run 文件哈希相同；冲突保留本地规则，审阅解决后再升级 0 动作；旧工作包与备份可恢复。增加、修订、废止见 `rule-evolution.json`。 |
| T20 | NOT_RUN | 已采集小改、复杂设计的轮次、耗时和 token，最终比较待登记。 |
| T21 | NOT_RUN | 固定 wheel、本地 Git 安装、pyz 均通过，见 `candidate-release-check.log`。等待固定的全量回归。 |
| T22 | NOT_RUN | 冷接手者已从仓库找到规范、技能、节点和回退，待补交付证据与独立复核。 |

a3 复用了基点写域、审查与规则升级保护及对应测试。旧工程调度入口由七个项目原生技能取代。改动来自 runtime、技能注册和项目模板，历史报告只作为输入。用户批准的两项架构与依赖裁决见 ADR 0026、0027。
