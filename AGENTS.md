# devkit（工作名）

一个面向不同软件项目、可独立安装、可版本化升级的开发工具包：统一底座、总包与领域协作、可复用 Agent 技能、从需求到回退的完整工作流，Claude Code 与 Codex 通用。

你是接手开发的 Agent。当前阶段见 `docs/progress.md`。

## 工作入口

遇到“是不是最新”“有新候选吗”“帮我升级 Kit”或“另一项目要更新吗”，先从项目专用入口核实实际版本，按 docs/manual/update.md 做只读版本发现。旧 CLI 缺少发现命令时，用可信 Kit 检出或独立控制槽查询；原项目绑定与模板采用分别核实。 已采用日常入口的项目每次升级须按更新手册核对原绑定、完成模板检查、获准切换，再从新终端与新会话核验 devkit、rtk proxy devkit 和 doctor。在途任务沿原派发程序。

维护 Kit 自身的版本任务完成、准备提交、推送或发布时，先查 docs/manual/release.md 的当前阶段和门禁。

路径和写域已知时直接查目标与适用约束。需查找资料时用 `docs/INDEX.md`。接手阶段工作时从 `docs/progress.md` 和固定派发记录定位需求、方案和前置成果。

已授权、同一写域且预期由现有契约覆盖的小修沿用当前工作或原票，记录目标、实际改动和定向验证。新需求、公共契约或授权变化交责任人确认。复杂任务、拆票和移交按派发基点查 `docs/engineering.md` 的适用条目。

自然语言接手或重大设计按 `docs/agents/guide.md` 导航。被问到“如何划分”时按 kickoff 做只读咨询：把功能放回原业务结果和父级责任，每个建议独立的争议项列出并入替代、独立依据、会改选的事实；给各项已承诺结果的原文定位。

按任务选用 TDD。现有 SPEC 或工单明确的接口和验收可直接作为测试边界，未知或变化时确认。

## 命令
- 检查接手包与种子：`bash scripts/check.sh`
- 文档检查：`python3 toolkit/scripts/docs_lint.py --strict`
- 重新生成适配文件：`python3 toolkit/scripts/gen_adapters.py`
- 开发环境：`uv sync`
- 测试：直接运行 `python3 toolkit/scripts/run_tests.py` 生成 JUnit 和摘要。需要独立判断时，把固定提交、命令、失败用例和日志位置交给测试员。不要直接运行 `pytest` 把原始输出读进主会话
- 依赖检查：`python3 toolkit/scripts/deps_check.py`（提交前自动运行）
- 构建：`uv build`（轮子与源码包）
- 说明书：用户手册 `docs/manual/`，Agent 说明书 `docs/agents/guide.md`；命令参考用 `uv run devkit docs` 生成，叙述由 `devkit-manual` 技能维护

## 目录说明
- `seed/toolkit-template/`：种子，一个完整的目标项目模板。**只读参照，不要在里面开发**
- `toolkit/scripts/` 是 `src/devkit/runtime/` 的副本（ADR 0016），不要直接改：改 runtime 后运行 `uv run devkit vendor`
- `.claude/`、`.agents/`、`toolkit/generated/` 由 `uv run devkit gen` 从 `toolkit/skills/`、`toolkit/agents/`、`toolkit/agents.toml` 生成，不要直接改
- 新代码放 `src/`（Phase 1 建立），测试放 `tests/`。`tests/` 测试的是种子副本与 `toolkit/scripts/`

## 规则
- 接手阶段工作若有未决问题，查 `docs/requirements/open-questions.md` 和 `docs/progress.md`，只确认仍影响本次范围或验收的决定
- 每个阶段达到 `docs/roadmap.md` 的退出标准后，向用户汇报并等确认，再进入下一阶段
- 新需求按项目约定落档，确认后更新 `docs/requirements/requirements.md`，再按批准范围改代码
- 新建目录或文件前查 `docs/NAMING.md`。起草文档或调整结构、风格时参照 `docs/STYLE.md`。按 docs/STYLE.md 收尾，说明已验、阻断及有价值的下一步。
- 改依赖的顺序：`devkit-select-tech` 调研、用户确认、登记 `docs/tech-stack.md`，最后才改清单；未登记的依赖会被提交前检查拦截
- 引入任何库、框架或工具前，先用 `devkit-select-tech` 技能调研，经用户确认后写 ADR 并登记 `docs/tech-stack.md`。`product-architecture.md` 里的技术倾向没有调研过，不能直接照用
- Claude Code 与 Codex 的行为不要凭记忆写进文档。先实测，结果记入 `docs/design/compatibility.md`
- 新增、移动、删除文档，同步更新所在目录的 `INDEX.md`
- 阶段状态或交付事实变化时更新 `docs/progress.md`，提交前运行 `bash scripts/check.sh`

## 协作约定（用户 2026-11-24 确认）
- 总包负责阶段设计、公共契约、拆票、审查、提交接回和汇报。施工方在批准写域实现，独立评审和验证由其他会话承担。
- 是否委派取决于风险、复杂度、上下文、成本与独立性。约 50 行或 2 个文件仅供估算。研究可由当前宿主的可用能力取证；短测试可用摘要入口。
- 模型偏好、能力档位及同宿主替代由固定基点的 `toolkit/agents.toml` 管理。用 `devkit role node` 或已登记角色名查配置。额度不足时仅使用获准且预算内的替代；报告实际使用的宿主、模型、思考深度及未测项目。
- 任务包写明：目标、允许改的文件、接口、验收测试、命令、不做什么；同一包失败两次收回重拆
- 同时施工的子 Agent 一次只派 1 个（用户 2026-11-25 确认，避免撞用量上限）；推送在阶段结束时批量进行，推前询问

## 禁止
- 在 `seed/` 里修改
- 静默覆盖用户文件（升级机制的红线）
- 把大段资料或日志贴进文档
