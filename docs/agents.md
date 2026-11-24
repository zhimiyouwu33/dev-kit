# 角色和技能调用

**角色表示责任，技能提供可选的方法，Agent 是一次任务的执行者。** root、area、task 从同一能力库按任务选择技能。单个会话可以完成实施和定向检查，独立复核可带同一候选或任务修订另行发起。

## 选择角色和上下文

**先确定负责的结果，再把最少的任务与证据交给执行者。** profile 是一小组推荐技能入口，任何角色都可按实际任务调用其他技能。

| 角色 | 工作入口 | 责任 |
| --- | --- | --- |
| `root` | 项目蓝图、区域索引、跨区合同 | 项目接入、区域协调、集成与发布验收 |
| `area` | `AREA.json`、区域入口、登记的合同 | 局部设计、路径和状态责任、区域验收 |
| `task` | `context` 输出、固定输入、最近检查点 | 有范围的实施、实际验证与交接 |

开工先读目标、验收、写入范围和约束。涉及公共合同时加载相关设计和依赖，续接时读取最近检查点，追溯时再读历史。跨区只读用于核实事实，写入按授权范围办理。

证据：[profile 资源](../workflowkit/resources/profiles.json)、[上下文与边界设计](design/design-v0.2.md)。

## 选择技能

**从触发情形选一个入口，遇到细节再读技能目录内的参考资料。** 先选本次任务需要的能力，有新的实质问题时再加载另一项。

| 触发情形 | 技能 | 输出 |
| --- | --- | --- |
| 接手仓库、增设或重新划分区域 | [项目接入](../workflowkit/resources/skills/workflow-project-intake/SKILL.md) | 项目和区域映射、基线、合同、检查入口 |
| 实施、续接或检查路径 | [区域实施](../workflowkit/resources/skills/workflow-area-work/SKILL.md) | 变更、真实验证、检查点或交接 |
| 更新决定、索引、图和入口 | [文档与项目记忆](../workflowkit/resources/skills/workflow-docs-memory/SKILL.md) | 原件更新、来源链接、待核事项 |
| 公共合同、状态归属或重大未知 | [设计复核](../workflowkit/resources/skills/workflow-design-review/SKILL.md) | 影响、反例、取舍或有界验证 |
| 形成或复核发布候选 | [发布复核](../workflowkit/resources/skills/workflow-release-review/SKILL.md) | 候选证据、人工签收或阻塞、回退条件 |

任务、交接、复核、发布与回退的简短记录格式可从[模板目录](../workflowkit/resources/templates/)选用。任务和候选的机器记录由对应 CLI 命令生成。

## 项目级安装与验证

**在目标项目安装所选客户端的技能目录，并把审阅过的绑定和资源纳入任务基线。** kit 为 Codex 写入 `.agents/skills/`，为 Claude Code 写入 `.claude/skills/`。通用执行者也可以直接读原始技能文件。

在已经接入的仓库根目录执行 `workflow-kit skills install --host codex` 或 `workflow-kit skills install --host claude`。任务创建后，用 `workflow-kit task context task-01` 读取重点资料，将 `task-01` 换成实际任务 ID。需要全新上下文时，启动客户端新会话并提供该输出。

标准入口只使用 `name` 和 `description` 两个必填字段，`name` 与父目录同名。角色映射放在独立的 `profiles.json`，实际宿主与 kit 摘要按任务固定。CLI 提供上下文和确定性检查，角色启动、权限和人工复核由执行者与所用宿主处理。

证据：[Agent Skills 规范](https://agentskills.io/specification)、[Codex 技能文档](https://learn.chatgpt.com/docs/build-skills)、[Claude Code 技能文档](https://code.claude.com/docs/en/skills)。
