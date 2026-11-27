# Codex 线路接手状态

- 更新：2026-11-27
- 当前任务线：change/toolkit/change-workflow，基点 4396e67。WK-WORKFLOW-EVOLUTION-01 已完成方案与两次获准的小修调用。先读 [候审提案](../docs/requirements/changes/change-workflow/proposal.md)，按需查同目录 evidence、delta、tasks。下一步为固定方案独审和所有者决定。
- a8 前序分支：change/toolkit/change-execution，独立于 a7 发布写域；从 docs/requirements/changes/change-execution/tasks.md 恢复，方案 e7838bb 已通过独审并获准本地施工。区域 EX0 已关闭，产品 57a6292 通过本地全量、发布专项和独审。复核 A01–A20、实际成本、剩余远端矩阵与推送授权见同目录 acceptance.md。审查和原始证据入口见同目录 review.md。
- 前序阶段：a8 本地验收完成，远端 CI 受账户支出上限阻断；PR #3 保持草稿
- a7 产品基点：`8c519885bd9480ee0599ad478f389cd217ced9ae`；修复 Python 3.14 命令参考，补收件写域与测试角色说明
- a6 产品基点：`e936a009ac0da72c261d47530ecbdcae43664cd0`
- 起点：已发布实验版 `v0.2.0a5`（`c065bddff9a4604b67654bd7c855f7f045844f46`）；稳定版 `v0.1.0`
- 开发线：`feat/wk-design-01`；a6 注释标签固定于 547d1483，标签提交另含版本说明和交接收尾，wheel 仍基于 e936 产品提交
- 历史锚点：a4 全量 509 项/R2 12 项；a5 基点 `ec72adf`，全量 532 项/R2 12 项；a3 design 中间标签未发布，普通 a3 标签属另一工程线
- 发布状态：GitHub 可下载版仍为 a5；a6、a8 均无 GitHub Release/制品。远端注释标签 v0.2.0a8 解引用为 57a6292
- 资料收件与历史恢复：完成本地验收，入口见 `docs/handoff/curation.md`
- 验证：Linux 全量 541 项、R2 专项 12 项、修订定向 32 项均通过；另验证 a5 在途升级、联合接回、前进回退
- 未验证：共享 CLI 自动保护、NLY 真实项目试点、外部业务项目、E6 插件注册、Claude 冷接手及独审；a8 CI run 46073208997 的 5 个 job 均 0 step，check-run 140754793454 指明账户付款或支出上限
- 更新边界：安装 CLI 不自动改项目模板；既有票按派发基点处理
- a5 实测：Codex 冷接手、同档替代与独审通过；Claude 受周额度限制； Kit 结果仅覆盖已批准项目与夹具
- a8 发布余项：账户支出限制解除后重跑 a8 产品 CI；取得结果后由负责人决定 PR 和发布
