# 快速开始

- 状态：有效
- 更新：2026-11-24
- 负责：devkit

本教程带你从零装好 devkit，建出一个新项目或接入一个已有项目，并确认环境没有问题。全程四步，每步一条命令。

## 安装

在 devkit 仓库里同步依赖，之后用 `uv run devkit` 调用：

```
uv sync
uv run devkit --version
```

## 新建项目

`devkit init` 在一个空目录里生成完整的项目骨架，并初始化 git 仓库。

```
uv run devkit init ../demo --name 示例项目
```

目录必须不存在或为空；非空目录请用下一节的 `devkit adopt`。

## 接入已有项目

`devkit adopt` 把 devkit 的文件加进已有项目，不修改任何已有文件。与已有文件冲突的内容写成待合并文件，由你确认后合并。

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
