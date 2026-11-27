# devkit（工作名）

一个面向不同软件项目、可独立安装、可版本化升级的开发工具包：统一底座、总包与领域协作、可复用 Agent 技能、从需求到回退的完整工作流，Claude Code 与 Codex 通用。

你是接手开发的 Agent。当前阶段见 `docs/progress.md`。

## 先读什么（按顺序，之后按需）
1. `docs/INDEX.md`：文档地图，按「何时读」按需打开
2. `docs/requirements/requirements.md`：要做什么，每条需求有编号和验收
3. `docs/design/solution-overview.md`、`docs/design/product-architecture.md`：方案与目标产品
4. `docs/roadmap.md`、`docs/progress.md`：阶段与进度
5. `docs/design/seed-status.md`：种子已经有什么、哪些没验证

设计、施工和评审以仓库根的 `docs/engineering.md` 为工程规范，详细设计参考按需读取。

自然语言小修沿用当前工作或原票，用一句话说明安排和验证。拆票、派发、换写者或决定测试范围时，读 `docs/engineering.md` 的「执行建议」与「定向验证与诊断」。

## 命令
- 检查接手包与种子：`bash scripts/check.sh`
- 文档检查：`python3 toolkit/scripts/docs_lint.py`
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
- 开工前先把 `docs/requirements/open-questions.md` 里的问题用选择题问用户；没回答的按默认值推进并记录
- 每个阶段达到 `docs/roadmap.md` 的退出标准后，向用户汇报并等确认，再进入下一阶段
- 需求有变化：先改 `docs/requirements/requirements.md` 并告知用户，再改代码
- 新建任何目录或文件前查 `docs/NAMING.md`；写文档和汇报前看 `docs/STYLE.md`。汇报只写：结果、位置、需要用户决定的事，不超过 10 行
- 改依赖的顺序：`devkit-select-tech` 调研、用户确认、登记 `docs/tech-stack.md`，最后才改清单；未登记的依赖会被提交前检查拦截
- 引入任何库、框架或工具前，先用 `devkit-select-tech` 技能调研，经用户确认后写 ADR 并登记 `docs/tech-stack.md`。`product-architecture.md` 里的技术倾向没有调研过，不能直接照用
- Claude Code 与 Codex 的行为不要凭记忆写进文档。先实测，结果记入 `docs/design/compatibility.md`
- 新增、移动、删除文档，同步更新所在目录的 `INDEX.md`
- 每次结束前更新 `docs/progress.md`，提交前运行 `bash scripts/check.sh`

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
