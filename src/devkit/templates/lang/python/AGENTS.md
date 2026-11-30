# {{项目名}}

{{一句话目标。写清楚做什么，不写怎么做}}

## 工作入口

遇到“是不是最新”“有新候选吗”“帮我升级 Kit”或“另一项目要更新吗”，先从项目专用入口核实实际版本，按 docs/manual/update.md 做只读版本发现。旧 CLI 缺少发现命令时，用可信 Kit 检出或独立控制槽查询；用项目原启动器的 doctor 核对绑定，按 manifest 核对模板采用。共享 CLI 的策略只适用于共享更新，项目自身跟踪策略缺少依据时报告未知。 已采用日常入口的项目每次升级须按更新手册核对原绑定、完成模板检查、获准切换，再从新终端与新会话核验 devkit、rtk proxy devkit 和 doctor。在途任务沿原派发程序。

路径和写域已知时直接查目标与适用约束。需查找资料时用 `docs/INDEX.md`；需定位负责节点时查 `docs/architecture/tree.md`，进节点后读最近的 `AGENTS.md`。

已授权、同一写域且预期由现有契约覆盖的小修沿用当前工作或原票，记录目标、实际改动和定向验证。新需求、公共契约或授权变化沿 `devkit-change-intake` 交责任人确认。复杂任务、拆票和移交按派发基点查 `docs/engineering.md` 的适用条目。

自然语言接手或重大设计按 `docs/agents/guide.md` 导航。被问到“如何划分”时按 kickoff 做只读咨询：把功能放回原业务结果和父级责任，每个建议独立的争议项列出并入替代、独立依据、会改选的事实；给各项已承诺结果的原文定位。

按任务选用 TDD。现有 SPEC 或工单明确的接口和验收可直接作为测试边界，未知或变化时确认。

## 命令
- 安装：`uv sync`
- 测试：`devkit test -- <受影响的测试路径>`。全量门禁用 `devkit test`
- 构建：`uv build`
- 检查：`uv run ruff check . && uv run ruff format --check .`
- 文档检查：`python3 toolkit/scripts/docs_lint.py --strict`（提交前必须通过）

## 规则
- 只修改派发给本节点的写域。`contracts/` 只有总包能改，需要变更就写 `PROPOSAL.md`
- 新建任何目录或文件前，先查 `docs/NAMING.md`；常规资料按主题和本区既有索引自主组织，跨区与公共目录交责任人确认
- 起草文档或调整结构、风格时参照 `docs/STYLE.md`。按 docs/STYLE.md 收尾，说明已验、阻断及有价值的下一步。
- 需要引入新的库、框架或自研一项通用能力之前，先查 `docs/tech-stack.md`；没有登记的，用 `select-tech` 技能调研，复用优先，经用户确认后再动手
- 不读 `research/raw/` 与 `research/extracted/`，只读 `research/notes/`；要看原文时按 `SOURCE.md` 指路
- 新增、移动、删除文档，必须同步更新所在目录的 `INDEX.md`
- 普通资料收件以获准的本区回执、摘要和索引结束。施工任务结束前在写域内更新 `memory/STATE.md`；节点交付时写 `HANDOFF.md`
- 不要自行合并到上级分支，交给总包

角色、能力档位与同宿主替代在 `toolkit/agents.toml`。从固定派发提交读取适用规范，按任务风险、上下文、成本及独立性决定是否委派。第二个会话默认只读，原写者确认停工后再显式移交。

## 禁止
- 依赖兄弟节点的内部实现
- 修改 SPEC 里的验收标准
- 把大段资料、日志、压缩包内容贴进本文件或任何文档
