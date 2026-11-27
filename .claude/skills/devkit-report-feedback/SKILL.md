---
name: devkit-report-feedback
description: "用户要求记反馈、上报 Issue，或明确复盘重复返工、异常成本、明显负担和审核拒绝时使用。用本地反馈留证，外发另按授权。"
model: haiku
effort: low
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
## 私有记录

用 `devkit feedback record` 保存一条事实，返回编号后继续原任务。普通任务沿原路径。复盘只读指定的已结束事件或回执，原文按需读取和核对。

用绝对路径，或登记了根目录的相对路径，加线程号、行号或事件 ID 定位原件。记录现象、观察到的用量及口径、可能原因和待补证据。路径缺失、线程有歧义、回执截断或用量字段缺失时保留缺口，用 `未知` 标明，避免推定原因。

`--owner` 表示反馈归属，取 `kit`、`project` 或 `unknown`。宿主、模型或未定原因写入 `unknown` 记录的私有正文。按验证结果选择删除、缩短、合并、改为按需、交程序、修正、保留或暂缓。局部经验回原票，已证实且可迁移的修改沿现有变更、审核和升级流程。操作例见 `docs/manual/how-to.md` 的「记录或上报反馈」。

## 整理与上报

`record` 和 `show` 就地保存、查阅。用户授权模型整理后，Codex 可用 `devkit feedback assist <编号>` 在独立会话处理指定这一条。其他宿主按获准方式整理后录入 `prepare`，启动另一宿主前须有跨宿主授权。

要上报时用 `prepare` 确定归属、目标与可共享标题、正文，并核对完整预览及指纹。用户批准后用 `send --approve <指纹>`。自动发送仅适用于用户已开启项目政策并以 `prepare --shareable` 明确标记的摘要。用 `feedback policy off` 关闭自动发送。用 `list`、`show` 或 `export` 恢复对应内容。参数见 `devkit feedback --help`。
