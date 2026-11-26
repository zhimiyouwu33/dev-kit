# 参考

- 状态：有效
- 更新：2026-11-24
- 负责：devkit

查表用。命令和技能清单由脚本生成，本文只指路并列出配置文件字段。

## 生成的参考

| 内容 | 位置 | 生成方式 |
|---|---|---|
| 全部子命令的用法与参数 | [docs/agents/devkit-commands.md](../agents/devkit-commands.md) | `devkit docs` |
| 技能与子 Agent 清单 | [docs/agents/skills.md](../agents/skills.md) | `devkit gen` |

## 配置文件 toolkit/agents.toml

这是技能、子 Agent 与档位的唯一事实来源。修改后运行 `devkit gen`。

| 位置 | 字段 | 含义 |
|---|---|---|
| `[tiers.<档位>]` | `claude`、`codex` | 档位 `light`、`standard`、`deep` 对应的 `model` 与 `effort`；`model` 留空表示沿用默认 |
| `[dispatch]` | `node_tier` | Codex 节点施工档位，缺省为 `standard`。派发命令读取实际施工提交中的配置 |
| `[subagents.<名字>]` | `codex_effort` | 单独指定该角色的 Codex 思考深度；模型继续使用角色档位 |
| `[skills.<名字>]` | `tier` | 该技能使用的档位 |
| `[skills.<名字>]` | `invoke` | `auto` 允许模型自动触发；`manual` 只由用户手动调用 |
| `[skills.<名字>]` | `source` | `devkit` 为自带，只能停用；`project`（缺省）为项目自有，可删除 |
| `[skills.<名字>]` | `enabled` | 缺省 `true`；`false` 不生成适配文件，源文件保留 |
| `[skills.<名字>]` | `fork` | Claude 端在隔离的子上下文里运行 |
| `[subagents.<名字>]` | `source`、`tier` | 与技能同义 |
| `[subagents.<名字>]` | `tools` | 子 Agent 可用的工具列表 |
| `[subagents.<名字>]` | `description` | 触发说明；提示词在 `toolkit/agents/<名字>.md` |

## 文件分类

文件分 managed、merge、scaffold 三类，决定升级时的处理方式，定义见 [ADR 0017](../decisions/0017-define-file-classes-and-upgrade.md)。
