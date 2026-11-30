# S0–S4 联合开发候选交付回执

- 状态：有效
- 更新：2026-11-30
- 负责：Kit 总包

`0.2.0a21.dev2` 已将 a20 蓝图和 a21 需求台账接入同一版可安装程序。修理单与剧场验票两个合成项目实跑至 S4，覆盖增量、撤回、局部修订和区域冷接。适用范围为本地开发候选试用，正式签收见[版本登记](../versions.json)。

## 固定版本

| 对象 | 复核锚点 |
|---|---|
| 原 PR 方案 | `81cb274f1ecaf48555bff47c1c0f9d8c9dd824e2`；[设计](../../requirements/changes/add-requirement-handoff/delta.md) · [七组验收](../../requirements/changes/add-requirement-handoff/tasks.md) |
| 复用来源 | a19 主线 `9d00449039973bc48b51ec8ac5062e43e05fca1a`；a20 交付 `38a3ddeac4c6682e90746cc48dac7bc58ad3fd3f`、产品 `ed831fa5adf079a4308e519db1419263a8a02899`；a21.dev1 见[上版回执](acceptance.md) |
| 本版 GitHub 固定产品 | [b8ab3564ebdb6847564f0daac9152f1ef9469dcb](https://github.com/zhimiyouwu33/workflow-kit/commit/b8ab3564ebdb6847564f0daac9152f1ef9469dcb) |
| 独审及制品的本地提交 | `af3a9f553c7ddb77b4652979a83fd66985751bb6`，与 GitHub 产品的整树均为 `98d9a240255a802e1b35524a82da05996ba0d765` |

## 按用户入口复验

| 七组验收 | 结果和反例 |
|---|---|
| 1 多来源归集 | 多版原件、晚到决定、旧函数和缺件分别记录。按 R-009 回读取回“七天后仍可返还”的原文和研判；旧函数仅作静态依据。 |
| 2 需求与复用研判 | 需求可关联重复、冲突、替代和撤回。适配论据可回到固定接口和试验。独审 Q1 审归集、Q2 审处置，字段齐全但违反业务决定的稿会被退修。 |
| 3 全局树与图 | S2 可修订 S1 草案的父级，HTML 与 JSON 均呈现新归属且原版可查。调换投递顺序、增加页面文字后，查询仍有既定业务主责。罕见条件可以是强制要求。 |
| 4 领域与区域 | 两个样本走到区域接手，能回查正常旅程、失败恢复、共享接口、写者、规格和目标目录。实测合格 S5 输入但缺少 S5 批准时，派发失败且未创建分支或工作树。 |
| 5 增量与撤回 | 加 D1 后仅新增 R-010，旧决定可查，蓝图列出受影响的接口与参与区。撤回页面产生可追踪的替代关系；仅改返还区规格，邻区的批准指纹保持有效。 |
| 6 跨项目和冷接成本 | Work Mode 独审用两个合成项目实跑。修理单完整 JSON 为 20,481 字节，获准返还区域包为 3,701 字节。宿主未提供模型用量。网页接力单独记账。 |
| 7 兼容、权限和恢复 | 已采用完整流程的项目删掉标记或论据，S1 与派发均阻断；从未采用的旧格式可继续。无权项目能查公开项，查私件失败；公开输出经检查未暴露私件地址、散列和正文。a19 带未提交内容的升级、隔离和回退已实测。 |

独审运行 178 次 CLI，175 项断言全部通过。四个旧版问题用同一份输入复现并在冻结版定向复验：功能依赖环漏检、公共接口参与方为空、区域包缺正常旅程、区域包夹带兄弟能力的需求。原命令、两侧输出和固定样本见[独审重放包](dev2-independent.zip)。

## 安装、使用与恢复

解压[程序制品](dev2-packages.zip)，在解压目录运行以下命令即可试用。对照包内 `SHA256SUMS`。wheel 校验值为 `794cb2c92558ec3abb938d18ebaac96a4a0ace0098647caf6e7e52bebb568f60`。

```sh
sha256sum -c SHA256SUMS
python3 -m venv .trial
.trial/bin/python -m pip install --no-deps ./devkit-0.2.0a21.dev2-py3-none-any.whl
.trial/bin/devkit --version
```

在装有本版的项目专用环境，`devkit requirements --at <提交> --id <需求编号>` 查原文和研判，`devkit design blueprint --revision <提交> --area <登记区域>` 取区域包。完整流程的采用字段和复核依据见[接手手册](../../manual/requirements-handoff.md)。

已从 wheel、源码发行包和单文件程序读取同一 R-009 及同一获准区域规格，逐字段一致。新项目初始化成功。a19 试点先 `upgrade --dry-run`，再 `upgrade --apply`，重复预览后用 `update --restore-template <更新日志> --yes` 恢复 17 项模板。前后核对原清单、项目自有索引、未提交文件及在途工作树。实际项目采用流程见[更新手册](../../manual/update.md)。

## 测试环境与重放

Linux / Python 3.12.14 共收集 749 项，按用例 ID 对账无缺漏、无多项。默认环境 746 通过，3 项按设计跳过；另一个装有最终 wheel 及 pytest-testmon 插件的独立环境通过相同的 3 项。仓库自检、命令参考、生成副本、依赖和 277 个 Python 文件的格式检查通过。

此前在已被替代的中间版本上，测试驱动将临时目录选项传给了嵌套测试，导致其删除外层试验目录。最终四组使用各自的临时目录，在固定产品重新运行。两次[固定产品 GitHub Actions](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46437709063) 均报告失败，每次五个任务、零步骤、无执行器，跨平台结果待验。

[测试与安装证据](dev2-evidence.zip) 收录分组与合并 JUnit、插件用例、逐步安装/恢复输出、两次托管任务及新旧源码的增量 Git 包。若需重放四项历史反例，在含本票方案提交的 Kit 克隆中运行 `git fetch /实际路径/product-history.bundle refs/verification/pr7/dev2`，再按独审包内的 REPORT.md 执行。

| 附件 | SHA-256 |
|---|---|
| dev2-packages.zip | `50eb88c5eb171282d46a020c78f5870bf9872b4ca807ee2b7ffe2a60e31c66df` |
| dev2-independent.zip | `c95d94614f72dde65d87146749cfaae6fec5d29d12b4b6ca716cf7f9a273dbf1` |
| dev2-evidence.zip | `1e8824ce01297ddac32f77e919e3103a21535ad85343ff78303edadf3d9899a7` |

## 网页、现场与发布

网页项目的既有配置与本轮答卷分开取证。NLY/JBL 真实资料、真实业务负责人批准及生产部署未在本候选试验范围内。此交付位于原草稿 PR #7，正式签收、合入主线、打标签和发布由既有流程处理。
