# Claude Code 与 Codex 兼容性矩阵

- 状态：草稿（事实来自 2026-11-25 的网络检索，尚未实测）
- 更新：2026-11-25
- 用法：两家工具变化很快。每次动适配层前，先核对这张表，实测后把「实测」列改为日期和结果

## 结论

规则文件、技能、hooks 两家都有对应机制，但文件位置、字段和强制程度不同。适配层必须薄，规则只维护一份。技能里的模型和思考深度只有 Claude Code 能指定。

## 矩阵

| 项 | Claude Code | Codex | 实测 |
|---|---|---|---|
| 规则文件 | 读 `CLAUDE.md`。新版在目录里没有 `CLAUDE.md` 时回退读 `AGENTS.md`；`@AGENTS.md` 导入在各版本都可用 | 读 `AGENTS.md`，离被编辑文件最近的优先 | 未实测 |
| 嵌套规则文件 | 启动时拼接祖先目录的文件；子目录的文件在读到该目录里的文件时才加载 | 构建指令链时按目录逐层拼接 | 未实测 |
| 规则文件体积 | 无明确上限，但越长越容易被忽略 | 默认 32 KiB 上限，可调 | 未实测 |
| 技能位置 | `.claude/skills/<名>/SKILL.md` | 仓库内 `.agents/skills`，从当前目录向上扫描到仓库根 | 未实测 |
| 技能加载 | 启动时只加载名称和描述，触发后才读正文 | 同样的渐进披露；初始列表最多占上下文的 2% 或 8000 字符，描述会被缩短 | 未实测 |
| 技能指定模型与思考深度 | frontmatter 有 `model`、`effort`；据资料 `effort` 只在斜杠命令手动触发时生效 | 不支持，技能格式只有 `name` 和 `description` 是通用字段 | 未实测 |
| 技能只允许手动 | `disable-model-invocation: true` | 无强制手段，只能在描述里约束 | 未实测 |
| 子 Agent | `.claude/agents/*.md`，可指定 `model`、`tools`，也有 `effort` 字段 | 本工具包未生成；Codex 另有 `[agents]` 配置，未研究 | 未实测 |
| hooks 位置 | `.claude/settings.json` | `<仓库>/.codex/hooks.json` 或 `config.toml` 内联 | 未实测 |
| hooks 信任 | 无此要求 | 项目内 hooks 只在项目 `.codex/` 层被信任时加载，用 `/hooks` 审查 | 未实测 |
| PostToolUse 退出码 2 | 把标准错误回传给模型（工具已执行完） | 未确认同样语义 | 未实测 |
| SessionStart 注入上下文 | 通过 `additionalContext` | 文档提到 `additionalContext`，格式未核对 | 未实测 |
| 全局切换思考深度 | 会话内切换 | `model_reasoning_effort`，取值 minimal、low、medium、high、xhigh | 未实测 |
| profile | 无 | `~/.codex/<名>.config.toml` 加 `--profile`；实验功能，IDE 扩展不支持；较新版本不再读取 `config.toml` 里的 `[profiles.x]` | 未实测 |
| worktree | `--worktree`，位于 `.claude/worktrees/`；子 Agent 可声明 `isolation: worktree` | 无内置，用 git 自己建 | 未实测 |

## 来源

- Claude Code 文档：`code.claude.com/docs/en/` 下的 worktrees、skills、sub-agents、hooks、hooks-guide
- Codex 文档：`developers.openai.com/codex/` 下的 skills、hooks、config-basic、config-advanced
- AGENTS.md 与 CLAUDE.md 的回退行为：devops.com 与 neuraltrust.ai 的相关文章（均为二手来源，需以官方文档为准）
- 具体链接见 `docs/research/industry-landscape.md`

## 待办

- 实测每一行，并把结果写进「实测」列
- 为 Codex 子 Agent 单独调研，再决定是否生成
