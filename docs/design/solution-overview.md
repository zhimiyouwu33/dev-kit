# 方案总览

- 状态：有效
- 更新：2026-11-24
- 读者：接手开发的 Agent 和用户

## 结论

方案由四块组成：一套目录与文档规范、一组可执行的检查和脚本、一组跨工具的技能与子 Agent、一个把它们装进任意项目并能升级的命令行工具。前三块已作为种子写好并在沙箱验证，第四块（安装、升级、发布）基本没做，是本项目的主要工作。

## 核心思路

1. **先设计后拆分**：全局设计讨论定稿，再拆成区域。小项目先判断值不值得拆
2. **契约先行，骨架验证**：先粗拆第一层，写契约草案，做一个能端到端跑通的骨架，再并行施工，再按需细拆
3. **隔离上下文**：节点按需使用分支和工作树，默认单写者，按固定规格和契约连续施工或换人接手。工单分组与独立评审见工程规范
4. **按需加载**：AGENTS.md 极短，索引分层，Agent 按「何时读」打开文档
5. **强制靠检查，不靠自觉**：规则只是建议，hook 和提交前检查才是强制
6. **复用优先**：每项通用能力先走选型流程，自研要写理由
7. **一份规则，两家共用**：AGENTS.md 是唯一来源，技能写一次，生成两家适配

## 项目结构（被装进目标项目后）

```
AGENTS.md  CLAUDE.md  release.lock
docs/         INDEX.md  STYLE.md  NAMING.md  tech-stack.md
              architecture/  decisions/  diagrams/
contracts/    节点间契约，只有总包能改
modules/<节点路径>/   每个节点一个目录，骨架见 seed 里的 _node-template
toolkit/      脚本、技能源文件、agents.toml
.claude/  .agents/  .codex/   生成的适配与 hooks
githooks/  .github/workflows/
```

## 节点类型与依赖方向

内核最稳定，被领域和外壳依赖。领域之间不直接依赖，需要协作走内核契约或事件。外壳只做输入输出，不含业务，不被依赖。集成节点验收全部，不写业务代码。`tree_to_mermaid.py` 把这些规则变成自动检查。

## 强制程度

| 层 | 机制 | 程度 |
|---|---|---|
| 提交与合并 | `githooks/pre-commit`、CI | 强制 |
| 编辑后 | PostToolUse hook 运行检查并回传错误 | 较强，需要 hook 启用并被信任 |
| 会话开始 | SessionStart hook 注入简报 | 较强，同上 |
| 规则文件 | AGENTS.md、STYLE.md、NAMING.md | 建议 |

## 技能与助手

| 名称 | 作用 | 触发 | 档位 |
|---|---|---|---|
| split | 拆分 | 手动 | deep |
| spawn | 派发节点 | 手动 | light |
| select-tech | 技术选型调研 | 自动与手动 | standard |
| change-intake | 新需求落档 | 自动 | standard |
| index-keeper | 维护索引 | 自动 | light |
| diagram | 画图 | 自动 | light |
| research-digest | 整理外部资料 | 自动，隔离上下文 | light |
| reviewer（子 Agent） | 评审节点交付 | 手动与自动 | deep |
| doc-keeper（子 Agent） | 维护文档 | 自动 | light |

档位到具体模型的映射只在 `toolkit/agents.toml` 里写一处。

## 全流程与缺口

见 `workflow-lifecycle.md`。缺口主要在集成、验收、发布、回退、新增节点、已有项目接入，以及整个安装与升级机制。

## 目标产品

见 `product-architecture.md`。

## 种子的现状

见 `seed-status.md`，其中列出已验证、未验证和已知问题。
