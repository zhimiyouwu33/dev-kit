# 操作指南

- 状态：有效
- 更新：2026-11-24
- 负责：devkit

按任务查步骤。每个任务只写命令和判断点；参数全集见 [reference.md](reference.md)。

## 升级项目

升级不会覆盖你改过的文件。先看计划，再执行：

```
uv run devkit upgrade --dry-run
uv run devkit upgrade
```

有冲突的文件会生成 `.new` 或 `.merge` 文件，处理后再运行 `devkit doctor` 确认。分类规则见 [ADR 0017](../decisions/0017-define-file-classes-and-upgrade.md)。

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

## 手动启动技能

Claude Code 里输入 `/devkit-<名字>`，Codex 里输入 `$devkit-<名字>`。只许手动调用的技能（如 `devkit-split`）不会自动触发。

## 安装 Codex 用户级配置

Codex 的 hooks 与子 Agent 装在用户主目录。不加 `--yes` 只打印计划，不写文件。

```
uv run devkit gen --install-user
uv run devkit gen --install-user --yes
```

## 跑测试与检查

```
uv run devkit test
bash scripts/check.sh
uv run ruff check src tests
uv run ruff format --check src tests
```

`devkit test` 只输出摘要；失败详情只读失败位置，不要把完整日志读进对话。

## 更新说明书

行为或命令变化后，重新生成参考并检查：

```
uv run devkit docs
uv run devkit docs --check
```

叙述部分由技能 `devkit-manual` 维护。
