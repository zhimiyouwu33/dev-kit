# 待用户确认的问题

- 状态：有效（Q1 至 Q12、Q14 已于 2026-11-24 答复，答案只记在 `docs/progress.md`；Q13 待答）
- 更新：2026-11-24
- 用法：接手的 Agent 开工前，一次性把这里的问题用选择题问用户。每题给了默认值，用户不回答就按默认值推进，并在 `docs/progress.md` 记录

| 编号 | 问题 | 默认值 | 影响 |
|---|---|---|---|
| Q1 | 项目的正式名称是什么？ | `devkit` | 包名、命令名、文档标题 |
| Q2 | 「最终产物」是否按 `requirements.md` 中的四点理解：可安装的命令行工具、init 与 adopt、可升级、可发布制品？ | 是 | 整个路线图 |
| Q3 | 用户本地的操作系统？是否需要支持 Windows？ | Linux 与 macOS，Windows 后做 | hook 命令、`pre-commit` 脚本、路径处理 |
| Q4 | 最低 Python 版本？ | 3.11 | 是否能用 `tomllib` |
| Q5 | 分发方式：只做 GitHub 发布，还是也发布到 PyPI？ | 先 GitHub 发布和 `pipx install git+地址`，PyPI 后定 | 发布流水线、命名冲突 |
| Q6 | 仓库托管在哪里，是公开还是私有？ | GitHub，先私有 | CI 方案、许可证 |
| Q7 | 许可证？ | 暂不设，由用户决定 | 发布 |
| Q8 | 首批要提供的语言模板？ | Python 与 Node | K6 的工作量 |
| Q9 | 本项目自己要不要拆成多个节点，还是先作为单节点？ | 先单节点，Phase 1 结束后评估 | 工作方式 |
| Q10 | Codex 是否是日常使用的工具？如果是，用 CLI 还是 IDE 扩展？ | CLI | Codex 的 profile 在 IDE 扩展里不支持 |
| Q11 | 是否需要兼容 Claude 和 Codex 之外的工具（Cursor、Gemini CLI 等）？ | 不主动适配，AGENTS.md 本身是通用的 | 适配层范围 |
| Q12 | 目标项目的工作流里，「验收」和「发布」是否需要人工审批点？ | 验收后、发布前各有一个人工确认 | `accept`、`release` 技能 |
| Q13 | 接入已有项目时，A2 要求不修改已有文件，但已有的 `CLAUDE.md`、`AGENTS.md` 不改就过不了 A3、A4 的检查，怎么处理？ | 不修改；把建议版本写到 `.devkit/` 下并报告，用户合并前检查对这两个文件只给警告 | A2 至 A4、`adopt`；Phase 2 前需要答复 |
| Q14 | devkit 提供的子 Agent 与技能是否统一加前缀（如 `devkit-reviewer`），以避免和用户全局配置重名？ | 不加前缀，`doctor` 报告重名，由用户决定 | K4、F3、F5；Phase 1 前需要答复，先实测重名时哪个生效 |
