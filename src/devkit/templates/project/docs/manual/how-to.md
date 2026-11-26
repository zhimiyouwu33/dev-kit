# 操作指南

- 状态：草稿
- 更新：{{日期}}
- 负责：{{项目名}}

本文按任务写步骤：做某件事该怎么做。由项目自己填写。

## 创建节点变更单

在项目中运行 `devkit change new <节点路径> <变更名>`，例如 `devkit change new domains/billing add-export-csv`。使用拆分树里已登记的节点，按输出路径打开提案，填写目的、规格差异和任务，确认后开始施工。

## 故障处理

## 记录或上报反馈

反馈随实验版 `v0.2.0a2` 提供。安装后运行 `devkit feedback --help` 检查入口。原始反馈按项目保存在本机私有目录。已有项目先用 `devkit upgrade --dry-run` 审阅模板差异。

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

## 工程规范和设计参考

从仓库根的 `docs/engineering.md` 查看生效条目。可以说“用 devkit-engineering 看这个接口的失败处理”，提供路径和典型调用。只需一般修复时沿用原任务。旧项目使用 `devkit upgrade --dry-run` 预览，升级冲突查同路径的 `.new` 或 `.merge`。首次 adopt 的冲突到 `.devkit/proposed/` 审阅，将规范入口补到项目已有的 AGENTS.md 或索引。在途工作按原派发提交评审。

Codex 用户级 Reviewer 的更新用 `devkit gen --install-user` 查看计划，审阅后加 `--yes` 安装并新开会话。也可让只读评审员直接读取本项目的 `toolkit/agents/reviewer.md`。
