# 命名规范

- 状态：有效
- 适用：docs/、contracts/、modules/ 下除 `src/`、`tests/` 以外的所有目录和文件，以及分支、tag、提交信息
- 检查：`toolkit/scripts/docs_lint.py`

`src/` 和 `tests/` 内部遵循各语言自己的惯例，不在本规范内。

## 总原则

1. 先看同级目录里已有的命名，沿用同一个词根和风格，不要自造新词
2. 不确定时查本文件；常规专题与资料包按本区命名自主组织，跨区或公共结构按写权接回
3. 名字描述内容，不描述状态。版本用 git tag，状态写在文档头部，都不要写进文件名

## 目录与文件

| 规则 | 要求 | 例 |
|---|---|---|
| 字符 | 小写英文、数字、短横线；路径里不放中文、空格、下划线、大写 | `billing-export` |
| 长度 | 一到三个词 | `release-checklist` |
| 词性 | 名词优先；目录用名词，动作放在需求目录里 | `domains/billing` |
| 单复数 | 集合目录用复数，单个对象用单数 | `decisions/`、`billing` |
| 扩展名 | 文档 `.md`，图 `.mmd`，契约按其格式 | `component.mmd` |

下划线开头的名字（如 `_template`、`_node-template`）表示模板，不参与检查和构建。

### 禁用词

文件名和目录名里不得出现这些词作为独立片段：`final`、`new`、`newest`、`latest`、`old`、`copy`、`tmp`、`temp`、`backup`、`untitled`、`misc`、`other`、`stuff`、`draft`、`v2`、`v3`。
这些词说明名字没有想清楚。改版本就用 git，改状态就改文档头部。

### 固定文件名

下列文件名固定，全部大写，不得改写：`AGENTS.md`、`CLAUDE.md`、`README.md`、`INDEX.md`、`SPEC.md`、`STATE.md`、`HANDOFF.md`、`CHANGELOG.md`、`PROPOSAL.md`、`SOURCE.md`、`LICENSE`、`STYLE.md`、`NAMING.md`。

## 按类型命名

| 对象 | 格式 | 例 |
|---|---|---|
| 节点 | 名词，小写短横线。类型目录加前缀 | `kernel`、`domains/billing`、`shells/cli` |
| 需求变更目录 | `<动词>-<对象>`，动词只能是 `add`、`change`、`remove`、`fix`、`refactor`、`migrate` | `changes/add-export-csv` |
| ADR | `NNNN-<动词短语>.md`，四位递增，不重号 | `0007-use-postgres.md` |
| 选型 ADR | `NNNN-select-<能力>.md` | `0012-select-cli-framework.md` |
| 工作日志 | `YYYY-MM-DD.md` | `2026-11-25.md` |
| 外部资料 | `<来源>-<主题>`，摘要同名 | `rfc-oauth2-bcp` |
| 图 | `<类型>-<对象>.mmd`；类型取 `context`、`containers`、`component`、`flow` | `flow-login.mmd` |
| 契约 | `<提供方>-<能力>.md` | `kernel-command-registry.md` |

## Git

分支名里节点路径的斜杠一律改成短横线。原因：git 不允许 `feat/domains/billing` 与 `feat/domains/billing/invoices` 同时存在，细拆时会冲突。tag 不受此限制。

| 对象 | 格式 | 例 |
|---|---|---|
| 区域集成分支 | `integ/<区域>` | `integ/domains` |
| 节点施工分支 | `feat/<节点路径，斜杠改为短横线>` | `feat/domains-billing`、子节点 `feat/domains-billing-invoices` |
| 需求分支 | `change/<节点路径，斜杠改为短横线>/<需求名>` | `change/domains-billing/add-export-csv` |
| 节点版本 tag | `<节点路径>/vX.Y.Z` | `domains/billing/v1.2.0` |
| 发布 tag | `release/vX.Y.Z`，对应一次 `release.lock`（ADR 0010） | `release/v0.2.1` |
| 骨架通过 tag | `skeleton/<短提交号>`，由 `devkit skeleton check` 在骨架测试通过时打 | `skeleton/3dad864` |
| 回退分支 | `rollback/<节点路径，斜杠改为短横线>-<目标版本>` | `rollback/domains-billing-1.2.0` |
| 提交信息 | `type(scope): subject`，scope 是节点路径，type 取 `feat`、`fix`、`docs`、`refactor`、`test`、`chore`、`build`、`ci`、`revert`，合并提交用 `merge` | `feat(domains/billing): add csv export` |

## Agent 自建内容的规则

Agent 在任务中需要新建目录或文件时：

1. 先判断本表里有没有对应类型。有就严格照格式
2. 没有对应类型时，沿用同级已有命名；仍然没有时按内容和查找场景取最短的名词，仅在跨区归属或公共结构改变时请求裁决
3. 不要新建 `notes/`、`docs2/`、`output/`、`scratch/` 这类临时目录。临时产物放 `/tmp` 或系统临时目录，用完删除
4. 新建后，同步更新所在目录的 `INDEX.md`

## 专题、资料包与审核快照

专题用一到三个领域名词，例如 `billing-policy`。独立收件以 `intake-<来源号>/SOURCE.md` 追溯一份投递，成员沿用原相对路径。一个来源可链接多个专题。普通分类按本区索引落位，合并重复索引前核用途和读者。重要设计和审核版本的独立导出可在交接目录使用完整提交号作身份，在清单内列前驱、差异、文件与校验；Git 日常版本留在原路径。
