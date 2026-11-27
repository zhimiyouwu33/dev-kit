# 资料收件与历史恢复候选交接

- 状态：有效
- 更新：2026-11-27
- 负责：Kit 总包

本地候选 0.2.0a6 的固定产品提交为 `2a680655034b41b1c289689c6f869154518fd83f`。起点是已发布的 `v0.2.0a5`（`c065bddff9a4604b67654bd7c855f7f045844f46`），包含其后 `44d9b079ab62ba8169fa8305f4e72c929381f80f` 的收尾。普通安装和已发布版的升级见[用户入口](../../README.md)；本页供取得离线候选的审核者使用。

## 固定制品

交接目录的 candidate/ 含以下三件及 SHA256SUMS。在该目录执行 `sha256sum -c SHA256SUMS`，从空目录运行 `python3 /绝对路径/devkit.pyz --version`，或在独立环境安装 wheel。使用既有项目升级时读[统一升级与共享槽位边界](../manual/update.md)。Git bundle、离线 evidence.zip、校验清单与本页一起移交。检出源码须核完整提交，交接文档另有后续提交。

| 制品 | SHA-256 |
|---|---|
| devkit-0.2.0a6-py3-none-any.whl | `9f08dacd29f1a18f920ff750402fe5a21f451de4620cbe46f2c90909de03ddef` |
| devkit-0.2.0a6.tar.gz | `917d9b3fce2b4d915d7f8360e24516970a75ad031bf4263a2622a7ea2b5966ff` |
| devkit.pyz | `6ecb7aa0515aa7c844267ab87216d29c5e497f825290e7e8165c26101c0684bb` |

在区域目录运行 `devkit intake scan` 查看私有投递位置和待办。安装后的操作手册位于 `toolkit/skills/research-digest/curation.md`，随技能的固定来源一起更新。Kit 源仓的阅读入口为[收件与恢复](../manual/curation.md)。

## 审核与接回

需求和方案固定于[变更单](../requirements/changes/add-curation/proposal.md)及[独立审核](../requirements/changes/add-curation/review.md)。研究的输入、比对及上游许可见[选型](../decisions/0029-select-curation.md)。用[验收对账](../requirements/changes/add-curation/tasks.md)按编号核原件。Kit 在自举仓使用既有总包和独立会话，无须引入第二个规格或任务系统。

接回建议以实际实验开发线 `feat/wk-design-01` 为目标。先核开发线、a5 标签、两份本地分支的父链及当前写者；若开发线已前移，只在隔离集成候选合并本工作包，处理重叠、重建制品并复验。推送、发版和更新共享 CLI 另取授权。历史工作区各自保存原位。
