# 操作指南

- 状态：草稿
- 更新：{{日期}}
- 负责：{{项目名}}

本文按任务写步骤：做某件事该怎么做。由项目自己填写。

## 创建节点变更单

在项目中运行 `devkit change new <节点路径> <变更名>`，例如 `devkit change new domains/billing add-export-csv`。使用拆分树里已登记的节点，按输出路径打开提案，填写目的、规格差异和任务，确认后开始施工。

## 故障处理

## 记录或上报反馈

反馈先保存在当前项目对应的本机私有目录。已安装的 `v0.2.0a1` 不含此功能；在 Kit 仓库检出中可用 `uv run devkit` 运行当前本地版本。要更新全局 CLI，在该仓库运行 `uv tool install --reinstall .`。项目内先用 `devkit upgrade --dry-run` 审阅模板差异。

```sh
id=$(devkit feedback record --owner project --kind bug --assist "描述遇到的情况和期望结果")
devkit feedback list
devkit feedback show "$id"
```

不加 `--assist` 时，原文仅保存在本机；加上后，该条用户指定原文会发送给 Codex 模型，在独立会话整理建议。记录、模型整理和 GitHub 发布是分别触发的步骤。检查 `show` 的原文和建议后，明确指定仓库、归属与可共享标题和正文；`--suggestion` 只用于选取建议作为待审阅内容。发送前核对完整预览及指纹：

```sh
repo=owner/repo
devkit feedback prepare "$id" --repo "$repo" --owner project --suggestion
devkit feedback preview "$id"
devkit feedback send "$id" --approve '粘贴预览显示的完整指纹'
devkit feedback export "$id"
```

也可在 `devkit feedback prepare "$id" --repo "$repo" --owner project` 中显式提供 `--title "标题" --body "可共享摘要"`。`export` 只输出可共享 Markdown。自动发送须先用 `devkit feedback policy allow --repo "$repo" --kind bug` 开启，再对明确可共享的短摘要使用 `prepare ... --shareable`；用 `devkit feedback policy off` 关闭。`$devkit-report-feedback` 是技能入口；`devkit-feedback` 是用户级 Codex 角色。更新 CLI 后先预览模板升级，再运行 `devkit gen --install-user` 查看角色安装计划，确认后加 `--yes`。
