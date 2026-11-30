# 当前接手状态

WK-DESIGN-READINESS-01 已签收 0.2.0a19，固定产品 b3e52b0。独审退修后可供分阶段设计；托管 CI 仍缺实际运行，正式发布阻断。先阅读[签收范围与接手](../docs/handoff/design-readiness/acceptance.md)。

WK-PROJECT-ENTRY-01 整体通过，Q1 关闭。该专项签收候选为修补版 0.2.0a17，产品 `fc3b5bb`，接回点 `d0a16da`。首份 a17 已登记替代。沿用固定产品 Linux 回归（680 通过，3 项可选跳过）。正式远端发布另行处理。[最终签收](../docs/requirements/changes/fix-project-entry/tasks.md#最终签收) · [安装入口](../docs/manual/quickstart.md)。

WK-RELEASE-LIFECYCLE-01 已整体签收并接回 main，Q1、Q2 关闭。该包签收版本为 0.2.0a16，产品 `3b2aa22e1960f786500c169321e7918cc53558d4`，接回点 `f997f6075bc7a6791d46c1f07c373e22b3898d5f`。沿用固定产品全量 679 项通过及 3 项可选插件另测通过的证据。a15、a16 正式发布余项独立保留。[签收回执、安装与升级](../docs/handoff/release-lifecycle/scope.md)。

- 更新：2026-11-29
- WK-UPSTREAM-01-Q1 的修补产品本机受测 SHA 为 4bb5bae1ccc40a9a4c722408484497b80e0d2f94，GitHub 同树产品为 f983de6a878170c3567a948bd0716c7cca058242。旧产品与 a14 标签留在既有父链。
- NT 两个原包沿用。修补后的接收和续维护均拒绝残缺索引，查询隔离缺失或被改的原件。普通业务冷接手的首答与实际工具已归档。
- 定向 57 过，固定产品无参全量655 项通过、3 项可选插件跳过、0 失败、0 错误，可选插件另测 3 过。断网往返、增量同步、实装及 a14 在途恢复均通过。
- 网页主审已通过整体签收，PR #4 已接回 main。[正式发布进度](../docs/handoff/upstream-assets/publication.md)。收件与复核见[本轮交付](../docs/handoff/upstream-assets/index-review/INDEX.md)。

## a14 交付及历史接手

当前任务分支 `change/toolkit/add-architecture-evolution` 从 a13 完整接手 `4b3dea3f` 派生。固定产品为 `8de779cd1d24b754a54c325a9055aa5b02e96047`。普通入口主样例冷接手 6/6。追加全量 619 过、0 败、3 跳，原失败项转为通过，三个插件用例另测通过。注释标签 `v0.2.0a14` 指向固定产品，草稿 461633894 的四件附件回下载通过。网页复核先读[逐例原件与存量采用结果](../docs/handoff/architecture-review/INDEX.md)。核对项目实际入口后，用[逐项验收](../docs/requirements/changes/add-architecture-evolution/acceptance.md)定位安装、升级、运行反例及尚待验证的条件。

- a12 独审差额后继产品 `e0abd70`。先读[差额签收与接手](../docs/requirements/changes/add-solution-discovery/followup.md)，普通启动、旧项目采用、宿主原始输入与跨流程样例均有证据。远端仅独立分支，a12 标签和草稿仍指原产品。
- 历史 a12/a13 任务分支 `change/toolkit/add-solution-discovery` 以 a11 完整接手提交 `0f47244` 为基点。a12 产品 `07e42be` 已通过打包、定向及全量（612 通过、3 跳过），标签已固定，预发布草稿 461415822 的四个附件已下载核对，待远端独审。宿主实测、条件及独审见[候选验收](../docs/requirements/changes/add-solution-discovery/acceptance.md)。
- 上一工作树接续 a10 本地验收提交 `3f7c0b6`。项目资料目录已在 a11 产品 `1708816f22c3d42669d6edb132b17fa798081eb8` 实现。远端候选制品已回下载，NLY 专用槽和项目模板已更新，完整套件与正式发布待验。见[施工单与实装结果](../docs/requirements/changes/add-project-inbox/tasks.md)。
- 历史 a10 维修线 `change/toolkit/fix-update-compat` 从 a9 完整接手 `906ce3a` 派生。两票已实施。本地固定产品 `c00d907a4f8cfef81863c33dd1fe23c7f47a6974`，最终候选 108 项定向、12 项 R2 与实际宿主通过，无参全量待验。见[维修验收与现场采用步骤](../docs/requirements/changes/fix-update-compat/acceptance.md)。
- WK-WORKFLOW-EVOLUTION-01 方案 `b1b593c` 独立审核通过，条件施工完成。
- 本地候选产品 `0.2.0a9`：`62cb555955eb130809f10116e4f04f116453756a`。
- 定向 61、负例控制 5、真实插件 3、R2 12 项通过；制品逐文件一致，安装、升级和回退通过。
- 在批准的单次 3000 秒窗口，全量 573 通过、0 失败、0 错误、3 跳过，退出 0，具备本地候选签收条件。
- C 组只获批并执行一次；第六命令后进程 −9，无最终回合计量。A/B/C 与 E01–E08 处置见 [a9 验收](../docs/requirements/changes/change-workflow/acceptance.md)。
- 远端独立接手分支为 `change/toolkit/change-workflow`，验收链为 `62cb555 → df2a560 → e90c676`。a9 标签仍指产品，预发布草稿保留四个附件。发布等待额度恢复后的固定产品 CI。
- 试用前核本机生效的 CLI、更新预览及全局 Matt/Superpowers。TDD 重复确认、普通提交与严格文档检查的差异已登记观察，触发实例见票后再评估。
- a8 产品 `57a629229522e2c62168f5f7229425c1d0b8b0a7` 本地验收完成；PR #3 保持草稿，远端 CI 额度耗尽，可下载预发布版仍为 a5。
- 既有票按各自派发基点接续；安装 CLI 不自动修改项目模板。
