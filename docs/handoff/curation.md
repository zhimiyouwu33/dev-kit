# 资料收件与历史恢复候选交接

- 状态：有效
- 更新：2026-11-27
- 负责：Kit 总包

本地候选 0.2.0a6 的固定产品提交为 `e936a009ac0da72c261d47530ecbdcae43664cd0`；起点是已发布的 `v0.2.0a5`（`c065bddff9a4604b67654bd7c855f7f045844f46`），包含其后 `44d9b079ab62ba8169fa8305f4e72c929381f80f` 的收尾。本轮准备的 Git 注释标签 `v0.2.0a6` 的标签提交另含版本说明和交接收尾文档；wheel 和其他产品候选制品仍基于 e936a00，不含标签提交上的交接文档。a6 不是 GitHub Release，普通下载仍为 a5。普通安装和已发布版的升级见[用户入口](../../README.md)；本页供取得离线候选的审核者使用。

## 固定制品

交接目录的 candidate/ 含以下三件及 SHA256SUMS。在该目录执行 `sha256sum -c SHA256SUMS`，从空目录运行 `python3 /绝对路径/devkit.pyz --version`，或在独立环境安装 wheel。使用既有项目升级时读[统一升级与共享槽位边界](../manual/update.md)。Git bundle、离线 evidence.zip、校验清单与本页一起移交。降级后可用留下的独立 pyz 核资料；跨机交付私有原件需获准导出，用内容摘要复核后在新项目重新收件，保留原来源号的对应关系。私有仓外存储绑定本机 Git 公共目录身份。检出源码须核完整提交，交接文档另有后续提交。

| 制品 | SHA-256 |
|---|---|
| devkit-0.2.0a6-py3-none-any.whl | `aadcbaad227d8d0514ae6961597fb5635f96f83b43ca603efc7411867776bcc1` |
| devkit-0.2.0a6.tar.gz | `f1c233a3a253447aa92f1102e21be58669fb4a634557e4c09cd0662a0095116c` |
| devkit.pyz | `7a5ca8a7ba93d8d5dc0b8e15efed8b32b937fef4fe472bff037e93f67cab970f` |

在区域目录运行 `devkit intake scan` 查看私有投递位置和待办。安装后的操作手册位于 `toolkit/skills/research-digest/curation.md`，随技能的固定来源一起更新。Kit 源仓的阅读入口为[收件与恢复](../manual/curation.md)。

## 审核与接回

需求和方案固定于[变更单](../requirements/changes/add-curation/proposal.md)及[独立审核](../requirements/changes/add-curation/review.md)。研究的输入、比对及上游许可见[选型](../decisions/0029-select-curation.md)。Linux 独立全量 541 项、R2 发布专项 12 项、修订定向 32 项均通过，零失败、错误或跳过。本轮以真实 Kit 历史验证了 11 个提交、194 个连续段和 251 条追溯记录。独立测试已走通 a5 带两张在途票升级、联合接回、两次隔离发布及前进回退。用[验收对账](../requirements/changes/add-curation/acceptance.md)按编号核原件。Kit 在自举仓使用既有总包和独立会话，无须引入第二个规格或任务系统。

2026-11-27 只读核对 GitHub upstream：开发线和 a5 标签解引用均为 c065bdd，稳定 main 为 d5c1f53。当前 checkout 的 origin 是本机 wk-r2-repair 副本，所报开发线仍为 061a4db。a6 Git 注释标签对应实验开发线 `feat/wk-design-01`；标签提交额外包含本交接说明，wheel 仍基于 e936 产品提交。本次没有创建 GitHub Release 或上传附件，下一步仅待负责人确认是否正式发布。历史工作区各自保存原位。
