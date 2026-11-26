# Phase 4 计划：语言模板

- 状态：有效（用户 2026-11-25 确认）
- 更新：2026-11-25
- 负责：总包；任务包按 `AGENTS.md` 协作约定交给 `coder`，一次只派 1 个

## 结论

先做叠加机制（ADR 0021），再分别做 Python（ADR 0019）和 Node（ADR 0020）两个叠加层，最后在两个新项目上验收，并更新说明书。共 4 个任务包，按顺序做。

## 任务包

| 包 | 内容 | 依赖 | 验收 |
|---|---|---|---|
| P1 | 叠加机制：`init --lang/--slug`；清单记录 `lang` 与 `slug`；`upgrade`、`adopt` 按清单生成底座加叠加层；`node add` 渲染包名占位符（含目录名），并调用按语言分派的登记函数；`templates/lang/` 目录与同步检查 | 无 | 用测试叠加层验证：同路径覆盖、升级时三类规则不变、没有 `--lang` 时行为与现在逐字节一致；`--slug` 推不出时报错 |
| P2 | Python 叠加层：根 `pyproject.toml`（hatchling 包列表、pytest、ruff）、台账预登记、CI 工作流（按 SHA 固定）、节点模板（`src/{{包名}}/`、契约样例与 fake、测试）、根 `AGENTS.md` 命令；登记函数；`run_tests.py` 用 `uv run pytest` | P1 | `init --lang python`，再 `node add kernel` 与一个使用其契约的领域节点（含嵌套子节点）；测试、ruff、依赖检查、文档检查全部通过；单节点测试只跑该节点 |
| P3 | Node 叠加层：根 `package.json`（workspaces、脚本、`engines`）、`tsconfig.json`、`biome.json`、台账预登记、CI 工作流、节点模板（`package.json`、`src/index.ts`、契约样例与 fake、测试）；登记函数；`run_tests.py` 的 Node 分支与 JUnit 兼容；D003 扩展到 npm；`doctor` 检查 node 与 npm | P1 | 同 P2 的场景；`tsc --noEmit`、`biome ci` 通过；锁文件漂移被提交前检查拦截；需要联网的测试在没有网络时跳过并注明 |
| P4 | 验收与说明书：在 `~/devkit-pilot-p4-py/`、`~/devkit-pilot-p4-node/` 用 devkit 命令从 `init` 走到第一个节点交接，各由 Claude 与 Codex 无头施工一个节点；`devkit-manual` 更新用户手册与 Agent 说明书 | P2、P3 | 路线图 Phase 4 的退出标准：`devkit init --lang <语言>` 生成的项目直接跑通测试；X1 到 X3 标为已解决 |

## 不在 Phase 4 内

发布流水线与制品（Phase 5）；一个项目多语言；给已有项目加语言叠加层。

## 本地验收结果

两个新项目均从 `devkit init`、`node add`、骨架检查走到派发、交接和两级集成。表中数据来自集成后的试点 `main`。

| 试点与施工方 | 节点 | 集成提交 | 结果 |
|---|---|---|---|
| `~/devkit-pilot-p4-py/`，Claude | `domains/todo` | `54fc361` | 36 项通过，0 跳过 |
| `~/devkit-pilot-p4-node/`，Codex | `domains/todo` | `4ac32ac` | 逐例统计 6 项通过，0 跳过。TypeScript 与 Biome 检查通过 |

Node 试点首次合入 main 时，测试程序收到不支持的 `--ignore=modules/integration`，合并自动撤销。修复 `56d45c2` 在收集 Node 测试文件时排除指定路径。回归测试覆盖同前缀的兄弟节点仍参与合并检查、全量测试仍能发现失败的验收用例。试点通过 `devkit upgrade` 更新后，原集成命令通过。

另用两个新项目复核 X2、X3。两个节点保留同名测试文件，消费方通过包名导入内核的 fake。Python 和 Node 各有 4 项全量测试、2 项领域节点测试通过，均能在测试框架外导入并调用 fake。

devkit 自身在 `56d45c2` 运行 `python3 toolkit/scripts/run_tests.py`，376 项通过，0 失败、0 错误、0 跳过。阶段自检 `bash scripts/check.sh` 通过。
