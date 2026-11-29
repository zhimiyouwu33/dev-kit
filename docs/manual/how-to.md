# 操作指南

- 状态：有效
- 更新：2026-11-28
- 负责：devkit

参数全集见 [reference.md](reference.md)。有在途任务或多个项目共用安装时，先核对[共享 CLI 使用边界](update.md#多个项目共用-cli)，再从独立控制环境预览。区域移交见[协作指南](continuity.md)。

资料投递与历史恢复见[收件手册](curation.md)。从早期 a15 切换到主审签收制品时，先核对 wheel 摘要，再按[同版本升级](update.md#从修补前的-a15-更新)预览目标项目。

## 升级 CLI 与项目模板

查新版或准备升级时先用[只读版本发现](update.md)核实各线路及已签收制品。在[快速开始](quickstart.md#安装)按版本下载、校验并安装对应 wheel；确认 `devkit --version` 输出目标版本。Git 标签本身不代表有可下载发布包，中间设计标签不是安装入口。CLI 与项目模板分开升级。安装新 CLI 后，在目标项目先审阅模板差异，再按需应用：

```sh
devkit upgrade --dry-run
devkit upgrade
```

执行前确认项目当前提交，并保留已入库的清单、锁文件和本地改动。核对计划中的覆盖、合并和保留项。升级不会覆盖你改过的文件。有冲突的文件会生成 `.new` 或 `.merge` 文件，处理后再运行 `devkit doctor` 确认。多个项目共用 CLI 时，先按[共享 CLI 使用边界](update.md#多个项目共用-cli)核查所有使用方，再决定是否恢复旧 wheel；已应用的项目模板按项目自己的 Git 记录审阅和恢复。发布、业务回退与制品回退分别按对应操作处理。分类规则见 [ADR 0017](../decisions/0017-define-file-classes-and-upgrade.md)。

## 在节点创建变更单

假设拆分树里已有 `domains/billing` 节点，在项目中运行：

```sh
devkit change new domains/billing add-export-csv
```

打开命令输出的 `proposal.md`，写清目的与验收条件。在同目录的 `delta.md` 写规格差异，在 `tasks.md` 列出施工项，待提案确认后开工。三份草稿使用该节点自己的 `changes/_template/`。提示重名时，先打开已有提案核对。

## 管理技能

技能源文件在 `toolkit/skills/<名字>/SKILL.md`，命令会同时重新生成 Claude 与 Codex 两边的适配文件。

```
uv run devkit skill list
uv run devkit skill new my-skill --tier standard
uv run devkit skill disable my-skill
uv run devkit skill enable my-skill
uv run devkit skill remove my-skill
```

devkit 自带的技能只能停用，不能删除。

## 记录或上报反馈

用户主动记录，或遇到重复返工、异常成本、明显负担或审核拒绝时，可用以下命令保存一条私有反馈，并从当前项目读回。按[安装手册示例](../../src/devkit/templates/project/docs/manual/how-to.md#记录或上报反馈)核对获准的回执，记录已核位置及用量。资料缺失时标未知，原文按需读取。

```sh
id=$(uv run devkit feedback record --owner unknown --kind bug "描述已发生的情况，附已核证据或写明待补")
uv run devkit feedback show "$id"
```

用户授权模型整理后，可用 `uv run devkit feedback assist "$id"` 处理指定记录。获准上报时，可按下例选取整理建议作为待审阅内容，或明确提供可共享标题和正文；先核对完整预览和指纹。

```sh
repo=zhimiyouwu33/workflow-kit
uv run devkit feedback prepare "$id" --repo "$repo" --owner kit --suggestion
uv run devkit feedback preview "$id"
uv run devkit feedback send "$id" --approve '粘贴预览显示的完整指纹'
```

也可跳过助手，显式提供可共享字段：`devkit feedback prepare "$id" --repo "$repo" --owner kit --title "标题" --body "摘要正文"`。`export` 只输出可共享 Markdown。发送前需由用户逐单批准；自动发送须先运行 `devkit feedback policy allow --repo "$repo" --kind idea` 明确开启，再仅对经确认可公开的短摘要使用 `prepare ... --shareable`。用 `devkit feedback policy off` 关闭该项目策略。`$devkit-report-feedback` 是技能入口；`devkit-feedback` 是用户级 Codex 角色。使用已更新 CLI 后，先预览模板升级，再运行 `devkit gen --install-user` 查看角色安装计划，确认后加 `--yes`。

## 手动启动技能

Claude Code 里输入 `/devkit-<名字>`，Codex 里输入 `$devkit-<名字>`。上游技能使用原名，如 `$tdd`。按[中文场景与调用示例](reference.md#技能怎么选)区分允许自动和仅手动的技能；需要独立助手时见[子 Agent 委派示例](reference.md#子-agent-怎么委派)。

## 安装 Codex 用户级配置

共享 hooks 与角色可安装到 Codex 用户配置。仅需本项目角色时，按[项目专用入口](update.md#项目专用入口a10)预览可信项目配置。不加 `--yes` 只打印计划，不写文件。

```
uv run devkit gen --install-user
uv run devkit gen --install-user --yes
```

## 跑测试与检查

```
uv run devkit test -- tests/test_tree.py
bash scripts/check.sh
uv run ruff check src tests
uv run ruff format --check src tests
```

按[工程规范](../engineering.md)选实际受影响的检查。Python 可传路径、用例 ID、`-k` 或 `-m`，Node 可传用例文件、目录或 `--test-name-pattern`。确认指定用例实际执行，查看摘要中的计数、跳过和日志位置。重大公共变化、联合候选、发布和无法排除的风险做必要全量，`devkit test` 保留无参全量入口。

## 拆分到发布的流程

新项目先用 `devkit init` 在空目录安装底座；已有源码用 `devkit adopt`。底座就绪以后，全流程分 14 个阶段，门禁见 [workflow-lifecycle.md](../design/workflow-lifecycle.md)。技能正文在 `toolkit/skills/`，这里只列各阶段用什么。Claude Code 里用 `/devkit-<名字>`，Codex 里用 `$devkit-<名字>`。

| 序号 | 阶段 | 技能或命令 |
|---|---|---|
| 1 | 讨论 | `devkit-kickoff` 第 1 步 |
| 2 | 选型 | `devkit-select-tech` |
| 3 | 设计落档 | `devkit-kickoff` 第 2 步 |
| 4 | 初始化 | `devkit-kickoff` 第 3 步，按需运行宿主自己的初始化命令 |
| 5 | 拆分 | `devkit-split`，新增节点用 `devkit-add-node`（`devkit node add`） |
| 6 | 骨架 | `devkit skeleton check` |
| 7 | 派发 | `devkit-accept`（先起草验收测试），再 `devkit-spawn`（`devkit spawn`） |
| 8 | 施工 | 节点 Agent；需求变更用 `devkit-change-intake` |
| 9 | 交接 | `devkit-handoff`（`devkit handoff`） |
| 10 | 评审 | `devkit-reviewer` 子 Agent |
| 11 | 集成 | `devkit-integrate`（`devkit git checkpoint`、`devkit git integrate`） |
| 12 | 验收 | `devkit-accept`（集成后），用户确认 |
| 13 | 发布 | `devkit-release`（`devkit release`），用户确认后推送 |
| 14 | 回退 | `devkit-rollback`（`devkit rollback`） |

流程里有两个人工确认点：验收通过后由用户确认，发布前由用户明确同意。`devkit-accept`、`devkit-integrate`、`devkit-release`、`devkit-rollback` 只许手动启动。

## 实验线故障排查

| 现象 | 处理 |
|---|---|
| init 提示目标非空 | 确认是正确的已有项目和版本，先提交或备份现有工作，再用 `devkit adopt`。检查 `.devkit/proposed/` 中的建议。 |
| 再次接入已经有清单的项目 | 核对清单中的项目名、语言和标识。解决待合并项用 `devkit adopt --done <路径>`，更新模板先看 `devkit upgrade --dry-run`。 |
| 嵌套节点派发失败 | 核对提示中的集成分支、提交和缺失的节点文件。审查并同步该分支后重试。若确实要沿用旧版本，使用 `devkit spawn <节点> --base <集成分支的提交号>`；该提交必须已有节点、入口与声明的契约。 |
| 只测相关 Python 用例，或项目已启用 testmon | Python 选一个用例可用 `devkit test -- tests/test_api.py::test_create`，也可在测试文件后加 `-k`。显式筛选未命中时查看真实退出码、日志和 JUnit；空项目、全部跳过和实际通过各自报告。项目启用了 pytest-testmon 时，模板、配置、其他进程或共享资源的变化可能漏选。把实际消费者作为路径传入，例如 `devkit test -- tests/test_template.py --testmon-noselect`，或使用该插件的 `--no-testmon` 禁用加速后运行所选范围。插件无需装入 Kit。 |
| 节点测试通过，发布仍被拒绝 | 从同一候选提交运行 `devkit test -- modules/integration/tests`。检查缺失、失败、全部跳过的用例和摘要里的原始日志，修复后再看发布计划。 |

验收要记录受测提交、共同用例范围和计数。骨架标签记载骨架检查的历史提交；项目发布还需要当前结果和用户确认。旧项目接入后保留源码布局，逐项登记区域与现有路径，并按原项目的命令验证构建和测试。

## 构建和发布 devkit

在 devkit 仓库运行 `python3 scripts/build-release.py`。默认输出到 `dist/`，其中有轮子、源码包、`devkit.pyz` 和 `SHA256SUMS`。再次构建可用 `--out-dir <空目录>` 保留上次的结果。

对已提交的候选版本运行安装验收。以下命令在仓库根目录运行，用同一提交的安装包、Git 源和单文件分别建立新项目、检查文档和适配文件。

```sh
source_url=$(python3 -c 'from pathlib import Path; print(Path.cwd().as_uri())')
bash scripts/check-release.sh dist "git+${source_url}@$(git rev-parse HEAD)" 0.1.0
```

维护者核对 `src/devkit/__init__.py` 中的版本，取得用户对提交和版本的发布批准后，将候选提交推到 `main`。该提交的 CI 通过后，再为同一提交打 `vX.Y.Z` 标签并推送。发布工作流复用 CI，检查标签和包版本、构建并通过三种安装验收后，上传四个附件到 GitHub 私有发布页。

发布后将四个附件下载到新的空目录。再次运行上面的验收脚本，传入下载目录、`git+https://github.com/zhimiyouwu33/workflow-kit.git@<该标签的完整提交号>` 和版本号。私有 Git 安装使用本机已有的仓库读取凭据。

## 更新说明书

行为或命令变化后，重新生成参考并检查：

```
uv run devkit docs
uv run devkit docs --check
```

叙述部分由技能 `devkit-manual` 维护。

## 调用专职绘图助手

在已安装角色的 Codex 会话说「让 devkit-diagrammer 根据当前提交画节点派发的成功与拒绝流程，交付离线 HTML」，或输入 `$devkit-diagram 根据已批准的设计画一张 Mermaid 图`。需要更新时给出已有图的入口和发生变化的范围。可独立读图的版本见[派发试点](../design/dispatch-view/README.md)。

首次在本机准备交互渲染器时，克隆标签 `v3.3.2` 到 `~/.local/share/devkit/tools/archify-3.3.2`，核对 HEAD 为 `a0199aab7bc1e87821c286f9b297afb8f98894ec`，在其 `archify/` 运行 `npm ci --ignore-scripts` 和 `node bin/archify.mjs doctor`。保留整个目录、锁文件及许可证。角色安装先用 `devkit gen --install-user` 看计划，确认后加 `--yes`。需要离线 Mermaid 时，试点使用独立安装的 Mermaid CLI 11.12.0 和本机 Chrome。

更新图时在独立候选目录渲染，保存完整回执。通过后按既有 Git 评审提交源、产物、回执及输入指纹。回退用原图提交恢复整组文件；卸载角色时只移除用户目录中与 Kit 生成物相同的 `devkit-diagrammer.toml`。其他项目使用已确认的图和角色版本。

本机新增角色后新开 Codex 会话。子会话若不能启动渲染器，保留图源并由主线在独立候选区用固定 CLI 渲染。Linux 试点通过只读挂载源和其余工作树、只开放候选区完成交付，再用本机 Chrome 验证同一哈希的 HTML。父会话若有完全写权限，角色提示本身不能隔离文件。

## 更新说明

对文档助手说「整理已验收修复的更新说明」，或在 Codex 调用 `$devkit-release-notes`。在[根更新说明](../../CHANGELOG.md)查看按版本保留的用户影响。`notes.py draft --base <上一个用户发布标签> --candidate <候选提交>` 从提交范围生成草稿；中间 Git 标签只有在 GitHub 有实际发布记录和附件时才算用户版本。核对已回退、部分接回和遗漏项后，发布章节与发布页使用同一正文。打标签和发布仍由负责人确认。

## NLY 隔离试点操作单

目标是用已安装的实验版复原一条可复跑的旧流程。按[安装步骤](quickstart.md#安装)选择已发布版本，记录 `devkit --version` 与制品摘要。历史 a2 复现须另外固定 a2 制品。在选定的 NLY 工作树根目录打开终端，核对分支、提交、未提交文件和可用空间。多个工作树各有用途，选定能代表这次验证的版本后再继续。

```sh
git status -sb
git rev-parse --show-toplevel HEAD
git worktree list
df -h "$HOME"
```

在同一终端运行下面一组命令。新目录位于用户主目录，须有空间存放 Git 历史与检出。清单记录未提交文件名，副本只包含已提交的代码；本地数据、未跟踪文件、子模块与 LFS 对象需单独核实。运行后比对打印的两个提交号，并保留输出的试点路径。

```sh
src=$(git rev-parse --show-toplevel) &&
  base=$(git -C "$src" rev-parse HEAD) &&
  trial=$(mktemp -d "$HOME/nly-kit-pilot.XXXXXXXX") &&
  devkit brownfield start "$src" "$trial/intake" --revision "$base" &&
  cd "$trial/intake/project" &&
  git rev-parse HEAD &&
  devkit brownfield status
```

确认当前目录为 `$trial/intake/project`。已有 `.devkit/manifest.json` 时运行 `devkit upgrade --dry-run`，核对升级内容再应用。首次接入运行 `devkit adopt . --name NLY`，用 `git status --short` 核对生成文件与待合并建议，保留 NLY 原有规则。确认技能已生成后在该副本启动 `codex`，发送以下首条消息。

> $devkit-brownfield 本次只验证 NLY 的一个旧流程。请先核对固定提交，列出一个能离线复跑的关键用户流程、真实入口、旧源码与测试路径、历史设计冲突及未证项。只在本副本整理蓝图与责任映射，给出测试范围供我批准。沿用离线夹具，保持服务、生产数据与远端原状。

在副本按 NLY 已登记的锁文件准备独立测试环境与脱敏夹具。核对 `docs/architecture/00-overview.md`、`docs/architecture/ownership.toml` 和选定的离线用例，审阅后在副本提交，确保工作树干净。按下一节用真实批准记录与实际测试路径运行 `approve`、`verify`。**试点通过条件**为指定用例实际通过至少一项、当前提交有对应基线回执，且原 NLY 工作树的分支、HEAD 和工作区状态与开始时一致。缺数据或用例时登记缺口并停在调查阶段；这里即可结束首轮验证。试用发现 Kit 问题可在副本运行 `devkit feedback record --owner kit --kind idea "建议内容"` 先记在本地。

## 存量项目的基线与联合候选

在接管副本按 [快速开始](quickstart.md#在新目录接管旧项目) 恢复蓝图，登记节点路径。例如 TOML 表 `[nodes."domains/rates"]` 下可写 `paths = ["rates", "legacy-tests/rates"]`。公共合同留给总包，测试范围选已有产品的真实关键旅程。

```sh
devkit brownfield status
devkit brownfield approve --scope journey --decision '负责人已批准的决定编号'
devkit brownfield verify
devkit spawn domains/rates
devkit brownfield candidate ../joint-candidate --base <已验基点SHA> --select domains/rates=<成果SHA>
devkit brownfield promote <通过的联合候选SHA> --yes
```

批准动作需要能回查的真实决定。旧范围发生变化要重验。切换区域实验时先交回同域写权，从基点新建实验工作树，选中的提交沿候选流程接回。候选失败后保留其目录以便查证，再用新目录验证修复。回退仍走已有 `devkit rollback` 的预览与批准。只在授权副本中使用这些操作。


## 从总蓝图到联合候选

1. 新项目运行 `devkit init <目录>`。旧项目先用 `devkit brownfield start <已有仓库> <独立目录> --revision <SHA>`，在副本接管并恢复原有旅程。核对需求、运行入口、数据写者与存量行为，从项目内点名适用的专业技能。进入项目后运行 `devkit skill list` 可核对来源和启用情况。
2. 在 `docs/architecture/00-overview.md` 给出逻辑职责、实际产品入口、公开契约、失败语义、区域接回次序。用 Diagrammer 登记目标组件及关键运行流。旧项目另给出现状及保留、迁移与回退。Split 此时预览工作树，填写树、SPEC、契约、验收及物理布局。
3. 编写 `docs/architecture/layout.toml`。下例为有持久状态的订单项目。将所引用的资料、测试和验证工具的锁文件提交到 Git 并登记文档索引。多个视图可以引用同一份有实际内容的设计。散布的产品目录在 `ownership.toml` 映射到实际写者。单包采用默认节点路径时可省略映射。

```toml
route = "new"
author = "orders-design"
architecture = "docs/diagrams/components.mmd"
flow = "docs/diagrams/submit.mmd"
policy = "docs/architecture/operations.md"
scope = "journey/test_submit.py"
targets = ["orders/public.py", "clients/command.py"]
shared = ["journey", "docs", "contracts", "pyproject.toml", "uv.lock"]
inputs = ["pyproject.toml", "uv.lock"]
boundary_tests = ["journey/test_import_boundaries.py"]
```

4. 存量路线使用 `route = "existing"`，填写 `as_is` 和 `migration` 两个来源路径。已批准的跨领域单向公开边使用 `[[public_edges]]`，分别给出 `caller`、`provider` 和 `interface`，并在顶层 `boundary_tests` 指定实际运行源码边界工具的项目测试。把相应的锁、例外和工具配置列入 `inputs`。多个区域暂缺适用的源码检查时，必须用 `boundary_exemption` 说明原因和未覆盖范围。有跨领域公开边时必须运行边界测试。`retain` 列出需要保留的旧路径，`retire` 列出批准撤除的旧路径。
5. 运行 `devkit design inspect`。独立 Reviewer 从该提交和指纹核对规格、工程及失败反例。修正后重审，把实际结果登记到 `docs/architecture/design-review.toml`。下例中的身份、指纹、结论和路径均须替换为本次已核实的记录。将依据文件和审核记录提交后，按负责人决定执行 `devkit design approve --decision "<批准记录>"` 和 `devkit design verify`。

```toml
reviewer = "项目独立审查者"
fingerprint = "<design inspect 输出的完整指纹>"
specification = "pass"
engineering = "pass"
evidence = ["写明核对的真实入口、反例及修正结果"]
evidence_files = ["docs/architecture/design-findings.md"]
```

6. 从同一基点运行 `devkit spawn <叶节点> --base <完整提交>`。区域按 SPEC 施工，通过 handoff 及独立代码评审后由总包接回。布局、公共合同等变化须定向复核。未改公共输入的局部任务沿用原设计批准，按当前提交复验行为。
7. 使用 `devkit brownfield candidate <独立候选目录> --base <SHA> --select <节点>=<提交>`，每个参与区域给一项 select。运行 `devkit design reconcile` 查目标目录与实际 Git 树。源码依赖由项目工具验收，真实运行及跨端行为由测试验收。新增行为可将独立用例写进 `modules/integration/tests/receipt_cases.py`，用布局顶层的 `candidate_tests` 显式列出；该文件在设计时固定，联合候选逐项执行。常规骨架仍运行已有的自动发现套件。
8. 在本地试点批准接回后，`devkit brownfield promote <候选 SHA> --yes` 快进 `main`。执行 `devkit design advance <参与节点>` 同步已合入的区域，再用 `devkit git tidy` 清理已合入的施工工作树。下一轮对当前提交执行 `devkit design verify` 后正常派发。只有设计依据或审核证据改变才需重新批准。

升级前保存项目提交和当前 CLI 版本，在干净副本中先执行 `devkit upgrade --dry-run`。同名宿主技能冲突先确认归属，保留自定义文件，再执行升级。出现 .merge 或 .new 时审阅差异。在途任务按原提交及原工具链完成。回退时同时还原项目提交、锁文件及对应的 CLI 安装；未提交数据独立备份。

若 Codex 的同名用户技能被优先启用，可在该项目目录运行以下命令，只为新开的会话选择列出的项目副本。普通会话仍按宿主现有选择启动。

```sh
selection=$(devkit skill codex-config tdd codebase-design) && codex -c "$selection"
```

参数使用已安装的 Codex CLI 读取当前生效设置。它保留无关技能的选择，项目固定技能缺失、已停用或项目副本有改动时会提示原因。不同工作树的绝对路径不同，要在实际施工树中运行。

## 局部规格与联合工单

仅当设计独审能列清公共错误语义、状态写者、可变的私有源码和足以区分它们的测试时，才在 `docs/architecture/layout.toml` 启用局部模式。旧项目不填，仍固定整份 SPEC。例：

```toml
ticket_books = ["modules/a/changes"] # 也可登记一份固定的 tasks.md
[local_specs.a]
checks = ["journey/test_receipt.py"]
public_sources = ["app/entry.py", "app/store.py"]
private_sources = ["app/internal_label.py"]
```

公共实现和测试按原字节固定；变动私有源码时，在正式线已确认增量的 tasks.md 记录 `- 已核私有成果：路径 完整Git-blob`，不是施工者在自己分支自批。即使区域已确认成果，也不能仅凭该标记放行代码；公共行为不能证明未变时，默认升级到独审。私有源码只允许列入已登记写域内的普通文件。未分类的区域实现按公共输入处理。普通文本编辑仍须复核。区域 SPEC 末尾的 `## 已验局部增量` 只收 `- 完整提交:modules/a/changes/fix-label/delta.md`；该可达提交必须含已确认的 proposal、delta 和 tasks。同一规格不再誊写一次。公共引用、公共语义有疑问或不能证明只影响本区时，停止并定向独审。

受影响代码定点独审仍写原 `design-review.toml`，不用另一份审批台账：`[[implementation_review]]` 记 `node`、`path`、`before` 和 `after` 两个确切源码 blob、`cases = ["journey/test_receipt.py::test_denial_keeps_receipt"]`。仅支持文件中的普通顶层 pytest 函数：按完整 `相对文件.py::test_名称` 单独选择并核对报告的文件、模块归属和唯一实际通过结果；同名类方法不能抵替。其他烟测成功、跳过或缺失都不能顶替。此快捷方式不适用于未证明的其他语言宿主，用常规复核。范围无法确定时不登记。
局部规格要写入有效 SPEC 时，由负责公共边界复核的人核对增量文字与真实入口的行为。涉及所有入口、契约或拒绝后状态的变化走公共设计审核。若决定只影响本区域，在正式线原有 `docs/architecture/design-review.toml` 末尾追加 `[[local_spec_review]]`，仅填写 `node`、`folder` 和 `source`。后者是包含已核 proposal.md、delta.md、tasks.md 以及当时私有源码的完整提交。已有公共审核原文及证据保留。旧项目已有自由文字附录时，首次复验须回到历史来源核对三份原文，并在原审核文件补登记。更新已声明私有实现时，在同一文件追加 `[[implementation_review]]`，绑定实际前后 blob 和具名边界用例，tasks.md 登记准确成果。下轮以前一轮接回的源码为起点。到新基点执行 `devkit design verify`，按需 advance、派发或复用。定点审核复用现有负责人和审核记录。

先讨论并确认 delta，区域实现后，在固定候选实跑共同旅程及 local checks。将增量引用合回 SPEC，变更单移到 archive；新 SHA 必须再次运行 `devkit design verify`。冷克隆不拷本机收据：存量项目在原 layout 声明 `source_revision` 完整源提交；在可达的原批准 SHA 按原决定重新登记，再切回交付 SHA 实跑。不能提供真实决定/可达原件就停，不能创建虚假授权。

已登记 changes 目录只读取活动变更的结构化 tasks.md，归档不再派发；已结算父票仍查原候选回执。有真实跨区依赖时，在已有 tasks.md 放唯一一段 `devkit-tickets` 围栏（内容为 TOML）。示例：

```devkit-tickets
parent = "P1"
journey = "journey/test_receipt.py"
[[tickets]]
id = "T1"
node = "a"
state = "done"
result = "app/store.py"
blob = "替换为已实现文件的完整 Git blob"
needs = []
[[tickets]]
id = "T2"
node = "b"
state = "ready"
result = "cli/receipt.py"
blob = ""
needs = ["T1:result"]
```

`blob = ""` 是待实施状态，不是成果。在同目录的 proposal.md 由负责人确认当前范围，写 `- 状态：已确认`、`- 确认：负责人及依据`、`- 已核规格：delta.md 的完整 blob`、`- 已核票据：tasks.md 的完整 blob`。内容变更后须重核本单，不重开全局审批；单独改状态不能授权。由总包在真实基点用 `git rev-parse HEAD:路径` 更新本单；不再建 tracker。状态可用 draft/blocked/ready/done。需要已批准的公共契约写 `T1:contract`，该前置票的 result 指向 contracts 下的固定原件；需要实现写 `T1:result`，勾选完成不能代替基点上可回读的结果。派发用 `devkit spawn b --ticket T2`；同一工作树开始新票用 `--reuse`，不清理在途工作。终验先固定所有必要成果的 blob。
`devkit brownfield candidate ../joint --base 完整提交 --select a=A提交 --select b=B提交 --close P1` 只有全部必要区域、结果和指定旅程一致且通过才产生父票结算记录。「未指定 --close」只代表这次选区集成，不能宣称父旅程结算。负责人另行批准后才可 promote。续派先在新基点 verify，再 design advance 指定区域；未并入提交和在途工作树不会被自动清理。
在施工工作树的根目录或节点目录运行 `devkit brief --root .`。正式派发将票号、节点和固定提交存入该工作树专用的 Git 引用 `refs/worktree/devkit-dispatch`。启动提示和新会话从该提交读原工单，给出票号、父票、工单位置、写域、区域测试、成果路径与共同旅程。按提示执行 `git show 完整提交:工单路径` 可查原文。预览和失败的派发保留上一次成功选择。切换分支导致引用失配时应回到登记工作树核对。此引用属于本机工作树，另一个克隆须重新按工单派发。
契约依赖在 SPEC 的“依赖”节写 `- 契约 名称 ^X.Y`，或沿用 `- requires: 名称 ^X.Y`。无依赖可写“无”。遇到 K005，按报错中的 SPEC、行号及原文改正后，再做契约检查、派发或预览回退。

架构实验、真实骨架及关键约束的操作见[持续开发中的架构验证](continuity.md#在项目中验证架构决定)。
