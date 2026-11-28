# Claude Code 与 Codex 兼容性矩阵

- 状态：草稿（事实来自网络检索，子 Agent 一行于 2026-11-24 复核；多数尚未实测）
- 更新：2026-11-28
- 用法：两家工具变化很快。每次动适配层前，先核对这张表，实测后把「实测」列改为日期和结果

## 结论

规则文件、技能、子 Agent、hooks 两家都有对应机制，但文件位置、字段和强制程度不同。适配层必须薄，规则只维护一份。技能里的模型和思考深度只有 Claude Code 能指定；子 Agent 两家都能指定（Codex 角色运行记录见下文）。

## 矩阵

| 项 | Claude Code | Codex | 实测 |
|---|---|---|---|
| 规则文件 | 读 `CLAUDE.md`，`@AGENTS.md` 导入会展开 | 读 `AGENTS.md`；项目配置不受信任时仍会加载 | 2026-11-24：Claude 2.1.331 在本仓库无头运行时根规则已加载；但在 `/tmp` 下不受信任的探测目录里，项目 `CLAUDE.md` 未加载（原因未确认）。Codex 0.171.0 在不受信任的本仓库里仍加载根 `AGENTS.md` |
| 嵌套规则文件 | 读到某个文件时，加载从仓库根到该文件之间每一层的 `CLAUDE.md`（含导入）；兄弟目录不加载 | 只按启动目录构建：会话从节点目录启动才加载节点 `AGENTS.md`；从仓库根启动后再读节点文件，不加载 | 2026-11-24 两家均实测。推论：派发节点时，会话要从 `modules/<节点>` 启动 |
| 规则文件体积 | 无明确上限，但越长越容易被忽略 | 默认 32 KiB 上限，可调 | 未实测 |
| 技能位置 | `.claude/skills/<名>/SKILL.md` | 仓库内 `.agents/skills`，从当前目录向上扫描到仓库根 | Codex 0.171.0：2026-11-24 实测，不受信任的仓库里也能发现 `.agents/skills` |
| 技能加载 | 启动时只加载名称和描述，触发后才读正文 | 同样的渐进披露；初始列表最多占上下文的 2% 或 8000 字符，描述会被缩短 | 未实测 |
| 技能指定模型与思考深度 | frontmatter 有 `model`、`effort`。斜杠命令调用时生效：主会话中档、技能标 `haiku`，整次只用了 haiku；用自然语言提同样的事，一次试验里技能没被触发，主模型自己做完，花费约 26 倍 | 不支持，技能格式只有 `name` 和 `description` 是通用字段 | Claude 2.1.331：2026-11-24 实测（自动触发只试 1 次） |
| 技能只允许手动 | `disable-model-invocation: true`；仍可用 `/名字` 手动调用：2026-11-24 实测 `/devkit-spawn`，整次只用技能指定的 haiku，并按技能正文执行前置检查 | 技能目录下 `agents/openai.yaml` 写 `policy.allow_implicit_invocation: false`（官方文档，2026-11-24 核实格式）；`$名字` 手动调用仍可用：2026-11-24 实测 `codex exec '$devkit-spawn …'`，会话记录可见整段技能被注入（文档未说明 exec 是否支持，实测支持） | 两家均实测手动调用；「不会被自动触发」只有文档依据 |
| 子 Agent | `.claude/agents/*.md`，可指定 `model`、`tools`，也有 `effort` 字段；`tools` 白名单能强制只读 | 项目内 `.codex/agents/*.toml`，必填 `name`、`description`、`developer_instructions`，可设 `model`、`model_reasoning_effort`，未设时继承父会话；沙箱与审批继承父会话，只读只能靠提示词。有用户报告自定义子 Agent 不可选、子 Agent 悄悄沿用父会话模型（issue 26363、14039） | Codex 0.171.0：2026-11-24 实测，用户级 `~/.codex/agents/devkit-tester.toml` 在不受信任的仓库里可调用，子线程收到其 `developer_instructions`；`exec` 的 JSON 事件只显示等待子线程，不显示派发 |
| 会话中新增技能与子 Agent | 2.1.331：文件移入项目根后，会话不重启即识别 `.claude/skills`、`.claude/agents` 与 `.claude/settings.json` 的 hooks；`disable-model-invocation` 的 `split`、`spawn` 不出现在模型可见的列表里；在已有的 `.claude/agents/` 里新增 `tester.md`，同一轮调用报「找不到该类型」，下一轮用户消息后可用 | 未查 | 2026-11-24 本会话观察（仅 Claude Code） |
| 与用户全局配置重名 | 项目级子 Agent 覆盖同名的用户级子 Agent，且无提示；本机用户级 `reviewer` 在本项目里被遮蔽 | 未查 | Claude 2.1.331：2026-11-24 无头运行实测，只列出一个 `reviewer`，描述是项目版本 |
| 空任务的上下文开销 | 无头运行一次约 7.9 万 token 读缓存（低档模型） | `codex exec` 一次 5.8 万到 12.9 万输入 token，其中缓存 3 万到 9.6 万；开销主要来自全局插件与 MCP | 2026-11-24 本机观察，供 token 优化参考 |
| 联网搜索 | 有 WebSearch | 有 `web__run` | Codex 0.171.0：2026-11-24 实测可用，`select-tech` 能在 Codex 里调研 |
| hooks 位置 | `.claude/settings.json` | `<仓库>/.codex/hooks.json` 或 `config.toml` 内联 | 未实测 |
| hooks 信任 | 无此要求 | 每条 hook 单独信任：`~/.codex/config.toml` 的 `[hooks.state."<文件>:<事件>:<组序号>:<序号>"]` 记 `trusted_hash`，命令或位置一变即需重新信任；未信任的用户级 hook 不运行；项目信任不继承上级目录（本仓库在 `/home/apollo` 已信任的情况下仍被判为不受信任）；官方提供 `codex exec --trust` 信任项目、`/hooks` 信任 hook、`--dangerously-bypass-hook-trust` 单次跳过 | 2026-11-24 Codex 0.171.0 实测 |
| PostToolUse 退出码 2 | 把标准错误回传给模型（工具已执行完） | 未确认同样语义 | Claude 2.1.331：2026-11-24 实测，`Write` 一个命名违规的文档后 hook 触发，I002、N001 两条错误回传给模型；Codex 0.171.0：2026-11-24 实测（单次跳过信任），错误回传给模型；改文件的工具名是 `apply_patch`，命令是 `Bash`；试点中 Codex 几乎都用 shell 写文件，所以 matcher 要含 `Bash` |
| SessionStart 注入上下文 | 通过 `additionalContext`；matcher 取 `startup`、`resume`、`clear`、`compact`、`fork`，`--continue`、`--resume` 会以 `resume` 再次触发 | 用户级 hook 输出同样的 `hookSpecificOutput.additionalContext` JSON 被采纳 | 2026-11-24 两家均实测：模型能原文引用简报首行 |
| 全局切换思考深度 | 会话内切换 | `model_reasoning_effort`，取值 minimal、low、medium、high、xhigh | 未实测 |
| profile | 无 | `~/.codex/<名>.config.toml` 加 `--profile`；实验功能，IDE 扩展不支持；较新版本不再读取 `config.toml` 里的 `[profiles.x]` | 未实测 |
| worktree | `--worktree`，位于 `.claude/worktrees/`；子 Agent 可声明 `isolation: worktree` | 无内置，用 git 自己建 | 未实测 |

## 来源

- Claude Code 文档：`code.claude.com/docs/en/` 下的 worktrees、skills、sub-agents、hooks、hooks-guide
- Codex 文档：`developers.openai.com/codex/` 下的 skills、hooks、config-basic、config-advanced、subagents（subagents 于 2026-11-24 检索）
- Claude Code hooks 的 SessionStart matcher：`code.claude.com/docs/en/hooks`（2026-11-24 检索）
- Codex hooks 信任：`developers.openai.com/codex/hooks`、`config-reference`（2026-11-24 检索）
- Codex 子 Agent 问题报告：github.com/openai/codex 的 issue 26363、14039（用户报告，非官方）
- AGENTS.md 与 CLAUDE.md 的回退行为：devops.com 与 neuraltrust.ai 的相关文章（均为二手来源，需以官方文档为准）
- 具体链接见 `docs/research/industry-landscape.md`

## 待办

- 实测每一行，并把结果写进「实测」列
- 为 Codex 子 Agent 单独调研，再决定是否生成

## Codex 节点与角色模型

2026-11-26，Codex CLI 0.172.0。节点会话在派发工作树的 `modules/kernel` 目录启动，三个会话的运行记录均为 `gpt-6.2-sol`、`medium`。独立角色线程中，`devkit-tester` 为 `gpt-6-luna / high`，`devkit-doc-keeper` 为 `gpt-6-luna / low`，`devkit-reviewer` 为 `gpt-6.2-astra / high`。独立的 `testagent` 也以 `gpt-6-luna / high` 完成回归测试。

本机 Codex 用户级指令在三个只读试点中得到验证。完整结果给出了实际分支和节点，仅本地验证时指出上线就绪状态待核验，缺签字文件时说清需 Owner 提供的文件。试点命令和证据见[接回记录](../requirements/changes/archive/configure-codex-dispatch/tasks.md)。

同日调整文档维护员的角色深度后，原生角色会话 `01a217b5-d90f-7e91-8300-6bc71268a14e` 运行元数据为 `gpt-6-luna / high`。该会话比对 ADR 0007、绘图技能与角色清单，定位到图源约定和索引归属的冲突。

2026-11-26，Codex CLI 0.172.0 的具名调用与 `$devkit-diagram` 均实际派给用户级 `devkit-diagrammer`。角色自身轮次均为 Sol 6.2 / medium。fork 日志可包含此前父会话的 low 轮次，应按 turn ID 核对。已有长会话的角色列表未刷新，新开会话后成功。[试点证据](../requirements/changes/archive/add-diagrammer/tasks.md)

2026-11-27，本地 Codex 0.172.0 隔离用户目录。首次安装的 SessionStart 需在宿主查看命令并批准信任；待审时冷会话未注入，审阅后冷会话实际收到项目简报。相同任务实测本宿主的预授权同档替代；Claude Code 2.1.332 尝试返回 HTTP 429 周额度限制，本轮继承及模型行为待验。

## 0.172.0 的项目角色与 CLI

2026-11-27 在同一个隔离用户目录，a2、a10 两个受信任项目的 tester、reviewer、doc-keeper 六次派发均读到各自项目的完整规程、模型和深度。未信任项目的直接会话实际使用了带标记的用户角色。a10 项目入口核对信任、有效角色及 CODEX_HOME，不能核实时停止。登录 shell 改写 PATH 的反例选回 a2，从项目绑定入口启动的工具进程使用 a10。

原生 `skills/list` 在该配置中返回用户七个同名技能启用、项目七个停用；现有单会话配置切换选择后，下次新会话恢复默认。上面的结论覆盖该版本的 CLI 及实际子线程。Claude Code、桌面冷启动与在线模型效果需另验。原件与命令见[a10 固定候选 A06–A08](../requirements/changes/fix-update-compat/acceptance.md)。

## a12 的单次会话与冷接手

2026-11-27，Codex CLI 0.172.0。原生 config/read 在无技能设置时返回 null。修订产品 07e42be 的默认、指定会话和重新启动三次原生清单核对了同名且触发不同、同名不同正文、异名冲突和无关项。单进程设置回读和真实绑定入口选择均通过。显式领域建模在无远端隔离副本仅产生获准的 GLOSSARY.md。Claude Code 2.1.332 的只读会话能找到项目手动规则，未实测相同覆盖机制。[逐项证据](../requirements/changes/add-solution-discovery/acceptance.md)

2026-11-28，后继候选在相同 Codex CLI 的真实交互入口与 exec 中，无选择参数启动。项目原版 TDD 与一个无关全局技能可见；同名用户版和登记的异名项受限，点名领域技能可加载项目原版。直接重开 Codex 回读到原全局清单。目录由本地传输夹具观察。[原始输入差异与后继验收](../requirements/changes/add-solution-discovery/followup.md)

## 第三方资产冷接手

2026-11-28，0.2.0a15 固定 wheel 的 Codex 普通绑定启动实际调用项目资产检索，Claude Code 2.1.332 以 Sonnet/medium 和只读工具从项目读取相同固定官方资料并说明接回步骤。两端生成物检查一致。Claude 的该次运行没有执行写入或 shell 接入。原始答卷、模型计量和场景边界见[逐项验收](../requirements/changes/add-upstream/acceptance.md)。
