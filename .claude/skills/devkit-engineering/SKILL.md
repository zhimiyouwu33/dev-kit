---
name: devkit-engineering
description: "为正在设计的模块接口选用深模块方法，为回归测试选用行为示例，或按指定范围提出局部架构改善。仅在该任务涉及对应设计问题时读详细原件。"
model: sonnet
effort: medium
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 工程设计

先读仓库根的 `docs/engineering.md`。派发任务采用其基点中的规范和参考；项目有效合同、写域、测试要求与角色预算优先。从根目录的 `toolkit/upstream/mattpocock/` 按问题选一项。

| 当前任务 | 读什么、产出什么 |
|---|---|
| 设计或简化接口 | 读 `codebase-design/SKILL.md`。列一个实际调用方需要掌握的顺序、状态或失败处理；用删除检验解释候选改动。涉及外部依赖才读同目录 DEEPENING.md。 |
| 成本较高的公共接口 | 按需读 DESIGN-IT-TWICE.md，在任务预算内比较备选，说明兼容、权限和测试代价。可串行比较，委派由当前任务决定。 |
| 回归测试 | 按需读 `tdd/tests.md` 或 `tdd/mocking.md`，用调用者可观察的结果和独立预期核对失败与成功。保留必要的底层、故障、并发和真实集成测试。 |
| 指定范围的架构诊断 | 读 `improve-codebase-architecture/SKILL.md` 的 Explore 小节。只看授权路径和直接调用者，交付候选、代码位置、原有行为、最小改动、测试与风险。图与实施各按具体委托进行。 |

例如，某层统一检查权限后转发调用，删去它会迫使多个入口分别鉴权，保留即可。只有能说明调用方收益或已发生维护问题时才建议增加抽象。术语沿用项目；日常修复按原流程交接。
