# {{项目名}}

{{一句话目标。写清楚做什么，不写怎么做}}

## 先读什么（按需，不要全读）
1. `docs/INDEX.md`：文档地图。先读索引，再按「何时读」只打开需要的文档
2. `docs/architecture/tree.md`：拆分树，确认你负责哪个节点
3. 进入 `modules/<节点>/` 后，以该节点的 `AGENTS.md` 为准（离文件最近的优先）

设计、施工和评审以仓库根的 `docs/engineering.md` 为工程规范，详细设计参考按需读取。

自然语言小修沿用当前工作或原票，用一句话说明安排和验证。拆票、派发、换写者或决定测试范围时，读 `docs/engineering.md` 的「执行建议」与「定向验证与诊断」。

## 命令
- 安装：`uv sync`
- 测试：`devkit test -- <受影响的测试路径>`。全量门禁用 `devkit test`
- 构建：`uv build`
- 检查：`uv run ruff check . && uv run ruff format --check .`
- 文档检查：`python3 toolkit/scripts/docs_lint.py`（提交前必须通过）

## 规则
- 只修改派发给本节点的写域。`contracts/` 只有总包能改，需要变更就写 `PROPOSAL.md`
- 新建任何目录或文件前，先查 `docs/NAMING.md`；常规资料按主题和本区既有索引自主组织，跨区与公共目录交责任人确认
- 写文档和汇报前，先看 `docs/STYLE.md`。汇报只写三段：结果、位置、需要用户决定的事，总共不超过 10 行
- 出现会改变行为的新需求：先在 `changes/<需求>/` 建 proposal 并告知用户，再改代码。typo 和不改行为的重构除外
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
