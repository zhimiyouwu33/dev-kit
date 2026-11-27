# 0030. 执行方式与测试选择

- 状态：已采纳
- 更新：2026-11-27
- 负责：Kit 总包

所有者批准保留 Kit 现有工单、角色和测试程序。采用原有 pytest 与 Git 的定向能力，借用成熟方法完善拆票后的推荐。Matt diagnosing-bugs 先与现有方法做受控对照；正式纳入须有独立结果及所有者决定。适用于 Kit 与安装后的 Python、Node 项目。

## 技能与流程

| 固定来源 | 可复用的部分 | 代价与处置 |
|---|---|---|
| Matt implement、tdd、code-review | 短反馈循环、可观察的纵向行为、固定差异的规格与工程审核 | 后两项已有登记，直接复用。implement 要求每票收尾全量与评审，只借开发循环。 |
| Matt to-tickets、implement-spec | 验证结果、真实阻塞和渐进迁移；依赖就绪与最后统一接回 | 前者依赖上游 tracker，后者默认每票工作树、独立施工和合并者。沿用 Kit tasks 与实际授权。 |
| Matt handoff、writing-for-agents、ask-matt | 精简接手指针、按阶段比较上下文价值与冷启动成本 | 上游临时交接、tracker、经验阈值与现有持久交接不同。保留项目索引、固定票与会话停工记录。 |
| Matt diagnosing-bugs | 以真实反馈循环缩小问题，单变量验证猜想，修后回原入口 | 固定目录 3 件 10,083 字节，含可选 Bash 人工循环模板。先比较按需完整调用；暂缓登记。 |
| Superpowers writing-plans、executing-plans、subagent-driven-development | 用接口耦合、任务数和错误代价推荐。同会话连续执行或逐任务新施工者及双轴审核；同形小任务允许合组 | 两种路线都假定任务大体独立。强耦合先在 Kit 成组；专用计划目录、执行台账、树和重复审核会增加维护及上下文。借取判断方法。 |
| Superpowers systematic-debugging、verification-before-completion | 分层定位原始症状，先可证伪再改动，以执行证据支撑完成 | 诊断目录 11 件 40,842 字节并交叉引用其他技能；完成声明要求当前重新执行。对照复杂多进程案例，保留 Kit 的等价证据复用。 |

两组固定原件均 MIT。Matt v1.3.2、Superpowers v7.0.1 提交日分别为 2026-10-29、2026-10-21；取证时两库均有后继。读固定原件及相对资源，Kit 既有 22 个登记文件对固定上游和本地摘要均相符。磁盘字节不能换算为运行 Token。插件的真实触发、两宿主同题收益和长期费用留给验收。[Matt 固定原件](https://github.com/mattpocock/skills/tree/d1478fcb140db0b93c0c8df17bcfd311844749d0/skills) [Superpowers 固定原件](https://github.com/obra/superpowers/tree/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills) [Kit 既有登记](../../toolkit/upstream/mattpocock/SOURCE.md)

## 成熟程序及长周期交接

| 候选 | 适用性和限制 | 选择 |
|---|---|---|
| pytest 9.2.0，MIT，Kit 锁定，2026-10-27 发布 | nodeid、文件、目录、-k、-x、--maxfail、--durations 可经 runner 转发。--lf 依赖 cacheprovider，Kit 和 Python 模板默认关闭，优先从旧 JUnit 取真实 nodeid；Node 使用原生 node:test 的独立语法。 | 直接复用已有开发依赖及摘要。 |
| pytest-testmon 2.4.1，MIT，2026-11-26 发布 | Python ≥3.11，依赖 pytest 与 coverage，建立进程覆盖数据库。不能从 Python 执行轨迹推断所有文件、制品、外部进程和共享状态。 | 已在临时 venv 用真实模板反例验证漏选。仅可作为已有此工具的项目的建议输入，不能排除应测范围。 |
| Nx affected 24.1.0，MIT | Git 基点与项目依赖图计算下游任务。项目需 Node、Nx 工作区及完整声明的依赖和输入；Kit 没有 Nx 项目图。已有 Nx 项目可沿其配置验证，外部资源与动态关系须另核。 | 借影响传播的方法。Kit 的 Python/Node 模板保持原有命令，未运行 Nx。 |
| Git 2.53.0、diff、bisect run | 本机 Git 自带，GPLv2；可对已知好坏提交用确定性命令找首个退化，无法测试的提交返回 125。另查暂存、未暂存及未跟踪路径。仅在隔离检出二分。 | 直接复用。当前反例已有固定基点，本次未跑二分。 |
| Anthropic 长周期 Agent 工程实践，2025-11-26 | 依靠小步交付、可运行状态、进度指针与 Git 帮助后继恢复。文章作方法参考，没有引入 SDK 或专用状态库。 | 使用当前工单、Git、STATE、brief 和停工回执。 |

调研日期 2026-11-27。三方下载量、安全公告全量、Nx 在本项目的具体节时、文章代码再分发许可均未验证。仓外试验固定 Python 3.13.13、pytest 9.2.0、testmon 2.4.1、coverage 7.17.5。选型不改变 Kit 运行依赖；若未来项目已有完整依赖图且能用反例证明覆盖，可再评估。[pytest 用法](https://docs.pytest.org/en/stable/how-to/usage.html) [失败缓存](https://docs.pytest.org/en/stable/how-to/cache.html) [pytest-testmon 发布页](https://pypi.org/project/pytest-testmon/2.4.1/) [Nx affected](https://nx.dev/docs/features/ci-features/affected) [Nx 版本](https://registry.npmjs.org/nx/24.1.0) [Git bisect](https://git-scm.com/docs/git-bisect) [Anthropic 原文](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)

## 同一输入的对照

历史真实任务为 Python 3.14 命令参考漂移。独立调查者从 547d148 对照修复 8bfcf59，在同一输入上推演两种做法。原 tester 没给范围时跑全量；按推荐，一个写者连续处理复现、合法与拒绝调用和两份命令参考。先用 3.14 的 test_repo_command_reference_is_fresh 和 3.12 对照，再扩到源仓、目标模板与版本矩阵。该比较为纸面推演。上轮十二次参考检查保留原身份，本次未获两种执行方式的节时数字。

本轮另做程序实测。从 5640e43 导出 tests/test_template_sync.py、conftest.py、两份源规范及对应包内模板、toolkit/scripts 到空目录。隔离 venv 通过摘要入口运行 `python3 toolkit/scripts/run_tests.py --root . -- --testmon` 先建覆盖库，2 项通过。只在包内 docs/NAMING.md 末尾加一行，再运行同一命令，摘要为 0 项、退出 0。直接指定原用例 `tests/test_template_sync.py::test_convention_docs_match_template[docs/NAMING.md]`，产生 1 项真实断言失败、退出 1。试验只变更副本，证明自动选择能漏掉模板读依赖。

同一副本运行 `-- -k does_not_match_existing_tests`，a7 默认摘要显示「通过（没有测试）」退出 0，使用同解释器与 JUnit 的 --cmd 通路返回 pytest 原码 5。两种零用例有不同成因；退出 0 或单看数量均不足以签指定行为通过。无参空项目原有兼容有独立用例，改动须覆盖该控制组。原始命令、摘要和 JUnit 可在本机 /tmp/wk-execution-impact.gTnH2yLv/ 下查各轮 txt 及指向的日志。安装时 uv 回退到复制文件一次，未影响上述对照。验收时重建隔离输入，保留持久证据。
