# 0023. 存量接管采用隔离副本与固定候选

- 状态：已采纳（Kit 夹具范围）
- 日期：2026-11-26

从本地 Git bundle 建立独立副本，记录固定提交、refs、工作树、未提交及未跟踪状态。用户检查历史差额并选择接入成果；蓝图沿用既有总览，物理写域采用版本化的 `docs/architecture/ownership.toml`。Git 元数据中单独保留本机批准与实测回执。正式线只在验证、确认后快进到同一联合候选。

## 上游取舍

在固定提交上核对以下原文与 MIT 许可证。Kit 使用原生 skill、标准库与 Git。调查清单以中文改写，可离线使用。没有安装第二套任务系统。

| 原件 | 采用方式及原因 |
|---|---|
| [DiUS 源码调查](https://github.com/DiUS/agent-toolkit/blob/ce859b342b9451a42d3a25e4628d0be039441d24/skills/codebase-discovery/SKILL.md) 与同版 knowledge-curation | 借鉴入口追踪、来源分类、未知项及局部过期；Kit 记录 Git 历史及运行证据。 |
| [GSD 接手](https://github.com/open-gsd/gsd-core/blob/a30fe5494975af5c4cdaf635e113879d42fd46b7/skills/gsd-onboard/SKILL.md) | 复用分阶段调查、恢复思想，采用 Kit 现有 STATE 及索引。 |
| [Matt Pocock 的局部边界](https://github.com/mattpocock/skills/blob/6f7f7831a625f040a8e06a0e7954826b87ce775a/skills/engineering/codebase-design/SKILL.md) | 用变化原因与公共接口质询拆分，最终规格由现有 split 管理。 |
| [OpenSpec 旧项目接入](https://github.com/Fission-AI/OpenSpec/blob/f1cd852f4edce22b8df9548a4df889172ca8ff25/docs/existing-projects.md) | 沿用 Kit 当前规格与增量提案；不增加 CLI 依赖。 |
| [已采纳的 Diagrammer](0022-select-diagram-renderer.md) | HTML 与 Markdown 使用同一现有角色，分别按现状、目标取证。 |

此设计以单 Git 仓库和经授权的本机测试为范围。bundle 只保全可达 Git 对象。工作区私有改动、外置对象、数据库和生产部署均需单独安排。测试由操作者评审后运行，Kit 的路径检查是接回门禁。
