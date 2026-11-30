# 快速开始

当前已签收候选及固定安装包见[版本登记](../handoff/versions.json)。a19 的固定制品与受审设计流程见[签收与采用入口](../handoff/design-readiness/INDEX.md)。上一版 a17 的制品摘要和验收范围见[WK-PROJECT-ENTRY-01 最终签收](../requirements/changes/fix-project-entry/tasks.md#最终签收)。正式远端发布仍受发布门禁约束。

- 状态：有效
- 更新：2026-11-30
- 负责：devkit

本教程带你装好 devkit，新建或接入项目，并检查本机环境。

## 安装

需要 Python 3.12 或更高版本。a17 可从签收登记取得，正式发布待单独处理。选择已发布的稳定版或预发行版时，从对应发布页下载四件附件，逐项对照批准回执。[GitHub Releases](https://github.com/zhimiyouwu33/workflow-kit/releases)

需要使用大方案收件、领域归属和独立审核时，请使用 [a19 固定制品的独立槽入口](../handoff/design-readiness/INDEX.md)。该入口标明候选签收与正式发布的实际状态，以及怎样恢复原绑定。

下面从 Kit 检出目录运行签收核验，把 a17 附件导出到持久目录，再核对内部清单及 wheel 并安装到独立槽。示例使用尚未存在的制品目录和控制槽目录。

```sh
kit=/绝对路径/wk-main
artifacts="$HOME/.local/share/devkit/artifacts/a17-q1"
slot="$HOME/.local/share/devkit/control-a17-q1"
mkdir -p "$HOME/.local/share/devkit/artifacts" &&
  test ! -e "$artifacts" &&
  test ! -e "$slot" &&
  (cd "$kit" && python3 scripts/verify-release.py 0.2.0a17 fc3b5bbef7b1ded087ec23073a5a3deac914bc15 \
    --registry-ref 93c526af5566627c9efaa664ad8585a4c722ea01 --export "$artifacts") &&
  (cd "$artifacts" && sha256sum -c SHA256SUMS) &&
  printf '%s  %s\n' 'edfec8709774c21da9b0198c2d67f482b0b5d355583388ef4d794865ee7db519' "$artifacts/devkit-0.2.0a17-py3-none-any.whl" | sha256sum -c - &&
  uv venv --python '>=3.12' "$slot" &&
  uv pip install --python "$slot/bin/python" --no-index "$artifacts/devkit-0.2.0a17-py3-none-any.whl" &&
  "$slot/bin/devkit" --version
```

采用 a17 日常入口时，使用上述新控制槽配置一次中性目录，再为每个工作树选择已有固定 launcher。之后进入项目即可直接运行 `devkit`。首份 a17 使用者的控制槽迁移、项目核验及回退步骤见[工作树日常入口](update.md#工作树日常入口a17)。

有在途任务依赖现有 CLI 时，先用独立控制环境预览升级范围，步骤见[统一更新](update.md#首次使用)。

在 devkit 仓库里开发时，同步依赖并用 `uv run devkit` 调用：

```
uv sync
uv run devkit --version
```

## 新建项目

`devkit init` 在一个空目录里生成完整的项目骨架，并初始化 git 仓库。

```
uv run devkit init ../demo --name 示例项目 --lang python
```

示例采用仓库开发方式。已安装发布包时，后续命令中的 `uv run devkit` 直接写为 `devkit`。要建 Node 项目，把 `python` 改为 `node`。省略 `--lang` 会生成通用骨架。如果目录名无法用作包名，例如目录名全是中文，加 `--slug demo` 指定包名使用的项目标识。

在生成的项目根目录运行安装与测试命令。首次安装生成的锁文件随项目提交。

| 模板 | 安装依赖 | 运行测试 |
|---|---|---|
| Python | `uv sync` | `python3 toolkit/scripts/run_tests.py` |
| Node（24 及以上，另需 python3） | `npm install` | `npm test` |

新项目还没有节点时，测试摘要会显示「没有测试」。添加第一个节点后，同一命令会运行节点自带的样例测试。项目目录必须不存在或为空，已有代码的目录请用下一节的 `devkit adopt`。

## 接入已有项目

`devkit adopt` 在已有项目中补齐底座，保留用户原文件，同时维护自己的清单。在实验线，已接入的项目沿用原有清单；升级前先运行 `devkit upgrade --dry-run`。与已有文件冲突的内容写成待合并文件，由你确认后合并。

```
uv run devkit adopt ../existing --name 已有项目
uv run devkit adopt --done docs/STYLE.md --root ../existing
```

第二条命令用于确认某个待合并文件已经合并完成。

## 在新目录接管旧项目

安装一次 Kit 命令即可在不同项目中使用。从原项目旁边运行 `devkit brownfield start /路径/旧项目 /路径/接管目录 --revision HEAD`。目标目录须尚不存在。进入 `接管目录/project`，在这里运行 `devkit adopt . --name 项目名`，核对待合并文件，再从这个副本启动 Codex，输入 `$devkit-brownfield`。新建项目仍用 `devkit init`。

开发实验施工线从 Kit 仓库运行 `uv sync --frozen` 和 `uv run devkit --version`。历史实验线是 `feat/wk-design-01`；要让当前检出可从各项目直接调用，在 Kit 仓库执行 `uv tool install --reinstall .`。需要固定本机尚未推送的提交时，用 `uv tool install --reinstall "git+file:///Kit仓库的绝对路径@完整提交号"`。从远端装指定提交或标签可用 `uv tool install --reinstall 'git+https://github.com/zhimiyouwu33/workflow-kit.git@完整提交号或标签'`。从标签 `v0.2.0a5` 安装后，`devkit --version` 显示 `devkit 0.2.0a5`。可用 `devkit brownfield --help` 检查接管入口。更新已接入的项目，先在项目内运行 `devkit upgrade --dry-run` 查看模板差异。更新本机 CLI 和更新项目模板是两步。

## 自检

`devkit doctor` 检查本机环境、hooks、适配文件和重名问题，失败项会给出修复命令。

```
uv run devkit doctor --root ../demo
```

全部通过后，进入项目目录，先和 Agent 讨论项目，再写 `docs/architecture/00-overview.md`。常见任务见 [how-to.md](how-to.md)。
