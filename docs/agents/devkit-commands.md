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

## devkit asset

用途：按需导出、预览接入和查询上游技术资产。

用法：`devkit asset [-h] {pack,receive,show,compare,sync,find} ...`

### devkit asset pack

用途：按共享文件清单导出可复验的 ZIP。

用法：`devkit asset pack [-h] [--parent PARENT] descriptor output`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `descriptor` |  | 必填 |
| `output` |  | 必填 |
| `--parent` | 指定父修订，合并分叉时可重复 | 无 |

### devkit asset receive

用途：核对资产包并预览谱系，经确认后接入。

用法：`devkit asset receive [-h] --sha256 SHA256 [--apply] [--keep-fork] [--transfer TRANSFER] [--root ROOT] archive`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `archive` |  | 必填 |
| `--sha256` |  | 必填 |
| `--apply` |  | 关 |
| `--keep-fork` | 允许并存同源分叉 | 关 |
| `--transfer` | 维护人改变时由接收项目写者记录已核准的交接依据 | 无 |
| `--root` |  | `.` |

### devkit asset show

用途：列出本项目可用资产或核验并定位固定修订。

用法：`devkit asset show [-h] [--root ROOT] [id] [revision]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 无 |
| `revision` | 提供修订时逐件校验整个包；日常定位只传 id | 无 |
| `--root` |  | `.` |

### devkit asset compare

用途：离线核验并比较两个资产修订的固定版本和成员。

用法：`devkit asset compare [-h] [--root ROOT] id before after`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |
| `before` |  | 必填 |
| `after` |  | 必填 |
| `--root` |  | `.` |

### devkit asset sync

用途：从固定官方 Git 提交同步白名单文档及索引。

用法：`devkit asset sync [-h] --upstream UPSTREAM --commit COMMIT --path PATH --extension EXTENSION [--snapshot SNAPSHOT] [--previous PREVIOUS] [--previous-commit PREVIOUS_COMMIT] repository output`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `repository` |  | 必填 |
| `output` |  | 必填 |
| `--upstream` | 与本地 origin 相符的官方 HTTPS URL | 必填 |
| `--commit` | 完整 Git 提交号 | 必填 |
| `--path` | 官方文件或目录，可用 PATH=.md,.py 限定类型 | 必填 |
| `--extension` | 允许的普通文档扩展名，可重复 | 必填 |
| `--snapshot` | 可选源码快照，每个读取的文件仍按 Git 对象验证 | 无 |
| `--previous` | 可复用的旧同步输出或已接收修订目录 | 无 |
| `--previous-commit` | 旧目录有多个索引时指定完整提交号 | 无 |

### devkit asset find

用途：离线检索固定版本并核对命中原件。

用法：`devkit asset find [-h] [--limit LIMIT] [--root ROOT] id revision version query`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |
| `revision` |  | 必填 |
| `version` | 使用 show ID 所列 versions 中的精确标签 | 必填 |
| `query` |  | 必填 |
| `--limit` |  | `5` |
| `--root` |  | `.` |

## devkit brief

用途：输出会话开始简报（SessionStart hook）。

用法：`devkit brief [-h] [--root ROOT] [--inspect]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 从这个目录向上查找项目根；不给时按 hook 传入的 cwd | 无 |
| `--inspect` | 冷接手时附上实际工作树、分支与未提交路径 | 关 |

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

用法：`devkit brownfield candidate [-h] [--root ROOT] --base BASE [--close CLOSE] --select NODE=REV destination`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | `.` |
| `destination` |  | 必填 |
| `--base` |  | 必填 |
| `--close` | 仅以完整联合候选结算指定父旅程 | 无 |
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

## devkit design

用途：检查设计、登记批准、验证施工基线和对账。

用法：`devkit design [-h] {readiness,blueprint,inspect,approve,verify,reconcile,advance} ...`

### devkit design readiness

用途：查看当前方案阶段、独审、授权与紧接一步。

用法：`devkit design readiness [-h] [--root ROOT] [--area AREA]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | 无 |
| `--area` | 查看 S4 单个区域 | 无 |

### devkit design blueprint

用途：从固定提交生成持续架构蓝图。

用法：`devkit design blueprint [-h] [--root ROOT] [--revision REVISION] [--area AREA] [--since SINCE] [--out OUT] [--include-doc PATH] [--check]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | 无 |
| `--revision` | 要查看的 Git 提交 | `HEAD` |
| `--area` | 从获准的完整设计取单个区域 JSON 交接包 | 无 |
| `--since` | 比较先前提交，指出变化与涉及区域 | 无 |
| `--out` | 导出离线 HTML 与 JSON 到新目录或空目录 | 无 |
| `--include-doc` | 嵌入已确认可共享的设计正文 | `[]` |
| `--check` | 只读核对已有导出与固定依据 | 关 |

### devkit design inspect

用途：无说明。

用法：`devkit design inspect [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | 无 |

### devkit design approve

用途：无说明。

用法：`devkit design approve [-h] [--root ROOT] --decision DECISION`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | 无 |
| `--decision` | 负责人的明确批准依据 | 必填 |

### devkit design verify

用途：无说明。

用法：`devkit design verify [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | 无 |

### devkit design reconcile

用途：无说明。

用法：`devkit design reconcile [-h] [--root ROOT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | 无 |

### devkit design advance

用途：无说明。

用法：`devkit design advance [-h] [--root ROOT] node`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` |  | 无 |
| `node` |  | 必填 |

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

## devkit entry

用途：配置按工作树选择固定程序的日常入口。

用法：`devkit entry [-h] {install,select} ...`

### devkit entry install

用途：在自有目录创建账户日常入口。

用法：`devkit entry install [-h] --output OUTPUT --shared SHARED`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--output` | 尚不存在的 devkit 路径 | 必填 |
| `--shared` | 项目之外使用的共享 devkit 路径 | 必填 |

### devkit entry select

用途：检查并预览工作树入口，明确确认后切换。

用法：`devkit entry select [-h] [--entry ENTRY] --root ROOT --launcher LAUNCHER [--previous PREVIOUS] [--apply]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--entry` | 已安装的日常入口，默认取 PATH 中的 devkit | 无 |
| `--root` |  | 必填 |
| `--launcher` | 已校验的目标固定 launcher | 必填 |
| `--previous` | 切换时明确指定当前绑定的 launcher | 无 |
| `--apply` | 获准后保存本工作树的日常入口 | 关 |

## devkit feedback

用途：本地记录反馈、独立整理、预览并提交 Issue。

用法：`devkit feedback [-h] [--root ROOT] {record,list,show,assist,preview,export,prepare,send,policy} ...`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 来源项目，默认当前目录 | `.` |

### devkit feedback record

用途：保存原始反馈，立即返回编号。

用法：`devkit feedback record [-h] [--owner {kit,project,unknown}] [--kind {bug,idea}] [--assist] description`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `description` | 单条反馈，传 - 从标准输入读取 | 必填 |
| `--owner` | （可选：kit, project, unknown） | `unknown` |
| `--kind` | （可选：bug, idea） | `idea` |
| `--assist` | 另开独立进程整理，本命令立即返回 | 关 |

### devkit feedback list

用途：列出当前项目的记录。

用法：`devkit feedback list [-h]`

### devkit feedback show

用途：查看私有原文、状态和助手建议。

用法：`devkit feedback show [-h] id`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |

### devkit feedback assist

用途：在新的 Codex 会话整理这一条反馈。

用法：`devkit feedback assist [-h] id`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |

### devkit feedback preview

用途：显示要提交的仓库、正文和批准指纹。

用法：`devkit feedback preview [-h] id`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |

### devkit feedback export

用途：向标准输出导出可共享 Markdown。

用法：`devkit feedback export [-h] id`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |

### devkit feedback prepare

用途：选择目标并准备待发送正文。

用法：`devkit feedback prepare [-h] --repo REPO --owner {kit,project} [--title TITLE] [--suggestion] [--body BODY] [--shareable] id`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |
| `--repo` |  | 必填 |
| `--owner` | （可选：kit, project） | 必填 |
| `--title` |  | 无 |
| `--suggestion` | 预览独立会话整理好的标题和摘要 | 关 |
| `--body` | 可共享正文，传 - 从标准输入读取 | 无 |
| `--shareable` | 允许匹配的项目政策发送这份摘要 | 关 |

### devkit feedback send

用途：按预览指纹批准发送或查询已有回执。

用法：`devkit feedback send [-h] --approve APPROVE id`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `id` |  | 必填 |
| `--approve` | 最近一次预览显示的完整指纹 | 必填 |

### devkit feedback policy

用途：查看、开启或关闭当前项目的自动发送。

用法：`devkit feedback policy [-h] [--repo REPO] [--kind {bug,idea}] {show,allow,off}`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `mode` | （可选：show, allow, off） | 必填 |
| `--repo` |  | 无 |
| `--kind` | （可选：bug, idea） | 无 |

## devkit gen

用途：生成 Claude Code 与 Codex 的适配文件。

用法：`devkit gen [-h] [--root ROOT] [--project-roles | --check | --install-user] [--home HOME] [--yes]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--project-roles` | 预览可信项目的 Codex 角色；--yes 采用 | 关 |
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

## devkit intake

用途：盘点投递、保全原件、分类和发布摘要。

用法：`devkit intake [-h] [--root ROOT] {scan,read,receive,show,verify,classify,publish,resume} ...`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目中的实际位置，默认当前目录 | `.` |

### devkit intake scan

用途：只读盘点当前区域投递与待修索引。

用法：`devkit intake scan [-h] [path]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `path` |  | 无 |

### devkit intake read

用途：分页查看固定来源成员或 UTF-8 原文。

用法：`devkit intake read [-h] [--member MEMBER] [--offset OFFSET] [--limit LIMIT] source`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `source` |  | 必填 |
| `--member` | 精确成员名；省略时列出一页清单 | 无 |
| `--offset` | 上一页的 next_offset | `0` |
| `--limit` | 成员数（至多 64）或字节数（至多 16384） | 无 |

### devkit intake receive

用途：按当前写权私有归档一个来源。

用法：`devkit intake receive [-h] [--owner OWNER] path`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `path` |  | 必填 |
| `--owner` | 额外交叉核验当前会话身份 | 无 |

### devkit intake show

用途：查看当前权限域里的原件、分类与发布回执。

用法：`devkit intake show [-h] source`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `source` |  | 必填 |

### devkit intake verify

用途：核验原件和清单，或导出到新位置。

用法：`devkit intake verify [-h] (source [--output OUTPUT] [--owner OWNER] | --legacy ARCHIVE/SHA)`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `source` |  | 无 |
| `--legacy` |  | 无 |
| `--output` |  | 无 |
| `--owner` | 额外交叉核验当前会话身份 | 无 |

### devkit intake classify

用途：私有登记当前来源的分类和未读范围。

用法：`devkit intake classify [-h] --file FILE [--owner OWNER] source`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `source` |  | 必填 |
| `--file` | 私有 JSON 计划文件 | 必填 |
| `--owner` | 额外交叉核验当前会话身份 | 无 |

### devkit intake publish

用途：按明确计划发布当前区域的共享摘要。

用法：`devkit intake publish [-h] --file FILE [--owner OWNER] source`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `source` |  | 必填 |
| `--file` | 私有 JSON 计划文件 | 必填 |
| `--owner` | 额外交叉核验当前会话身份 | 无 |

### devkit intake resume

用途：复核写权后续做当前区域的未完成发布。

用法：`devkit intake resume [-h] [--topic TOPIC] [--owner OWNER] source`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `source` |  | 必填 |
| `--topic` | 指定要续做的专题，省略时续做当前来源的全部专题 | 无 |
| `--owner` | 额外交叉核验当前会话身份 | 无 |

## devkit launcher

用途：从专用 wheel 安装创建项目启动脚本。

用法：`devkit launcher [-h] --root ROOT --output OUTPUT --sha256 SHA256`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目工作区 | 必填 |
| `--output` | 自有目录中尚不存在的脚本路径 | 必填 |
| `--sha256` | 已核验的安装 wheel SHA-256 | 必填 |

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

## devkit requirements

用途：分页查看 S1 台账、逐项原文定位及增量。

用法：`devkit requirements [-h] [--root ROOT] [--at AT] [--id ID | --since SINCE] [--section {anchors,evidence,relations}] [--offset OFFSET] [--limit LIMIT]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录 | 无 |
| `--at` | 读取指定 Git 提交，默认 HEAD | `HEAD` |
| `--id` | 查看一项说明和一页原文定位 | 无 |
| `--since` | 与此祖先提交对比，列出新增、修改和移除项 | 无 |
| `--section` | 单项分页的内容，默认原文定位；启用研判后可查证据和关系（可选：anchors, evidence, relations） | 无 |
| `--offset` | 同一固定版本上一页的 next_offset | `0` |
| `--limit` | 每页 1 至 50 条 | `10` |

## devkit role

用途：查询固定基点上当前宿主的角色、模型替代和预算。

用法：`devkit role [-h] [--host {codex,claude}] [--root ROOT] [--base BASE] [--unavailable UNAVAILABLE] name`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `name` | node 或 agents.toml 登记的子角色名 | 必填 |
| `--host` | 默认识别当前宿主（可选：codex, claude） | 无 |
| `--root` |  | 无 |
| `--base` | 派发基点 | `HEAD` |
| `--unavailable` | 本次已失败的模型，可重复 | `[]` |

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

用途：管理技能：list / new / enable / disable / remove；项目外可读取内置方法。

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

### devkit skill read-builtin

用途：只读输出可在项目外使用的内置技能正文。

用法：`devkit skill read-builtin [-h] {requirements-triage,requirements-tree}`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `name` | 可独立使用的内置技能（可选：requirements-triage, requirements-tree） | 必填 |

### devkit skill codex-config

用途：为本次 Codex 会话选择项目内的固定技能。

用法：`devkit skill codex-config [-h] [--exclude-path SKILL.md] [--root ROOT] [技能名 ...]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `names` |  | 无 |
| `--exclude-path` | 仅本会话屏蔽宿主已发现的冲突路径，可重复 | `[]` |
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

用法：`devkit spawn [-h] [--root ROOT] [--list] [--base BASE] [--dry-run] [--ticket TICKET] [--host {claude,codex}] [--unavailable UNAVAILABLE] [--reuse] [--force] [--side] [--writer WRITER] [--receiver RECEIVER] [--check-writer | --stop-writer | --transfer NEW_SESSION] [--decision DECISION] [node]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `node` | 节点路径，如 domains/billing | 无 |
| `--root` | 项目根目录，默认自动查找 | 无 |
| `--list` | 列出节点 | 关 |
| `--base` | 基准分支 | `main` |
| `--dry-run` | 只打印计划 | 关 |
| `--ticket` | 现有 tasks.md 的唯一票号 | 无 |
| `--host` | 当前施工宿主（会话内自动识别）（可选：claude, codex） | 无 |
| `--unavailable` | 本次已失败的模型，仅选预授权同档替代 | `[]` |
| `--reuse` | 在现有干净工作树开始一张新票 | 关 |
| `--force` | 跳过「拆分树已确认」检查 | 关 |
| `--side` | 按已确认互斥路径与资源派发同区支线 | 关 |
| `--writer` | 普通票的具名施工会话 | 无 |
| `--receiver` | 普通票的接回人 | 无 |
| `--check-writer` | 在施工工作树核实本会话写权 | 关 |
| `--stop-writer` | 原写者显式确认停工 | 关 |
| `--transfer` | 原写者停工后由登记接回人移交 | 无 |
| `--decision` | 停工或移交的决定依据 | `` |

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

## devkit update

用途：预览或确认更新本机 Kit、项目及空闲区域。

用法：`devkit update [-h] [--channel {stable,prerelease,candidate,fixed,experimental}] [--experimental-ref EXPERIMENTAL_REF] [--git-url GIT_URL] [--commit COMMIT] [--wheel WHEEL] [--sha256 SHA256] [--root ROOT] [--repository REPOSITORY] [--json] [--old-cli OLD_CLI] [--resume RESUME] [--restore-template RESTORE_TEMPLATE] [--restore-cli RESTORE_CLI] [--discover | --yes | --apply | --dry-run]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--channel` | 首次选择或切换来源（可选：stable, prerelease, candidate, fixed, experimental） | 无 |
| `--experimental-ref` | 指定官方实验分支，例如 refs/heads/feat/wk-design-01 | 无 |
| `--git-url` | 固定 Git 来源，默认官方仓；本地仓使用 file:///绝对路径 | 无 |
| `--commit` | 固定 Git 完整提交号 | 无 |
| `--wheel` | 已核对的持久本地 wheel（stable、prerelease、candidate 或 fixed） | 无 |
| `--sha256` | wheel 的预期 SHA-256 | 无 |
| `--root` | 从该目录定位项目，默认当前目录 | 无 |
| `--repository` | 从本地 Kit Git 检出读取候选固定证据 | 无 |
| `--json` | 以 JSON 输出发现结果 | 关 |
| `--old-cli` | 在途任务继续使用的独立旧版 uv 工具入口 | 无 |
| `--resume` | 重试原日志中的固定目标 | 无 |
| `--restore-template` | 从日志还原上次未提交的模板变更 | 无 |
| `--restore-cli` | 按日志核验并重装旧 CLI | 无 |
| `--discover` | 只读查看程序、项目、来源策略和候选证据 | 关 |
| `--yes` | 确认本次计划、来源选择及安全写入 | 关 |
| `--apply` | 展示计划后询问一次确认 | 关 |
| `--dry-run` | 只读预览（默认） | 关 |

## devkit upgrade

用途：升级当前工作区的模板文件，保留业务修改。

用法：`devkit upgrade [-h] [--root ROOT] [--dry-run | --apply]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 局部项目根目录（默认自动查找） | 无 |
| `--dry-run` | 只打印计划，不写任何文件 | 关 |
| `--apply` | 展示局部计划并询问一次确认 | 关 |

## devkit vendor

用途：把运行时脚本复制到项目 toolkit/scripts/。

用法：`devkit vendor [-h] [--root ROOT] [--check]`

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--root` | 项目根目录（默认自动查找） | 无 |
| `--check` | 只检查副本是否与包内一致 | 关 |
