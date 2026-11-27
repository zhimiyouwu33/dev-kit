# Codex 线路接手状态

- 更新：2026-11-27
- 本任务分支：change/toolkit/change-execution，独立于 a7 发布写域；从 docs/requirements/changes/change-execution/tasks.md 恢复，方案 e7838bb 已通过独审并获准本地施工。区域 EX0 已关闭，产品 57a6292 通过本地全量、发布专项和独审。复核 A01–A20、实际成本、剩余远端矩阵与推送授权见同目录 acceptance.md。审查和原始证据入口见同目录 review.md。
- 阶段：0.2.0a7 发布前定向复核，固定制品见 docs/handoff/curation.md
- a7 产品基点：`8c519885bd9480ee0599ad478f389cd217ced9ae`；修复 Python 3.14 命令参考，补收件写域与测试角色说明
- a6 产品基点：`e936a009ac0da72c261d47530ecbdcae43664cd0`
- 起点：已发布实验版 `v0.2.0a5`（`c065bddff9a4604b67654bd7c855f7f045844f46`）；稳定版 `v0.1.0`
- 开发线：`feat/wk-design-01`；a6 注释标签固定于 547d1483，标签提交另含版本说明和交接收尾，wheel 仍基于 e936 产品提交
- 历史锚点：a4 全量 509 项/R2 12 项；a5 基点 `ec72adf`，全量 532 项/R2 12 项；a3 design 中间标签未发布，普通 a3 标签属另一工程线
- 发布状态：GitHub 可下载版仍为 a5；a6 未建 GitHub Release、未上传附件；正式发布待负责人确认
- 资料收件与历史恢复：完成本地验收，入口见 `docs/handoff/curation.md`
- 验证：Linux 全量 541 项、R2 专项 12 项、修订定向 32 项均通过；另验证 a5 在途升级、联合接回、前进回退
- 未验证：共享 CLI 自动保护、NLY 真实项目试点、外部业务项目、E6 插件注册、Claude 冷接手及独审；远端 CI 按 PR 2 对应提交查验
- 更新边界：安装 CLI 不自动改项目模板；既有票按派发基点处理
- a5 实测：Codex 冷接手、同档替代与独审通过；Claude 受周额度限制； Kit 结果仅覆盖已批准项目与夹具
- 下一步：按固定 SHA 和清单审查 a7；正式发布待负责人确认
