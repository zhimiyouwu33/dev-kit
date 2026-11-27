# 技能与子 Agent 清单

<!-- 由 devkit gen 生成，不要手改；请修改 toolkit/agents.toml 与 toolkit/ 下的源文件 -->

本项目当前启用的技能与子 Agent；技能在 Claude Code 里用 `/名字` 启动，在 Codex 里用 `$名字` 启动。

## 技能

| 名字 | 来源 | 触发 | 档位 | Claude 用法 | Codex 用法 | 说明 |
|---|---|---|---|---|---|---|
| devkit-split | devkit | 只许手动 | deep | /devkit-split | $devkit-split | 根据已确认的项目全局设计，把项目拆成若干独立区域（节点），生成拆分树、节点间契约草案和各节点 SPEC，供每个节点由独立 Agent 在独立 worktree 中施工。 |
| devkit-spawn | devkit | 只许手动 | light | /devkit-spawn | $devkit-spawn | 按拆分树为节点创建独立分支和 worktree，并生成该节点 Agent 的启动提示。 |
| devkit-git | devkit | 只许手动 | light | /devkit-git | $devkit-git | 提交、合并、同步主线、打 tag、准备推送、清理已合并分支。 |
| devkit-select-tech | devkit | 自动 | standard | /devkit-select-tech | $devkit-select-tech | 技术选型调研，复用优先。 |
| devkit-change-intake | devkit | 自动 | standard | /devkit-change-intake | $devkit-change-intake | 把新需求落成文档。 |
| devkit-report-feedback | devkit | 自动 | light | /devkit-report-feedback | $devkit-report-feedback | 用户要求记一下 Kit 使用问题、反馈建议或上报 Issue 时使用。 |
| devkit-manual | devkit | 自动 | standard | /devkit-manual | $devkit-manual | 维护说明书。 |
| devkit-index-keeper | devkit | 自动 | light | /devkit-index-keeper | $devkit-index-keeper | 维护文档索引。 |
| devkit-diagram | devkit | 自动 | light | /devkit-diagram | $devkit-diagram | 生成或更新架构图和流程图。 |
| devkit-research-digest | devkit | 自动 | light | /devkit-research-digest | $devkit-research-digest | 收到文件、资料目录或压缩包，或用户要求整理收件时使用。 |
| devkit-brownfield | devkit | 只许手动 | standard | /devkit-brownfield | $devkit-brownfield | 从指定存量项目恢复可信施工蓝图。 |
| devkit-kickoff | devkit | 自动 | standard | /devkit-kickoff | $devkit-kickoff | 启动一个新项目：先与用户讨论全局设计，写成 docs/architecture/00-overview.md，再把 Agent 入口规则写进 AGENTS.md，最后交给 devkit-split 拆分。 |
| devkit-add-node | devkit | 自动 | standard | /devkit-add-node | $devkit-add-node | 项目已有拆分树后新增一个节点（领域、外壳、横切等）：运行 devkit node add，补 SPEC 与契约草案，把拆分树状态改回待确认并请用户确认。 |
| devkit-handoff | devkit | 自动 | light | /devkit-handoff | $devkit-handoff | 节点施工结束时补齐 HANDOFF.md 与 CHANGELOG.md，并运行 devkit handoff 检查到「可评审」为止。 |
| devkit-accept | devkit | 只许手动 | standard | /devkit-accept | $devkit-accept | 验收。 |
| devkit-integrate | devkit | 只许手动 | standard | /devkit-integrate | $devkit-integrate | 节点评审通过后，提交并自下而上合并到区域集成分支，必要时再并入 main。 |
| devkit-release-notes | devkit | 自动 | light | /devkit-release-notes | $devkit-release-notes | 登记已验收的修复与新增，按固定提交范围整理中文版本说明，或手动准备发布页草稿。 |
| devkit-release | devkit | 只许手动 | standard | /devkit-release | $devkit-release | 发布：确认验收已通过，运行 devkit release 看计划，得到用户明确同意后才正式发布，并准备推送。 |
| devkit-rollback | devkit | 只许手动 | standard | /devkit-rollback | $devkit-rollback | 把某个节点回退到之前发布的版本。 |
| codebase-design | upstream | 自动 |  | /codebase-design | $codebase-design | Shared vocabulary for designing deep modules. Use when the user wants to design or improve a module's interface, find deepening opportunities, decide where a seam goes, make code more testable or AI-navigable, or when another skill needs the deep-module vocabulary. |
| improve-codebase-architecture | upstream | 只许手动 |  | /improve-codebase-architecture | $improve-codebase-architecture | Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick. |
| domain-modeling | upstream | 自动 |  | /domain-modeling | $domain-modeling | Build and sharpen a project's domain model. Use when discussing codebase terminology, writing or editing a GLOSSARY.md, or recording or editing an ADR. |
| grill-with-docs | upstream | 只许手动 |  | /grill-with-docs | $grill-with-docs | A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go. |
| grilling | upstream | 自动 |  | /grilling | $grilling | Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases. |
| tdd | upstream | 自动 |  | /tdd | $tdd | Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests. |
| code-review | upstream | 只许手动 |  | /code-review | $code-review | Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes: Standards (does the code follow this repo's documented coding standards?) and Spec (does the code match what the originating issue/spec asked for?). Runs both reviews in parallel sub-agents and reports them side by side. Use when the user wants to review a branch, a PR, work-in-progress changes, or asks to \"review since X\". |

## 子 Agent（仅 Claude Code 与 Codex 用户级配置）

| 名字 | 来源 | 档位 | 说明 |
|---|---|---|---|
| devkit-reviewer | devkit | deep | 独立审核固定需求、专业方案或节点交付。按风险回查原始来源、真实入口、写者、验收和工程约束，只读并报告修订范围。 |
| devkit-doc-keeper | devkit | light | 文档维护员：更新 INDEX.md、memory/STATE.md、memory/journal，运行文档检查并修复命名和索引问题。一轮工作结束前，或批量新增文档后使用。 |
| devkit-tester | devkit | light | 测试员：运行测试并只回报摘要（不超过 15 行），失败时只读失败位置并分类为代码、测试、环境或偶发。需要跑测试时使用，主会话不要直接运行测试。只读，不修改文件，不修复。 |
| devkit-diagrammer | devkit | standard | Codex 专职绘图助手。按用户或已授权工作包的要求，根据固定的源码或设计生成、更新和核查 Mermaid 或离线 Archify HTML，回传图源、证据和未知项。 |
| devkit-feedback | devkit | light | 整理单条明确委派的 Kit 或业务反馈，建议归属并生成中文草稿。发送由反馈命令按权限执行。 |
