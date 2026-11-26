# 0024. 安装后的反馈收集与提交

- 状态：已采纳
- 调研日期：2026-11-26
- 影响：Kit CLI、Agent 技能、消费项目的需求受理

建议复用 Kit 的变更单和 GitHub Issues，补充本地草稿、归属选择及发送回执。GitHub CLI 只在选择远端提交时需要。首版建议新增按需调用的 Codex 反馈角色，复用文档员已有的 Luna/high 档位。模型整理反馈，Kit 的发送器使用已有 gh 通道。独立会话、最少输入、发送权限和两种授权方式见[反馈提案](../requirements/changes/archive/add-feedback/proposal.md)。

| 已核对的原件 | 可复用部分 | 接入取舍 |
|---|---|---|
| [Matt Pocock 的项目跟踪器配置技能](https://github.com/mattpocock/skills/blob/main/skills/engineering/setup-matt-pocock-skills/SKILL.md) | 每个项目选择 GitHub、GitLab 或本地 Markdown，并把选择写进项目约定 | 借鉴按项目选择目的地。整套安装还会配置术语与分流标签，Kit 已有对应约定。 |
| [GitHub 社区技能 github-issues](https://github.com/github/awesome-copilot/blob/main/skills/github-issues/SKILL.md) | 区分缺陷与功能请求、组织正文、返回工单链接 | 借鉴反馈模板和回执。首版不需要完整的项目字段、里程碑或 MCP 配置。 |
| [GitHub CLI 创建](https://cli.github.com/manual/gh_issue_create)及[查重](https://cli.github.com/manual/gh_issue_list) | 显式指定仓库，用正文文件创建 Issue，查询已有记录 | 直接复用安装好的 gh。缺少 gh 时保留草稿，使用者可手工递交。 |
| Kit 的 change-intake、change new 和 release-notes | 项目已有节点规格、审批和版本说明 | 业务需求在负责人选择立项后接入已有流程；记录现场问题只需轻量草稿。 |

已只读核对本项目私有仓库开启了 Issues。不同使用者的提交权限须在实际发送时判断。外来技能按原件设计调研，本提案不复制其代码。实施时若改为分发上游内容，应先固定源码版本并核对许可证。

首版以可导出的 Markdown 和远端 URL 作为交换格式。更换工单平台只影响提交步骤。离线、跨仓材料披露及重复提交的具体约束见[反馈工作包](../requirements/changes/archive/add-feedback/delta.md)。
