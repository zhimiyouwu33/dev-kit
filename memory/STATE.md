# 当前接手状态

- 更新：2026-11-28
- 当前任务：WK-UPSTREAM-01，分支 `change/toolkit/wk-a15`
- 固定候选：devkit 0.2.0a15，源码 `86b58d3d51572a38891f66ccdd85514508d7e510`
- 前驱：a14 `8de779cd1d24b754a54c325a9055aa5b02e96047`；任务分支从 `9dfad476b859e12a7fabfa5d681143e731e1119f` 接续
- 设计：复用安全 ZIP 收件校验；共享文件清单、内容修订及父链；零新增运行依赖
- 已实现：资产导出/接入/比较、官方固定文档增量同步与本地索引检索、说明书及生成入口
- 已验证：真实 NT RC8/RC9 安装、消费者行为、A→B→A、分叉合并和两领域独立工单
- 独立评审：A01–A14 在本机代表工作区及 Linux 试验边界内通过
- 定向回归：51 过、0 败、0 跳；可选 pytest-testmon 另测 3 过
- 待核：GitHub 任务分支已提交并回读核验；网页主审和正式发布仍待各自流程
- 接手入口：[逐项验收](../docs/requirements/changes/add-upstream/acceptance.md)，[资产交付目录](../docs/handoff/upstream-assets/INDEX.md)
- 固定产品全量 649 项通过、0 失败、0 错误、3 项可选插件跳过；逐例 JUnit 和可选插件复验已归档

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
