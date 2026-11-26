# 快速开始

- 状态：有效
- 更新：2026-11-26
- 负责：devkit

本教程带你装好 devkit，新建或接入项目，并检查本机环境。

## 安装

拿到发布包后，用 Python 3.12 或更高版本运行。以下以 P5 标签 `v0.1.0` 为例。安装 Codex 实验线的步骤见仓库 [README](../../README.md#第一个项目)。访问私有仓库和下载附件需要仓库访问权限。

```sh
gh release download v0.1.0 --repo zhimiyouwu33/workflow-kit --dir devkit-download
cd devkit-download
shasum -a 256 -c SHA256SUMS
uv tool install ./devkit-0.1.0-py3-none-any.whl
devkit --version
```

四个附件下载齐全、三件制品校验通过后再安装。也可直接用 `python3 devkit.pyz --version` 运行单文件，或用 `pipx install git+https://github.com/zhimiyouwu33/workflow-kit.git@v0.1.0` 安装该标签的代码。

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

## 自检

`devkit doctor` 检查本机环境、hooks、适配文件和重名问题，失败项会给出修复命令。

```
uv run devkit doctor --root ../demo
```

全部通过后，进入项目目录，先和 Agent 讨论项目，再写 `docs/architecture/00-overview.md`。常见任务见 [how-to.md](how-to.md)。
