# 全流程：从需求到回退

- 状态：有效
- 更新：2026-11-25
- 图见 `flow-lifecycle.mmd`

## 结论

14 个阶段都已有「技能加命令」支持（2026-11-25，Phase 3 完成 P1 到 P5）。命令负责确定性的检查与改动，技能负责判断与向用户确认；各阶段的门禁不变。

空目录用 `devkit init` 安装底座，已有源码用 `devkit adopt`；准备好底座再走下列步骤。

## 阶段表

状态取值：已有（命令或技能已提供）、部分、缺口。

| 序号 | 阶段 | 做什么 | 现有支持 | 门禁 | 状态 |
|---|---|---|---|---|---|
| 1 | 讨论 | 和用户讨论全局设计 | `kickoff` 第 1 步 | 用户确认设计定稿 | 已有 |
| 2 | 选型 | 对每项通用能力调研现成方案 | `select-tech`、`tech-stack.md` | 用户确认后才添加依赖 | 已有（未验证） |
| 3 | 设计落档 | 把结论写成 `00-overview.md` | 模板、`kickoff` 第 2 步 | 用户确认 | 已有 |
| 4 | 初始化 | 空项目讨论后再运行 Agent 的 init，生成很短的入口文件 | `kickoff` 第 3 步，按需运行宿主初始化 | 入口文件不超过 80 行 | 已有 |
| 5 | 拆分 | 粗拆第一层，写 tree.md 和契约草案 | `split`、`add-node`、`devkit node add`、`devkit tree` | 用户确认拆分树 | 已有 |
| 6 | 骨架 | 内核真实实现，各节点放符合契约的空壳，端到端跑通 | `devkit skeleton check` | 骨架通过后才能派发 | 已有 |
| 7 | 派发 | 每个节点建分支和 worktree，生成启动提示 | `spawn`、`devkit spawn`、`accept`（派发前起草验收测试） | 树已确认、工作区干净 | 已有 |
| 8 | 施工 | 节点 Agent 在自己目录里开发，需求变更先落档 | 节点骨架、`change-intake` | 契约不能自改，写提案 | 已有（未验证） |
| 9 | 交接 | 节点写 HANDOFF.md，更新 CHANGELOG | `handoff`、`devkit handoff` | 文档检查通过 | 已有 |
| 10 | 评审 | 对照验收标准、契约、风格评审 | `reviewer` 子 Agent | 结论为通过或有条件通过 | 已有（未验证） |
| 11 | 集成 | 自下而上合并：节点 → 区域 → main | `integrate`、`devkit git checkpoint`、`devkit git integrate` | 区域集成测试通过 | 已有 |
| 12 | 验收 | 集成节点跑端到端用例 | `accept`、`run_tests.py` | 全部通过，人工确认 | 已有 |
| 13 | 发布 | 更新 release.lock，打节点 tag，写变更记录 | `release`、`devkit release` | 验收通过，人工确认 | 已有 |
| 14 | 回退 | 把清单里某节点指回上一个 tag，重新验收 | `rollback`、`devkit rollback` | 重新验收通过 | 已有 |

另外两个入口没有覆盖：新增节点或领域（`add-node`），以及接入已有项目（`adopt`）。

## 需要补的命令与技能

| 命令 | 技能 | 对应阶段 |
|---|---|---|
| `devkit init`、`devkit adopt` | `kickoff` | 4 |
| `devkit skeleton` 或技能引导 | `skeleton` | 6 |
| `devkit node add` | `add-node` | 5、扩展 |
| `devkit integrate` | `integrate` | 11 |
| `devkit accept` | `accept` | 12 |
| `devkit release` | `release` | 13 |
| `devkit rollback` | `rollback` | 14 |
| `devkit handoff` | `handoff` | 9 |

命令负责确定性的部分（检查、改清单、打 tag），技能负责需要判断的部分（评审、解释失败原因）。
