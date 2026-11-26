# Phase 5 计划：devkit 发布

- 状态：有效
- 更新：2026-11-26
- 负责：总包。用户批准本阶段由 Codex 接替 Sonnet，一次派一个施工方

## 发布契约

本阶段落实 K1、K7。沿用包名和命令 `devkit`，首个发布候选版本为 `0.1.0`。版本取自 `src/devkit/__init__.py`。devkit 自身用 `vX.Y.Z` 标签触发发布。目标项目的 `release/vX.Y.Z` 仍用于节点发布记录。

| 包 | 归属与交付 | 验收 |
|---|---|---|
| P1 构建 | 仓库维护命令放在 `scripts/`。沿用 ADR 0011 的 hatchling、标准库 zipapp 和 ADR 0012 的 uv | 一条命令生成轮子、源码包、`devkit.pyz` 和 `SHA256SUMS`。校验和覆盖三件制品；单文件包能读取语言模板、生成项目并执行检查 |
| P2 发布 | GitHub 标签入口放在 `.github/workflows/`，复用现有 CI 矩阵。构建与安装验收复用仓库脚本 | 标签版本与包版本一致，矩阵全过，轮子、同一提交的 Git 安装与单文件三条路径都能在干净环境运行 `--version`、`init` 和生成项目检查，才可发布 |
| P3 交付 | 安装说明进用户手册，维护步骤进操作指南。正式发布前由用户批准推送和标签 | GitHub 私有发布页有四个文件，重新下载后校验、安装、初始化并检查成功 |

本地验证使用临时目录和独立安装环境。发布至 GitHub 后单独记录标签、提交、工作流和下载验收结果。发布流程沿用 GitHub Actions 和已安装的 GitHub CLI。[工作流复用](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)；[发布命令](https://cli.github.com/manual/gh_release_create)（核对日期 2026-11-25）。

## 安装验收记录

| 入口 | 验收环境 | 本地结果 |
|---|---|---|
| 轮子 | 独立 Python 环境 | 版本为 `0.1.0`，Python 模板初始化、严格文档检查与适配文件检查通过 |
| Git | 隔离的 pipx 环境，安装来源固定到本地仓库提交 `29fa655` | 安装元数据中的提交一致，Node 模板初始化和两项检查通过 |
| 单文件 | 用 `python3 -I devkit.pyz` 启动 | 版本一致，Python 模板初始化和两项检查通过 |

三件制品的 SHA-256 均匹配。独立解开源码包后再次构建轮子，包内 229 个 devkit 文件逐字节相同。

## 私有发布验收

用户批准发布 `devkit v0.1.0`。[main CI](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/45780791923) 通过后，标签指向同一提交 `d5c1f53`。Ubuntu 与 macOS 的 Python 3.12、3.14 四组各通过 379 项、跳过 1 项。[标签工作流](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/45781066872) 通过全部 6 个任务，发布四个附件。

从[私有发布页](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/v0.1.0) 下载到新目录，三件制品均通过 `shasum -a 256 -c SHA256SUMS`。下载的轮子、远端 Git 提交、下载的单文件包分别报告版本 `0.1.0`，三者均能初始化项目并通过 `lint --strict`、`gen --check`。
