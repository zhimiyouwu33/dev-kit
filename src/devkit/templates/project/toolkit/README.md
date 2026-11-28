# toolkit：脚本、技能与适配

这里是工具包的可执行部分。文档规范在 `docs/`，目录骨架在 `modules/_node-template/`。

## 目录

```
toolkit/
  agents.toml              助手配置：档位、技能、子 Agent（唯一事实来源）
  skills/<名字>/SKILL.md   技能源文件，两家工具共用
  agents/<名字>.md         子 Agent 规则，按宿主生成
  scripts/
    docs_lint.py           文档、命名、索引、结构检查
    gen_adapters.py        生成 .claude/ 和 .agents/ 下的适配文件、Codex profile
    tree_to_mermaid.py     由 tree.md 生成依赖图，并检查拆分规则
    spawn.py               按拆分树建分支和 worktree
    session_brief.py       会话开始时注入简报
    treelib.py             解析 tree.md（共用）
  generated/               生成物，不要手改
```

## 一次性启用

1. `git config core.hooksPath githooks`：启用提交前检查
2. `python3 toolkit/scripts/gen_adapters.py`：生成两家的技能和子 Agent
3. Claude Code：直接打开项目。`.claude/settings.json` 里的 hooks 会生效
4. Codex：启动后输入 `/hooks`，审查并信任本仓库的 hooks（Codex 要求项目内 hooks 经过信任才会运行）
5. Codex 的档位：把 `toolkit/generated/codex-profiles/*.config.toml` 复制到 `~/.codex/`，之后用 `codex --profile toolkit-deep` 选用。`agents.toml` 里 `codex.model` 留空表示沿用默认模型，按需填写
6. 修改 `agents.toml` 或任何技能后，重新运行第 2 步；`--check` 能发现遗漏

## 哪些是强制的，哪些只是建议

| 机制 | 强制程度 | 说明 |
|---|---|---|
| 提交前检查 `githooks/pre-commit`、CI | 强制 | 与用哪个 Agent 无关，不通过就不能提交、不能合并 |
| 编辑后检查（PostToolUse hook） | 较强 | Agent 写完文件后立即检查，把错误回传给它让它改。要求 hook 已启用并被信任 |
| 会话开始简报（SessionStart hook） | 较强 | 由 hook 把规则和当前节点进度直接放进上下文，不靠 Agent 自觉去读 |
| AGENTS.md、STYLE.md、NAMING.md 中的规则 | 建议 | Agent 可能不遵守或忽略。前面三层是兜底 |
| 技能的自动触发 | 建议 | 取决于模型是否按 description 匹配 |

**“Agent 有没有去读文档”无法强制**，所以做法是：把必须知道的关键规则通过 hook 直接塞进上下文，把必须遵守的格式交给检查脚本拦截。

## 档位与模型

`agents.toml` 里只写 light、standard、deep 三档，具体模型和思考深度在 `[tiers]` 一处映射。

| 能力 | Claude Code | Codex |
|---|---|---|
| 技能指定模型和思考深度 | 生成的 SKILL.md 带 `model`、`effort` 字段 | 不支持，技能是跨工具通用格式，不含这两个字段 |
| 子 Agent 指定模型 | 生成 `.claude/agents/*.md` | 生成 `toolkit/generated/codex-agents/*.toml`；受信任项目可用 `devkit gen --project-roles` 预览，确认后加 `--yes` |
| 全局切换 | 会话内切换模型 | `codex --profile toolkit-<档位>` |
| 只允许手动调用 | `disable-model-invocation: true`（强制） | 只在 description 末尾加约束语（建议） |

## 未实测的部分

下面这些我在制作时没有在真实的 Claude Code 和 Codex 环境里跑过，首次使用请核对：

- 两家工具的 hooks 是否按预期触发。Claude Code 用 `/hooks` 或在会话里观察；Codex 用 `/hooks` 审查并信任
- Codex 的 PostToolUse 使用 `apply_patch|Bash` matcher，实际命令与匹配范围见 `toolkit/generated/codex-hooks.json`
- SessionStart 的 `additionalContext` 输出格式按两家文档编写，若简报没有出现在上下文里，先检查 hook 是否被信任
- 技能 frontmatter 里 `effort` 字段：据查到的资料，它只在用斜杠命令手动触发时生效，被模型自动触发时会被忽略
- `context: fork` 的技能（research-digest）在隔离上下文运行，结果以摘要形式返回主对话

## 常见问题

- 检查报 `I002`：文档没登记到 INDEX.md，用 `index-keeper` 技能或手动加一行
- 检查报 `N001`、`N002`：文件名不合规，按 `docs/NAMING.md` 改，用 `git mv`
- 想临时放宽：不要改脚本，先问是不是规范该改。要改就改 `docs/NAMING.md` 并同步 `docs_lint.py` 里的常量
