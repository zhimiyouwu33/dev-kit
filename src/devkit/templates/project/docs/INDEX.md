# 文档总索引

用法：只读这张表，按「何时读」决定要不要打开某份文档。
路径相对仓库根目录。状态取值：`有效` / `草稿` / `过期`。新增、移动、删除文档时同步更新。

| 路径 | 一句话 | 何时读 | 状态 | 更新 |
|---|---|---|---|---|
| docs/manual/requirements-handoff.md | S1 台账与按需取件 | 查询、增量接力或独审候选需求时 | 有效 | 2026-11-30 |
| docs/manual/stage-projects.md | 五个独立项目的可复制说明、盲测和分档 | 配置网页试验或检查角色分工时 | 有效 | 2026-11-30 |
| docs/manual/design-readiness.md | 资料分段读取与五阶段设计审核 | 整理全局方案或按区续接时 | 有效 | 2026-11-30 |
| docs/research/README.md | 投递原件、展开整理与专题索引 | 收到外部资料时 | 有效 | {{日期}} |
| docs/engineering.md | 生效工程规范和设计参考 | 开始开发或评审改动时 | 有效 | 2026-11-26 |
| docs/STYLE.md | 文档与汇报的写法规范 | 写任何文档或向用户汇报前 | 有效 | {{日期}} |
| docs/NAMING.md | 目录、文件、分支、tag、提交的命名规范 | 新建任何目录或文件前 | 有效 | {{日期}} |
| toolkit/skills/research-digest/curation.md | 私有收件、分类与重大恢复 | 投递、找回或追溯历史时 | 有效 | 2026-11-27 |
| docs/manual/update.md | 固定来源更新与恢复 | 从旧 CLI 更新项目与区域时 | 有效 | 2026-11-27 |
| docs/manual/continuity.md | 冷接手、角色预算与双票接回 | 区域移交或同区两票协作时 | 有效 | 2026-11-27 |
| docs/manual/quickstart.md | 用户手册·教程：从零上手本产品 | 第一次使用本产品时 | 草稿 | {{日期}} |
| docs/manual/how-to.md | 用户手册·操作指南：按任务写步骤 | 要完成某个具体任务时 | 草稿 | {{日期}} |
| docs/manual/reference.md | 用户手册·参考：命令、配置、接口查表 | 查字段或命令时 | 草稿 | {{日期}} |
| docs/manual/explanation.md | 用户手册·原理说明：设计原因与概念 | 想知道为什么这样设计时 | 草稿 | {{日期}} |
| docs/agents/guide.md | Agent 说明书：本项目里怎么用 devkit 的检查、生成与技能 | Agent 开工前 | 有效 | {{日期}} |
| docs/agents/devkit-commands.md | devkit 全部子命令的用法与参数（由 devkit docs 生成） | 查 devkit 命令参数时 | 有效 | {{日期}} |
| docs/agents/skills.md | 技能与子 Agent 清单（由 devkit gen 生成） | 想知道有哪些技能、怎么手动调用时 | 有效 | {{日期}} |
| docs/tech-stack.md | 全项目技术选型台账、自研清单、否决候选 | 引入库或框架前；想知道某能力用了什么时 | 草稿 | {{日期}} |
| docs/architecture/00-overview.md | 全局目标、非目标、使用方式、约束 | 开始任何新任务前；判断需求是否在范围内 | 草稿 | {{日期}} |
| docs/architecture/tree.md | 拆分树、节点职责与依赖 | 确认自己负责哪个节点；要跨节点协作时 | 草稿 | {{日期}} |
| docs/diagrams/context.mmd | 系统上下文图 | 需要看系统与外部的关系时 | 草稿 | {{日期}} |
| docs/diagrams/containers.mmd | 节点依赖图（可由 tree.md 生成） | 需要看节点间依赖时 | 草稿 | {{日期}} |
| docs/decisions/ | 全局架构与选型决策记录（ADR） | 想知道某个选择的原因时 | 有效 | {{日期}} |
| contracts/ | 节点间契约 | 提供或调用跨节点接口前 | 草稿 | {{日期}} |
| release.lock | 当前发布由哪些节点的哪个版本组成 | 发布、回退、选择版本前 | 草稿 | {{日期}} |

## 节点索引
| 节点 | 入口索引 | 负责分支 |
|---|---|---|
| {{节点名}} | modules/{{节点名}}/INDEX.md | {{分支}} |
| docs/manual/upstream.md | 第三方资产的版本、接入与续维护 | 查询、验证或移交上游能力时 | 有效 | 2026-11-28 |
