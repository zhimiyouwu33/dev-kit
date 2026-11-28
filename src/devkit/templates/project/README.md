# 工具包模板：目录骨架、文档规范与检查

## 使用
1. 把本目录内容复制为新项目根目录，替换所有 `{{...}}` 占位符（`python3 toolkit/scripts/docs_lint.py --placeholders` 可列出遗漏）
2. 启用检查与适配，步骤见 `toolkit/README.md` 的「一次性启用」
3. 全局设计讨论中，涉及新能力时用 `select-tech` 做选型，结论落到 `docs/tech-stack.md`
4. 设计定稿后用 `split` 技能拆分，每个节点复制 `modules/_node-template/`
5. 骨架跑通、拆分树确认后，用 `spawn` 派发节点，每个节点在独立 worktree 中由独立 Agent 施工

## 约定
- **入口文件极短**：AGENTS.md 不超过 80 行，只写规则与指路，细节放文档，由 INDEX.md 指路
- **CLAUDE.md 只有一行** `@AGENTS.md`，规则只维护一份，Claude Code 与 Codex 共用
- **索引分层**：根 AGENTS.md → docs/INDEX.md → 节点 INDEX.md → 具体文档
- **资料分层**：raw（原包，不读）、extracted（解压，不进索引）、notes（摘要，唯一进索引）
- **图用文本**：统一 Mermaid（.mmd），依赖图由脚本从 tree.md 生成
- **风格与命名有规范也有检查**：`docs/STYLE.md`、`docs/NAMING.md`，由 `docs_lint.py` 在编辑后和提交前检查
- **选型复用优先**：`docs/tech-stack.md` 是唯一登记处
- **节点内部结构自由**：`src/` 与 `tests/` 的布局由各语言模板决定，不在本模板强制
- 以 `_` 开头的名字是模板，不参与检查和构建

## 目录
```
AGENTS.md  CLAUDE.md  release.lock  .gitignore
.claude/settings.json      Claude Code hooks；技能与子 Agent 由生成器写入
.codex/hooks.json          Codex hooks
.agents/skills/            Codex 技能（生成）
githooks/pre-commit        提交前检查
.github/workflows/         CI
docs/        INDEX.md  STYLE.md  NAMING.md  tech-stack.md  architecture/  decisions/  diagrams/
contracts/   _template.md
modules/_node-template/    节点骨架
toolkit/                   脚本、技能源文件、agents.toml、说明
```

项目设计、审核和派发见[从总蓝图到联合候选](docs/manual/how-to.md#从总蓝图到联合候选)。

## 外部资料

先运行 `devkit intake scan`，按输出的 `inbox` 投递 ZIP、单个文件或资料目录。项目默认投递至 `docs/research/raw/`，已登记的自定义投递位置优先。助手按来源整理到 `docs/research/extracted/`，获准共享的摘要存放在 `docs/research/notes/`。操作和索引规则见[项目资料目录](docs/research/README.md)。
