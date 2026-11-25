# 种子现状：已验证、未验证与已知问题

- 状态：有效
- 更新：2026-11-24
- 种子位置：`seed/toolkit-template/`，是一个完整的目标项目模板，不是安装工具

## 结论

种子里的脚本和检查在沙箱里做过手工测试并通过，但没有自动化测试，也没有在真实的 Claude Code 和 Codex 里跑过。接手后第一件事是把手工测试变成自动化测试，并在真实工具里验证 hook 和技能。

## 组件与验证状态

| 组件 | 路径 | 验证 |
|---|---|---|
| 文档检查 | `toolkit/scripts/docs_lint.py` | 沙箱：干净模板零错误；故意写坏的副本里 21 个错误全部查出；`--hook` 模式退出码 2；`--mermaid` 能发现语法错误 |
| 依赖图与拆分规则检查 | `toolkit/scripts/tree_to_mermaid.py`、`treelib.py` | 沙箱：合法树生成正确的图；领域互依、外壳被依赖、成环三种违规都被拦住 |
| 派发 | `toolkit/scripts/spawn.py` | 沙箱：建分支与 worktree、重复派发被拒、树未确认被拒、父子节点分支可共存、工作区保持干净 |
| 适配生成器 | `toolkit/scripts/gen_adapters.py` | 沙箱：生成 23 个文件；frontmatter 经 YAML 解析合法；`--check` 能发现过期 |
| 会话简报 | `toolkit/scripts/session_brief.py` | 沙箱：节点内、仓库根、项目外三种位置输出正确。**输出格式在两家工具里未验证** |
| 提交前检查 | `githooks/pre-commit` | 沙箱：真实 `git commit` 被拦截 |
| hooks 配置 | `.claude/settings.json`、`.codex/hooks.json` | JSON 合法。**是否触发未验证** |
| 技能与子 Agent | `toolkit/skills/*`、`toolkit/agents/*` | 生成器校验通过。**真实触发和效果未验证** |
| 模板与规范文档 | `docs/`、`modules/_node-template/` | 经 `docs_lint` 检查 |

沙箱环境：Python 3.13、git 2.43、已安装 `mmdc`。自动化测试另在 Python 3.12.13 与 3.14.4、git 2.53 上通过（2026-11-24，Linux）；没有测试过 Windows、macOS。

## 未验证清单（接手后第一批要核实）

1. Claude Code 的 PostToolUse 和 SessionStart hook 是否按预期触发，退出码 2 时错误是否回传给模型（2026-11-24 已实测：触发且回传）
2. Codex 的 hooks 是否需要在 `/hooks` 里信任，信任后是否触发；`matcher` 留空是否对每次工具调用都运行（2026-11-24 已实测：逐条信任，见 compatibility.md）
3. SessionStart 的 `additionalContext` JSON 在两家工具里是否被采纳（2026-11-24 两家已实测：被采纳）
4. 生成的技能 frontmatter 里 `model`、`effort`、`disable-model-invocation`、`context: fork` 的实际效果。据查到的资料，`effort` 只在斜杠命令手动触发时生效（2026-11-24 部分实测：斜杠调用时 `model` 生效）
5. Codex 对 `.agents/skills` 的发现，以及技能描述被截断时的表现（2026-11-24 已实测：能发现；描述截断未测）
6. 嵌套的 AGENTS.md 在 Codex 与 Claude Code 里是否只加载本节点那份（2026-11-24 已实测：两家加载方式不同）
7. `select-tech` 技能依赖联网搜索，Codex 里是否可用（2026-11-24 已实测：Codex 有 `web__run`）
8. 最低 Python 版本：脚本用了 `tomllib`，需要 3.11（已定为 3.12，测试通过）

## 已知问题与薄弱点

| 编号 | 问题 | 建议 |
|---|---|---|
| P1 | `treelib.py` 靠 Markdown 表头文字（`节点`、`类型`、`依赖契约`、`职责（一句话）`）解析，改表头会静默失效 | 改为更稳的格式，或表头缺失时明确报错 |
| P2 | `docs_lint.py` 的节点识别靠目录里是否有 `spec`、`memory`、`changes`、`research` 子目录 | 改为以 tree.md 为准 |
| P3 | 检查范围只含 `docs/`、`contracts/`、`modules/`，不含 `toolkit/` 与根文件 | 评估是否扩大 |
| P4 | hook 命令用 `python3` 和 `$(git rev-parse …)`，Windows 不可用 | 改为调用 `devkit` 命令 |
| P5 | `githooks/pre-commit` 是 sh 脚本 | 同上 |
| P6 | Codex PostToolUse 不设 matcher，每次工具调用都跑一遍检查 | 实测后收窄 |
| P7 | 已解决（2026-11-24）：6 组沙箱步骤已写成 `tests/` 下的自动化测试，在 Python 3.12 与 3.14 上通过 | 其余层按 `product-architecture.md` 的测试策略在 Phase 1 起补齐 |
| P8 | 风格检查只覆盖能自动判断的部分（长度、emoji、对话腔、命名、头部字段） | 可逐步加规则，但不要误报 |
| P9 | 模板里有 21 处 `{{…}}` 占位符，`--placeholders` 会报警 | 实例化流程要替换，`init` 应处理项目名等 |
| P10 | `split` 技能写得很长（约 125 行），没有真实运行过 | 在示例项目上试跑并精简 |

## 沙箱测试怎么复现

这些步骤要写成自动化测试：

1. 复制种子到临时目录，运行 `docs_lint.py`，期望 0 错误
2. 在副本里加入：含禁用词的文件名、未登记的文档、缺 `SOURCE.md` 的资料目录、重号的 ADR、被改写的 CLAUDE.md、超过 80 行的 AGENTS.md、对话腔文档。期望每类被对应规则查出
3. 写一份含 5 个节点的 tree.md，运行 `tree_to_mermaid.py`，再分别改成领域互依、外壳被依赖、成环
4. 在临时 git 仓库里提交后运行 `spawn.py`，覆盖：正常、重复、未知节点、树未确认、父子节点
5. 运行 `gen_adapters.py` 后修改任一技能源文件，`--check` 应失败
6. 设置 `core.hooksPath`，加入违规文件后 `git commit` 应被拦截
