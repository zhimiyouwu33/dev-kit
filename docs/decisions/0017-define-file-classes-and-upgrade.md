# 0017. 文件分类定案与升级、接入的处理规则

- 状态：已采纳
- 日期：2026-11-24
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-24 确认
- 细化：ADR 0009（升级编排）、ADR 0016（运行时副本）、Q13（接入时的入口文件）

## 背景与问题

ADR 0009 定了 managed、scaffold、merge 三类和三方合并方式，Phase 1 的 `init` 用了暂定分类。Phase 2 要实现 `upgrade` 与 `adopt`，需要定下每类文件在各种情况下怎么处理。

## 决策

分类（按路径匹配，先匹配先生效）：

| 类 | 路径 | 含义 |
|---|---|---|
| managed | `toolkit/scripts/**`、`toolkit/generated/**`、`.claude/skills/devkit-*/**`、`.claude/agents/devkit-*`、`.agents/skills/devkit-*/**`、`githooks/**`、`.claude/settings.json`、`docs/agents/skills.md`、`docs/agents/devkit-commands.md` | devkit 拥有 |
| merge | `docs/NAMING.md`、`docs/STYLE.md`、`.gitignore`、`toolkit/agents.toml`、`toolkit/skills/**`、`toolkit/agents/**`；语言叠加层的 `.github/workflows/ci.yml`、`biome.json`、`tsconfig.json`（ADR 0021） | 用户可能扩展 |
| scaffold | 其余（`AGENTS.md`、`CLAUDE.md`、`docs/architecture/**`、`docs/manual/**`、`modules/_node-template/**` 等） | 只建一次，之后归用户 |

`init` 为每个 merge 类文件在 `.devkit/base/<路径>` 保存当时的模板版本，作为三方合并的基线。

`upgrade` 的处理：

| 情况 | managed | merge | scaffold |
|---|---|---|---|
| 用户没改过（哈希等于清单） | 覆盖为新版 | 覆盖为新版，更新基线 | 不动 |
| 用户改过、新版没变 | 不动 | 不动 | 不动 |
| 用户改过、新版也变了 | 不覆盖，新版写到 `<路径>.new`，报告 | 用基线做三方合并；无冲突直接写入；有冲突不改原文件，带冲突标记的结果写到 `<路径>.merge`，报告并以非零退出 | 不动 |
| 新版新增的文件 | 创建 | 创建并存基线 | 创建 |
| 新版删除的文件 | 用户没改过就删除，改过就保留并报告 | 保留并报告 | 不动 |

执行前列出计划，`--dry-run` 到此为止；执行时先把将要改动的文件备份到 `.devkit/backup/<时间戳>/`，执行后更新清单，重新复制运行时、生成适配，并运行检查。结构性迁移写成 `migrations/<旧版本>-<新版本>.py`，按版本顺序执行。

`adopt` 的处理：只创建不存在的文件，任何已有文件都不改；与模板冲突的已有文件（如 `AGENTS.md`、`CLAUDE.md`、`.gitignore`）把建议版本写到 `.devkit/proposed/<路径>`，在清单里记为待合并。待合并期间，`docs_lint` 对这些文件的入口文件规则（C001、S001）只给警告；用户合并后运行 `devkit adopt --done <路径>` 恢复为错误。

## 理由

- 任何情况下都不静默覆盖用户内容：改过的 managed 文件走 `.new`，冲突的 merge 文件走 `.merge`
- 三方合并的基线来自 `init` 时保存的副本，不需要访问旧版本模板（与 ADR 0009 的离线要求一致）

## 后果

- `.devkit/` 下多出 `base/`、`backup/`、`proposed/`，其中 `backup/` 不入库
- 提交前检查要拦截 `.new`、`.merge` 文件和冲突标记（ADR 0009 风险项）
