# devkit 命令参考

<!-- 由 devkit docs 生成，不要手改；请修改 src/devkit/commands/ 里的命令定义后运行 devkit docs -->

本文件列出 devkit 的全部子命令、用法与参数，顺序固定。叙述性说明见 `docs/manual/`。

## devkit adopt

用途：接入已有项目（不修改任何已有文件）。

用法：`devkit adopt [-h] [--name NAME] [--done 路径] [--root ROOT] [directory]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `directory` | 已有项目目录 | 无 |
| `--name` | 项目名 | 无 |
| `--done` | 确认某个待合并文件已合并（相对项目根） | 无 |
| `--root` | --done 使用的项目根（默认当前目录） | `.` |

## devkit brief

用途：输出会话开始简报（SessionStart hook）。

用法：`devkit brief [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 从这个目录向上查找项目根；不给时按 hook 传入的 cwd | 无 |

## devkit brownfield

用途：隔离接管存量 Git 项目，核验基线与联合候选。

用法：`devkit brownfield [-h] {start,status,refresh,approve,verify,candidate,promote} ...`

### devkit brownfield start

用途：保全本地可达提交并建立独立副本；清点未提交状态。

用法：`devkit brownfield start [-h] [--revision REVISION] source destination`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `source` |  | 必填 |
| `destination` |  | 必填 |
| `--revision` |  | `HEAD` |

### devkit brownfield status

用途：无说明。

用法：`devkit brownfield status [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | `.` |

### devkit brownfield refresh

用途：无说明。

用法：`devkit brownfield refresh [-h] [--root ROOT] ledger`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | `.` |
| `ledger` |  | 必填 |

### devkit brownfield approve

用途：无说明。

用法：`devkit brownfield approve [-h] [--root ROOT] [--blueprint BLUEPRINT] --scope SCOPE --decision DECISION`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | `.` |
| `--blueprint` |  | `docs/architecture/00-overview.md` |
| `--scope` | 实际产品旅程测试目录或文件 | 必填 |
| `--decision` | 负责人的明确批准依据 | 必填 |

### devkit brownfield verify

用途：无说明。

用法：`devkit brownfield verify [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | `.` |

### devkit brownfield candidate

用途：无说明。

用法：`devkit brownfield candidate [-h] [--root ROOT] --base BASE --select NODE=REV destination`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | `.` |
| `destination` |  | 必填 |
| `--base` |  | 必填 |
| `--select` |  | 必填 |

### devkit brownfield promote

用途：无说明。

用法：`devkit brownfield promote [-h] [--root ROOT] [--yes] revision`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | `.` |
| `revision` |  | 必填 |
| `--yes` |  | 关 |

## devkit change

用途：管理节点变更单。

用法：`devkit change [-h] <动作> ...`

### devkit change new

用途：从负责节点的模板创建变更草稿。

用法：`devkit change new [-h] [--root ROOT] node name`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `node` | 拆分树中登记的节点路径，如 domains/billing | 必填 |
| `name` | 动词开头的变更名，如 add-export-csv | 必填 |
| `--root` | 项目根目录（默认自动查找） | 无 |

## devkit contracts

用途：契约版本与依赖检查。

用法：`devkit contracts [-h] <动作> ...`

### devkit contracts check

用途：检查契约版本、变更记录与节点依赖。

用法：`devkit contracts check [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录，默认自动查找 | 无 |

## devkit deps

用途：检查依赖是否已登记到技术台账。

用法：`devkit deps [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录，默认自动查找 | 无 |

## devkit docs

用途：生成命令参考 docs/agents/devkit-commands.md。

用法：`devkit docs [-h] [--root ROOT] [--check] [--out OUT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--check` | 只检查命令参考是否是最新的，过期返回 1 | 关 |
| `--out` | 输出路径（默认 docs/agents/devkit-commands.md） | 无 |

## devkit doctor

用途：检查环境、hooks、适配文件与重名，并给出修复命令。

用法：`devkit doctor [-h] [--root ROOT] [--home HOME]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--home` | 用户主目录（默认 ~） | 无 |

## devkit gen

用途：生成 Claude Code 与 Codex 的适配文件。

用法：`devkit gen [-h] [--root ROOT] [--check] [--install-user] [--home HOME] [--yes]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--check` | 只检查生成物是否是最新的 | 关 |
| `--install-user` | 把 Codex 用户级 hooks 与子 Agent 装到 <home>/.codex/ | 关 |
| `--home` | 用户主目录（默认 ~） | 无 |
| `--yes` | 确认写入；没有它 --install-user 只打印计划 | 关 |

## devkit git

用途：git 助手：checkpoint、integrate、sync、tag、push-plan、push、tidy。

用法：`devkit git [-h] [--root ROOT] ...`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录，默认自动查找 | 无 |
| `action_args` | 动作与参数，见 devkit git -h 之后的说明 | 无 |

## devkit handoff

用途：节点交接检查，满足则输出「可评审」。

用法：`devkit handoff [-h] [--root ROOT] [--base BASE] node`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `node` | modules/ 下的节点路径 | 必填 |
| `--root` | 项目根目录，默认自动查找 | 无 |
| `--base` | 对比 CHANGELOG 改动的基准分支，默认 main | `main` |

## devkit init

用途：创建新项目。

用法：`devkit init [-h] --name NAME [--lang LANG] [--slug SLUG] directory`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `directory` | 新项目目录（不存在或为空） | 必填 |
| `--name` | 项目名 | 必填 |
| `--lang` | 语言叠加层（可用语言见错误提示；不给则只用底座） | 无 |
| `--slug` | 项目标识（小写字母、数字、短横线；带 --lang 时默认由目录名推出） | 无 |

## devkit lint

用途：文档与命名检查。

用法：`devkit lint [-h] [--root ROOT] [--hook] [--strict] [--placeholders] [--mermaid]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--hook` | hook 模式：只在有错误时输出到 stderr 并退出 2 | 关 |
| `--strict` | 警告也算失败 | 关 |
| `--placeholders` | 报告未替换的 {{...}} 占位符 | 关 |
| `--mermaid` | 用 mmdc 校验 .mmd | 关 |

## devkit node

用途：管理节点：add 新增节点。

用法：`devkit node [-h] <动作> ...`

### devkit node add

用途：由 modules/_node-template 新增节点并登记。

用法：`devkit node add [-h] --type {内核,领域,外壳,横切,集成} [--deps DEPS] [--desc DESC] [--uses 契约名^X.Y [契约名^X.Y ...]] [--root ROOT] path`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `path` | 节点路径，如 domains/billing | 必填 |
| `--type` | 节点类型（可选：内核, 领域, 外壳, 横切, 集成） | 必填 |
| `--deps` | 依赖的节点，逗号分隔，写入拆分树 | `` |
| `--desc` | 职责，一句话 | `` |
| `--uses` | 依赖的契约及最低版本，写入 SPEC；可写多个，也可重复给出 | `[]` |
| `--root` | 项目根目录（默认自动查找） | 无 |

## devkit release

用途：发布：验收、写 release.lock、提交并打 tag（需 --yes 确认）。

用法：`devkit release [-h] [--nodes NODES] [--yes] [--root ROOT] version`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `version` | 发布版本 X.Y.Z | 必填 |
| `--nodes` | 节点版本覆盖，如 domains/todo=0.2.0,shells/cli=0.2.0 | 无 |
| `--yes` | 人工已确认计划，才真正执行 | 关 |
| `--root` | 项目根目录，默认自动查找 | 无 |

## devkit rollback

用途：按节点回退：算依赖闭包、恢复、验收、合并并发新补丁版本（需 --yes）。

用法：`devkit rollback [-h] --to TO [--with WITH_NODES] [--yes] [--root ROOT] node`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `node` | 要回退的节点路径，如 domains/todo | 必填 |
| `--to` | 目标节点版本 X.Y.Z | 必填 |
| `--with` | 一起回退的节点，逗号分隔 | 无 |
| `--yes` | 人工已确认计划，才真正执行 | 关 |
| `--root` | 项目根目录，默认自动查找 | 无 |

## devkit skeleton

用途：骨架门禁：check 在当前提交跑全部检查，通过则打 skeleton/<短提交号> tag。

用法：`devkit skeleton [-h] <动作> ...`

### devkit skeleton check

用途：工作区干净时运行测试、文档检查、tree 检查，全部通过则打 tag。

用法：`devkit skeleton check [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |

## devkit skill

用途：管理技能：list / new / enable / disable / remove。

用法：`devkit skill [-h] [--root ROOT] <动作> ...`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |

### devkit skill list

用途：列出技能与子 Agent。

用法：`devkit skill list [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |

### devkit skill new

用途：新增项目技能。

用法：`devkit skill new [-h] [--manual] [--tier {light,standard,deep}] [--description DESCRIPTION] [--root ROOT] name`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `name` | 小写字母、数字、短横线 | 必填 |
| `--manual` | 只许手动调用 | 关 |
| `--tier` | 档位，默认 standard（可选：light, standard, deep） | `standard` |
| `--description` | 技能说明 | 无 |
| `--root` | 项目根目录（默认自动查找） | 无 |

### devkit skill enable

用途：启用技能。

用法：`devkit skill enable [-h] [--root ROOT] name`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `name` |  | 必填 |
| `--root` | 项目根目录（默认自动查找） | 无 |

### devkit skill disable

用途：停用技能。

用法：`devkit skill disable [-h] [--root ROOT] name`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `name` |  | 必填 |
| `--root` | 项目根目录（默认自动查找） | 无 |

### devkit skill remove

用途：删除项目技能。

用法：`devkit skill remove [-h] [--root ROOT] name`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `name` |  | 必填 |
| `--root` | 项目根目录（默认自动查找） | 无 |

## devkit spawn

用途：派发节点：建分支和 worktree，打印启动提示。

用法：`devkit spawn [-h] [--root ROOT] [--list] [--base BASE] [--dry-run] [--force] [node]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `node` | 节点路径，如 domains/billing | 无 |
| `--root` | 项目根目录，默认自动查找 | 无 |
| `--list` | 列出节点 | 关 |
| `--base` | 基准分支 | `main` |
| `--dry-run` | 只打印计划 | 关 |
| `--force` | 跳过「拆分树已确认」检查 | 关 |

## devkit test

用途：运行测试，只输出摘要。

用法：`devkit test [-h] [--root ROOT] [--cmd CMD] [--junit JUNIT] ...`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录，默认自动查找 | 无 |
| `--cmd` | 测试命令；不给则用 pytest | 无 |
| `--junit` | 测试命令自己写出的 JUnit XML 路径（配合 --cmd） | 无 |
| `rest` | `--` 之后的参数原样传给测试命令 | 无 |

## devkit tree

用途：由 docs/architecture/tree.md 生成依赖图并检查拆分规则。

用法：`devkit tree [-h] [--root ROOT] [--check]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录，默认自动查找 | 无 |
| `--check` | 只检查，不写文件 | 关 |

## devkit upgrade

用途：升级项目的模板文件（不覆盖你改过的内容）。

用法：`devkit upgrade [-h] [--root ROOT] [--dry-run]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--dry-run` | 只打印计划，不写任何文件 | 关 |

## devkit vendor

用途：把运行时脚本复制到项目 toolkit/scripts/。

用法：`devkit vendor [-h] [--root ROOT] [--check]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--check` | 只检查副本是否与包内一致 | 关 |
