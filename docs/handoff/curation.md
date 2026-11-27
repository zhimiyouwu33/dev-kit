# 资料收件与历史恢复候选交接

- 状态：有效
- 更新：2026-11-27
- 负责：Kit 总包

普通安装见[已发布实验版与升级入口](../../README.md)。当前可下载实验版为 a5。独立审查使用下列 a7 候选；原 a6 标签、产品与验收包另列在下方。

## a7 定向修订候选

产品提交 `8c519885bd9480ee0599ad478f389cd217ced9ae`，父提交 `c239c571aab8e537e9bc66ae190d32d9e096447d`。本地专用制品目录为 `a6-audit.js2y734i/dist/`。只使用下列清单匹配的制品。用 `sha256sum -c SHA256SUMS` 校验，通过后在隔离环境安装 wheel 或用 pyz 核验。现有项目先预览模板差异；有在途票或多个项目共享 CLI 时遵循[升级边界](../manual/update.md)。

| 制品 | SHA-256 |
|---|---|
| devkit-0.2.0a7-py3-none-any.whl | `b3cd57338e4a75abb3db61fd15e708268010b48aa329eb9d70af25e9f92c5f3c` |
| devkit-0.2.0a7.tar.gz | `e201305d37814e59cf97b05b4780c6151f54b12e6a992f7563576d4457c155fb` |
| devkit.pyz | `fc6442742efdbab32c9fbe459b3c56a429bcec1f26d1e118e2b1e8d6b8fea2f6` |

固定源码的 [a6 CI](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46039026363) 检出 PR 2 的合并提交 `158ab6d886b60304228cd0fe870aa8e93e45890f`。其树与 a6 标签提交 `547d1483dbca7df35b21c3c1acaebccf16208d99` 完全相同；涉及的解析器与两份命令参考在产品 e936a00 上也相同。Ubuntu 和 macOS 的 Python 3.14 全量各仅失败一项，即仓库命令参考一致性；独立 lint 同样失败。3.12 两平台通过。3.14 改变了 argparse 对混合位置参数和选项互斥组的默认展示，重新生成旧版文档会把差异转移给另一版 Python。

a7 对 `intake verify` 显式描述原先支持的两种形式，保留实参校验。三种 Python 版本、两种终端宽度、源仓和模板共 12 次参考检查通过。wheel、固定 Git 和 pyz 分别在空项目核验版本、生成、严格检查和适配一致性；sdist 另行独立安装。404 件 Python 包内文件在固定源码、wheel、sdist、pyz 和 sdist 安装目录逐字节一致。同区投递箱及指定路径的两次自然语言实测都通过，用户从本区索引可定位 4 个来源、7 个原件的共享摘要。交接方可另附 workflow-kit-a7-review.zip 与 Git bundle，按交接校验清单复核。新的 PR 矩阵按实际推送提交查看[远端检查](https://github.com/zhimiyouwu33/workflow-kit/pull/2/checks)。专业能力、角色选择与冷会话用量见[定向复核](../requirements/changes/add-curation/acceptance.md#a6-定向复核与-a7-候选)。正式发布待负责人确认。

## a6 原始交接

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
