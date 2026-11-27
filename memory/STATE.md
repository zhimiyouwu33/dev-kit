# Codex 线路接手状态

- 更新：2026-11-27

WK-DOC-CURATION-01 已从 a5 收尾接回本地产品候选 e936a00。已批准的分层交接、固定源码、制品和已验范围见[独审者入口](../docs/handoff/curation.md)。工作分支 change/toolkit/add-curation，正式发布与推送待负责人单独决定。

本地 Linux 全量 541 项、R2 发布专项 12 项通过，最终 wheel 已从已发布的 a5 实跑带票升级、联合接回与兼容版本前进回退。

当前可安装实验版是 GitHub 预发布 `v0.2.0a5`，有轮子、源码包、`devkit.pyz` 与 `SHA256SUMS`；稳定版是 `v0.1.0`。中间标签 `v0.2.0a3+design.1` 和 `v0.2.0a3+design.2` 没有发布包。实验施工线为 `feat/wk-design-01`。用户入口见 [README](../README.md)、[更新说明](../CHANGELOG.md) 与[快速开始](../docs/manual/quickstart.md)。

R2 派发与接回修复随 a4 交付：509 项全量、12 项定向通过，覆盖合成项目；细节见[复验工单](../docs/requirements/changes/fix-delivery/tasks.md)。稳定版 P5 的安装和下载验收见[发布计划](../docs/design/phase5-plan.md#私有发布验收)。Codex P6 是历史实验线。

a5 的功能基点为 `ec72adf`。该候选在 Linux 隔离环境通过全量 532 项、R2 专项 12 项，走通在途升级、双票共同接回与同区下一张普通票。Codex 冷接手、同档替代与独审已实跑。Claude 端受周额度限制。

负责人于 2026-11-27 选定 Kit 发布交接作为 A18 实例：入口呈现当前安装版本和 CLI 升级动作，历史说明按版本保留，施工线与中间标签单独说明。依据见[增量决定](../docs/requirements/changes/add-continuity/delta.md)。冷 Codex 已据此生成交接并核对旧入口冲突。发布版本为 `v0.2.0a5`，实验线为 `feat/wk-design-01`，运行与恢复见[统一更新手册](../docs/manual/update.md)。

未完成：NLY 真实项目试点、E6 适配插件注册、Claude 配额恢复后的冷接手与独审。a5 产品固定于 `c065bddff9a4604b67654bd7c855f7f045844f46`，收尾检出含[两份逐项验收、共享 CLI 边界与四场方法原件](../docs/handoff/verification.md)。本轮批准及逐项成果见[候选验收](../docs/requirements/changes/add-curation/acceptance.md)。Kit 试点只覆盖已批准的项目与夹具。
