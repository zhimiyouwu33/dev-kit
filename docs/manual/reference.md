# 参考

- 状态：有效
- 更新：2026-12-01
- 负责：devkit

按手头的任务选技能，或给独立助手分工。按项目实际采用的版本和技能选择入口。a24 起提供按需整理需求的方法，a25 起另提供需求分层树。已安装项目可用 `devkit skill list` 核对本项目的启用状态，再到宿主会话中调用。

## 生成的参考

| 内容 | 位置 | 生成方式 |
|---|---|---|
| 全部子命令的用法与参数 | [docs/agents/devkit-commands.md](../agents/devkit-commands.md) | `devkit docs` |
| 技能与子 Agent 清单 | [docs/agents/skills.md](../agents/skills.md) | `devkit gen` |

## 技能怎么选

技能是主会话可以采用的一套做事步骤。允许自动触发的技能，可以直接说出示例中的需求，也可以点名。仅手动触发的技能，须由用户明确选择。在 Codex 对话中输入 `$技能名 任务`，在 Claude Code 中输入 `/技能名 任务`。例如 `$devkit-split 按已确认蓝图起草拆分树`，在 Claude Code 写作 `/devkit-split 按已确认蓝图起草拆分树`。

### Kit 自带技能：允许自动触发

| 技能 | 什么时候用 | 可以直接这样说 |
|---|---|---|
| `devkit-requirements-tree` | 需求按抽象层级归位、核实覆盖或更新前版树 | “按这两版方案交一棵完整树。扫码是领域还是借还功能？请给原文和反例。” |
| `devkit-kickoff` | 新项目或重大设计，先弄清工作流程和约束 | “我们要做借还系统。先理清谁能借、谁收回，以及逾期怎么处理。” |
| `devkit-select-tech` | 决定自建还是复用已有方案 | “离线也要还书。比较能处理断网重试的成熟方案，说明取舍。” |
| `devkit-change-intake` | 新需求会改变现有规格、公共接口或写权 | “现在还要支持代还。请查影响哪些节点，起草提案给负责人确认。” |
| `devkit-add-node` | 已有拆分树，需要新增长期负责的节点 | “在现有树里增加借阅节点，列出要确认的接口和职责。” |
| `devkit-research-digest` | 收到文件或压缩包，需要保留来源并建立查找入口 | “整理刚投递的访谈，保留原件，把两位馆员说法不同的地方列出来。” |
| `devkit-diagram` | 要从固定设计或源码看清运行过程 | “按这个提交画还书流程，标出重复扫码的处理。” |
| `devkit-handoff` | 节点已完成施工，要把成果交给评审 | “整理借阅节点的交接，列出已跑用例和遗留问题。” |
| `devkit-manual` | 操作步骤、命令参数或技能入口改变 | “把新的材料投递步骤写进操作指南，让第一次用的人能照着做。” |
| `devkit-index-keeper` | 文档新增、移动或删除后，读者需要能找到它 | “指南已搬到新位置，请修正索引并检查链接。” |
| `devkit-release-notes` | 已验收的修复或新增需要向用户说明 | “按这两个提交之间已验收的修改，起草中文更新说明。” |
| `devkit-report-feedback` | 想记录具体问题或整理一条可上报的反馈 | “记一条本地反馈：断网后重试，没有看到原借阅回执。” |

### Kit 自带技能：仅手动触发

| 技能 | 适用场景与 Codex 调用示例 |
|---|---|
| `devkit-brownfield` | 接管已有代码时，输入 `$devkit-brownfield 在已授权副本还原借阅入口、数据归属和可复跑的基线`。 |
| `devkit-split` | 有候选蓝图时，输入 `$devkit-split 拆出可独立交付的节点，起草规格与契约供复核`。 |
| `devkit-spawn` | 拆分与派发已获准时，输入 `$devkit-spawn 为借阅节点准备独立工作树和启动提示`。 |
| `devkit-git` | 总包处理版本库事务时，输入 `$devkit-git 盘点已合入的施工分支，列出可清理项`。 |
| `devkit-accept` | 派发前起草验收用例，集成后实跑。例：`$devkit-accept 按借阅规格起草拒绝重复借出的验收用例，交我确认`。 |
| `devkit-integrate` | 节点通过评审后，输入 `$devkit-integrate 把已审借阅节点接回指定集成分支`。 |
| `devkit-release` | 验收已确认，准备发布时，输入 `$devkit-release 列出本次发布计划，等我确认`。 |
| `devkit-rollback` | 要恢复旧版本时，输入 `$devkit-rollback 预览借阅节点回到上一发布版会牵连哪些节点`。 |

### 随 Kit 提供的上游技能

这些技能保留上游名称。调用前在项目目录核对宿主选中的技能路径，特别是机器上装有同名副本时。涉及写文件、调用外部工具或委派时，按 [Agent 指南](../agents/guide.md#自然语言接手与方法选择)核对本次权限。

| 技能 | 触发 | 用途与示例 |
|---|---|---|
| `codebase-design` | 允许自动 | 讨论模块对调用者暴露什么。“还书逻辑分散在三个入口，帮我找一个可测试的模块接口。” |
| `grilling` | 允许自动 | 逐问澄清计划。“帮我追问这个离线借阅方案里还没定的取舍。” |
| `tdd` | 允许自动 | 用失败用例驱动实现。“先写一个重复扫码的失败用例，再改代码使它通过。” |
| `domain-modeling` | 仅手动 | 对齐业务术语。例：`$domain-modeling 对照项目术语表，厘清借阅单和馆藏副本的关系`。 |
| `grill-with-docs` | 仅手动 | 对照文档逐项追问并整理决定。例：`$grill-with-docs 按批准的设计逐项核对续借例外`。 |
| `improve-codebase-architecture` | 仅手动 | 扫描模块边界，用可视报告挑选值得深入的改进。例：`$improve-codebase-architecture 在获准的独立副本分析重复的规则判断`。 |
| `code-review` | 仅手动 | 对照规范和批准规格检查一段差异。例：`$code-review 对照借阅 SPEC 审查从派发提交到当前提交的改动`。 |

## 子 Agent 怎么委派

子 Agent 是主会话可委派的独立助手。技能的自动或手动设置只决定技能怎样启动。委派时说出角色、输入、允许做的事和要交回的结果。Claude Code 提供下列前三个角色，Codex 提供全部五个；使用前核对当前宿主已加载的配置。生成清单的子 Agent 标题目前只提到 Codex 用户级配置，可信项目也可按[项目专用入口](update.md#项目专用入口a10)采用角色。

| 角色 | 可以交给主会话的任务 |
|---|---|
| `devkit-reviewer` | “请独立评审这个固定提交，按需求和借阅规格只读核查，列出需修订的地方。” |
| `devkit-tester` | “请测试员在这份检出运行已选的借阅用例，交回退出码、计数和日志位置。” |
| `devkit-doc-keeper` | “请文档员在批准的文档范围内更新索引和工作状态，修复命名问题并复查。” |
| `devkit-diagrammer` | “请绘图助手按固定提交画出借还顺序，交回图源、依据和无法确定的步骤。” |
| `devkit-feedback` | “请反馈助手仅整理我指定的这条反馈，建议归属，给我中文草稿审阅。” |

## 配置文件 toolkit/agents.toml

这是技能、子 Agent 与档位的唯一事实来源。修改后运行 `devkit gen`。

| 位置 | 字段 | 含义 |
|---|---|---|
| `[tiers.<档位>]` | `claude`、`codex` | 档位 `light`、`standard`、`deep` 对应的 `model` 与 `effort`；`model` 留空表示沿用默认 |
| `[dispatch]` | `node_tier` | Codex 节点施工档位，缺省为 `standard`。派发命令读取实际施工提交中的配置 |
| `[subagents.<名字>]` | `codex_effort` | 单独指定该角色的 Codex 思考深度；模型继续使用角色档位 |
| `[skills.<名字>]` | `tier` | 该技能使用的档位 |
| `[skills.<名字>]` | `invoke` | `auto` 允许模型自动触发；`manual` 只由用户手动调用 |
| `[skills.<名字>]` | `source` | `devkit` 为自带，只能停用；`upstream` 为固定来源的上游技能，也只能停用；`project`（缺省）为项目自有，可删除 |
| `[skills.<名字>]` | `enabled` | 缺省 `true`；`false` 不生成适配文件，源文件保留 |
| `[skills.<名字>]` | `fork` | Claude 端在隔离的子上下文里运行 |
| `[subagents.<名字>]` | `source`、`tier` | 与技能同义 |
| `[subagents.<名字>]` | `tools` | Claude Code 角色工具列表 |
| `[subagents.<名字>]` | `description` | 触发说明；提示词在 `toolkit/agents/<名字>.md` |

## 文件分类

文件分 managed、merge、scaffold 三类，决定升级时的处理方式，定义见 [ADR 0017](../decisions/0017-define-file-classes-and-upgrade.md)。

外部依赖已选定后，查询版本、导出、离线接入及接回后继见[技术资产](upstream.md)。
