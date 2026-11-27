---
name: devkit-report-feedback
description: "用户要求记一下 Kit 使用问题、反馈建议或上报 Issue 时使用。就地保存草稿，按用户授权准备和提交。"
model: haiku
effort: low
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
使用当前项目的 `devkit feedback record` 保存用户指定的事实。返回编号即可继续原任务。当前为 Codex 且已获准委派反馈助手时，使用 `devkit feedback assist 编号` 在独立 Codex 会话中处理；可在单独终端运行。只传递这一条资料，不复制聊天记录。其他宿主可用本宿主完成获准的草稿整理，再用 prepare 录入；启动另一宿主前须有跨宿主授权。业务需求采纳后沿用 change-intake。

要上报时，用 `prepare` 明确归属、目标和可共享标题、正文，读回完整预览及摘要指纹。用户同意后用 `send --approve 指纹`。自动发送仅适用于用户已开启相应项目政策且明确标记可共享的输入，使用 `prepare --shareable`。只有“记一下”时仅运行 record。用 `list`、`show` 或 `export` 恢复。详细参数见 `devkit feedback --help`。
