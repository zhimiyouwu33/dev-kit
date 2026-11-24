# 业界现状调研

- 状态：有效（检索日期 2026-11-24 或更早；星标数等易变数字故意没有记录）
- 更新：2026-11-24
- 结论：规范层、规则文件、技能、hooks、文档即代码都有成熟方案，应复用思路；但没有查到把「拆分树、每节点独立 worktree 加 Agent、契约与版本清单、跨两家工具」整合在一起的现成方案，这是本项目的差异点

## 可复用的现成项目

| 项目 | 提供什么 | 本项目借鉴什么 | 链接 |
|---|---|---|---|
| GitHub Spec Kit | 规范驱动开发工具包，`specify init` 初始化，流程为 constitution、specify、plan、tasks，支持 30 多种 Agent，有扩展机制，社区扩展里有用子 Agent 委派来减少上下文污染的编排扩展 | 初始化与升级的形态；扩展与版本化 | https://github.github.com/spec-kit/ |
| OpenSpec | 轻量规范层：`specs/` 放当前行为，每次变更在 `changes/` 下有 proposal、delta、tasks，完成后归档；`openspec init` 为多种 Agent 安装技能与命令 | 节点内 `changes/` 的结构与归档流程 | https://github.com/Fission-AI/OpenSpec |
| BMAD-METHOD | 多角色 Agent 与工作流，`npx bmad-method install` 安装，按规模自适应 | 角色分工思路；安装体验。它按角色分，不按区域分 | https://github.com/bmad-code-org/BMAD-METHOD |

建议：不要重写规范层。需求变更流程沿用 OpenSpec 的思路。拆分、派发、契约、版本清单、跨工具适配和强制机制是本项目自己的部分。

## 规则文件与技能

| 主题 | 要点 | 链接 |
|---|---|---|
| AGENTS.md | 开放的「给 Agent 的 README」格式，离被编辑文件最近的优先，Codex 等广泛支持 | https://agents.md/ |
| CLAUDE.md 最佳实践 | 用 `/init` 生成起始版本，之后持续迭代；已有文件时 `/init` 会审查并给出改进建议 | https://claude.com/resources/articles/using-claude-md-files |
| 新版交互式 `/init` | 用环境变量 `CLAUDE_CODE_NEW_INIT=1` 启用，改为向开发者提问；实验功能，行为以本机版本为准 | 二手来源，需以官方为准 |
| Claude Code 技能 | `SKILL.md` 的 frontmatter 加正文，三层渐进披露，正文建议不超过 500 行 | https://code.claude.com/docs/en/skills |
| Codex 技能 | 同样的 `SKILL.md`，仓库内放 `.agents/skills`，渐进披露 | https://developers.openai.com/codex/skills |

## hooks、子 Agent、worktree、配置

| 主题 | 要点 | 链接 |
|---|---|---|
| Claude Code hooks | 在 `.claude/settings.json` 配置，PostToolUse 等事件，退出码 2 的语义因事件而异 | https://code.claude.com/docs/en/hooks |
| Codex hooks | `hooks.json` 或 `config.toml`，项目内 hooks 需信任，用 `/hooks` 审查 | https://developers.openai.com/codex/hooks |
| Claude Code 子 Agent | frontmatter 可指定 `model`、`tools`，描述决定自动委派 | https://code.claude.com/docs/en/sub-agents |
| Claude Code worktree | 并行会话各用独立 worktree，隔离文件修改 | https://code.claude.com/docs/en/worktrees |
| Codex 配置 | `model_reasoning_effort`、profile 文件（实验功能） | https://developers.openai.com/codex/config-advanced |

## 架构与文档方法

| 主题 | 要点 | 链接 |
|---|---|---|
| 模块化单体与垂直切片 | 模块化单体回答「系统怎么拆成模块」，不规定模块内部结构，所以各模块内部可以不同；垂直切片是模块内部组织的一种选择 | https://www.milanjovanovic.tech/blog/where-vertical-slices-fit-inside-the-modular-monolith-architecture |
| ADR 与 MADR | Markdown 格式的架构决策记录标准 | https://github.com/adr/madr |
| C4 模型与 ADR 结合 | 上下文、容器、组件、代码四层；图和模型放在代码仓库里便于追踪变化，配合 ADR 记录原因 | https://pragarchitect.github.io/architecture-as-code-java-magazine/ |
| Mermaid 作为文档图标准 | 有公司把图统一为 Mermaid 文本并放进仓库 | https://contributing.bitwarden.com/architecture/adr/adopt-mermaid-diagram-standard |

## 未覆盖与风险

- 没有逐项试用这些项目，只读了文档与介绍页；借鉴前应实际试装一次
- 链接里的二手文章只作线索
- 两家工具的相关特性仍在快速变化，见 `docs/design/compatibility.md`
