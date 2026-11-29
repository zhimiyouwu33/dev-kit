# devkit

WK-UPSTREAM-01 已通过网页主审并接回 main。a15 的精确安装包、现有项目升级和 NT 独立接入见[签收制品与发布进度](docs/handoff/upstream-assets/publication.md)。

已发布的实验版是 [`v0.2.0a11`](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.2.0a11)，稳定版是 `v0.1.0`。a14 为已接回 main 的本地验收候选，预发布草稿、固定制品和实际验证见[候选接手](docs/requirements/changes/add-architecture-evolution/acceptance.md)。历史施工线为 `feat/wk-design-01`，`v0.2.0a3+design.1` 和 `v0.2.0a3+design.2` 是中间 Git 标签，没有对应的 GitHub 发布包。历史更新按版本保留在[更新说明](CHANGELOG.md)。

第一次使用从[快速开始](docs/manual/quickstart.md)安装并建项目。遇到具体任务可查[操作指南](docs/manual/how-to.md)，选择技能或委派助手可查[中文调用示例](docs/manual/reference.md#技能怎么选)。两种宿主的确切调用名见[生成的完整清单](docs/agents/skills.md)。Agent 从[接手指南](docs/agents/guide.md)核对任务、写权和宿主入口。

首次安装实验版，或确认使用同一 CLI 的所有项目均可切换版本后，按以下步骤安装。多个项目共用安装时先查[共享 CLI 使用边界](docs/manual/update.md#多个项目共用-cli)。下载需要私有仓库访问权限。

```sh
download_dir=$(mktemp -d) &&
  gh release download v0.2.0a11 --repo zhimiyouwu33/workflow-kit --dir "$download_dir" &&
  (cd "$download_dir" && shasum -a 256 -c SHA256SUMS) &&
  uv tool install --reinstall "$download_dir/devkit-0.2.0a11-py3-none-any.whl" &&
  devkit --version
```

CLI 升级不会自动更新已有项目模板；进入项目后先运行 `devkit upgrade --dry-run` 审阅差异，再决定是否应用。完整安装步骤见[快速开始](docs/manual/quickstart.md)，模板更新与回退见[操作指南](docs/manual/how-to.md#升级-cli-与项目模板)。

a5 提供统一更新与同区双票。在途任务依赖旧 CLI 时，先按[统一升级指南](docs/manual/update.md)用独立控制环境预览更新。协作步骤见[持续协作指南](docs/manual/continuity.md)。

devkit 是供 Claude Code 和 Codex 共用的项目开发工具包。安装发布包后可用 `devkit init` 创建项目。维护工具包本身时，从这个仓库工作。

## 独立审核本地候选

审核 WK-DOC-CURATION-01 时，使用[候选交接](docs/handoff/curation.md)取得固定源码、制品校验清单、验收范围及恢复方法。

## 目标

做出一个可安装、可版本化升级的开发工具包：在任意项目里 `devkit init` 或 `devkit adopt`，得到统一的目录与文档规范、拆分与并行施工机制、可复用技能，以及从需求到集成、验收、发布、交接和回退的完整工作流，Claude Code 与 Codex 通用。本项目最终要产出可安装、可部署的发布版本。

## 第一个项目

需要 Python 3.12 或以上、Git 和 uv。下面的克隆命令用于开发 Kit 的 main 分支，不是用户安装入口；要安装已发布版本，请使用上面的发布包命令。已经在该分支的干净检出时，可从第三行开始。要复现实验，可在安装前切换到对应提交。开发者在 Kit 仓库可用 `uv tool install --reinstall .` 安装当前检出。

```sh
git clone --branch main --single-branch https://github.com/zhimiyouwu33/workflow-kit.git workflow-kit-codex
cd workflow-kit-codex
uv tool install .
devkit --version
devkit init ../demo --name demo --lang python
cd ../demo
uv sync
devkit lint
devkit test
```

`devkit` 命令位于 uv 的工具目录，Shell 找不到时用 `uv tool update-shell` 并重新打开终端。新项目会有 `.devkit/manifest.json`，文档检查应通过，首次测试可以显示零项。随后和 Agent 讨论目标，确认后写入 `docs/architecture/00-overview.md`，再决定是否拆分。已有项目从[接入指南](docs/manual/quickstart.md#接入已有项目)开始。

## 安装稳定版 v0.1.0

需要稳定版时，从 [v0.1.0 私有发布页](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.1.0)下载同版四个文件，在下载目录运行 `shasum -a 256 -c SHA256SUMS`。校验通过后运行 `uv tool install --reinstall ./devkit-0.1.0-py3-none-any.whl`，再用 `devkit --version` 检查版本。单文件入口为 `python3 devkit.pyz --help`。安装和创建项目的完整步骤见[快速开始](docs/manual/quickstart.md)。

## 历史接手包的启动方式

1. 解压到本地一个空目录，进入该目录，运行 `git init`，再运行 `git add -A && git commit -m "chore: import handoff package"`
2. 运行 `git config core.hooksPath githooks`，再运行 `bash scripts/check.sh`，应显示「全部通过」
3. 在该目录启动当前宿主，把 `docs/handoff/kickoff-prompt.md` 里的「提示正文」交给总包

## 环境要求

- Python 3.12 或更高（用户 2026-11-24 确认；脚本用了 `tomllib`）
- git
- uv（依赖与虚拟环境管理，<https://docs.astral.sh/uv/>）
- 可选：`mmdc`（Mermaid 命令行），用于校验图的语法，`bash scripts/check.sh --mermaid`
- Windows：种子里的 hook 命令和提交前钩子假定类 Unix 环境，Windows 支持在路线图里

## 开发

克隆后运行一条命令建立开发环境（同步依赖、启用提交前钩子、跑自检与测试，可重复运行）：

```bash
bash scripts/dev-setup.sh
```

常用命令：

- 测试（摘要输出）：`python3 toolkit/scripts/run_tests.py`；完整输出：`uv run pytest`
- 检查：`bash scripts/check.sh`；代码风格：`uv run ruff check src tests` 与 `uv run ruff format --check src tests`
- 构建发布制品：`python3 scripts/build-release.py`
- 命令行：`uv run devkit --help`

## 目录

```
README.md  AGENTS.md  CLAUDE.md
docs/
  INDEX.md  STYLE.md  NAMING.md  tech-stack.md  roadmap.md  progress.md
  requirements/   需求规格、对话摘要、待确认问题
  design/         方案、全流程、目标产品架构、种子现状、兼容性矩阵、图
  research/       业界调研
  decisions/      ADR
  handoff/        给接手 Agent 的启动提示
seed/toolkit-template/   种子：完整的目标项目模板（只读参照）
toolkit/ .claude/ .agents/ .codex/ githooks/   从种子安装的副本，让本项目现在就能用技能、hook 和检查
scripts/check.sh         接手包自检
```

## 版本与验证记录

`v0.1.0` 已发布，构建、安装与下载验收见[发布记录](docs/design/phase5-plan.md)。工具包的使用方法见[用户手册](docs/manual/quickstart.md)，接手维护见[Agent 说明书](docs/agents/guide.md)。

早期种子的手工检查范围见[种子记录](docs/design/seed-status.md)。Claude Code 与 Codex 的 hook、技能和子 Agent 实测各有适用环境，见[兼容性记录](docs/design/compatibility.md)。规则文本提供指引，能自动拦截的条件由 hook、提交检查或 CI 实现。

Codex 专职绘图助手的[调用、更新和回退](docs/manual/how-to.md#调用专职绘图助手)及[试点图](docs/design/dispatch-view/README.md)。

项目设计、审核和派发见[从总蓝图到联合候选](docs/manual/how-to.md#从总蓝图到联合候选)。
