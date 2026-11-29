# WK-UPSTREAM-01 固定候选验收

- 状态：草稿，交网页主审
- 更新：2026-11-28
- 负责：Kit 总包

网页主审提出的三项差额、修补后的受测源码与制品单列于[纠偏签收候选](../../../handoff/upstream-assets/index-review/INDEX.md)。下文保留首次受测产品与原始验收矩阵。

可在新工作区接收一份实际的 NautilusTrader 资产，离线查两个固定版本，带着已同步的原件、索引和研究继续维护，再将后继修订接回。固定交付 wheel SHA-256 为 `1941d62d7ff1ba94edb9973eff2dc10200ef3e56d27d3d8ae905c1a71c653d54`，源码包为 `4994a630b2fae3c8b322fdbdf3937e1a8e7584f632e08b441e885b2667ae584b`，pyz 为 `9ca3a4a3570ac6770c4432d1348a4aeb404bee9d44c6f1c41d1781013d93d1b6`。先看[移交说明和下载目录](../../../handoff/upstream-assets/INDEX.md)。复核下表时，路径相对于[共享验证原件](../../../handoff/upstream-assets/evidence.zip)解压目录。

## 版本和范围

a14 标签解引用为 `8de779cd1d24b754a54c325a9055aa5b02e96047`。经本地祖先与树差核对，之后六个提交、28 个路径构成 main 基点 `9dfad476b859e12a7fabfa5d681143e731e1119f`。任务分支为 `change/toolkit/wk-a15`。交付产品为 0.2.0a15，源码固定在下表最后一行。

| 提交 | 内容 |
|---|---|
| `6d1501a3c3a6cb89fe69bfab069f15cd69e407ff` | 任务原件、范围、格式决策和冷测预注册 |
| `62b8eb27e018ce8a1224b8c28440c02e69d0ead5` | 首次 ZIP 资产接入、维护与方案细化，接受独审 |
| `e96aae01cf4460dcbb46df5b145faf5f23f50629` | 纠正初审五项，增加固定官方文档同步与版本索引 |
| `5a5c383e5c81b599f8d5a9af28493c320378b252` | 修复旧项目升级时的索引合入；两份预注册冷测及首次三项目完整验收基点 |
| `8b1c21c569749b1bf930c940b76379f9f1735b28` | 处理复审反例，拒绝未封装旧索引的缺行及错误类型 |
| `86b58d3d51572a38891f66ccdd85514508d7e510` | 最终受测产品，按来源读取、索引和增量同步拆分超长模块，满足原 250 行门禁 |

总包与资料施工运行于 Codex，按切片分别取得 NT 原件和运行证据、官方索引及双领域原票；普通施工会话没有独立可核的精确模型计量。独立 reviewer 为 gpt-6.2-astra/high，测试员为 gpt-6-luna/high，盲测宿主和成本另列。最终无参回归由总包按测试员的隔离命令启动，测试员在独立会话核对真实进程和 JUnit。

项目沿用原收件的安全解包、写者身份和锁，沿用 SPEC/ADR、变更票、候选与回退流程。所有者已批准 ZIP 与不可变父链；未新增运行依赖、后台服务、常驻角色或独立技能。两项现有技能源和双宿主生成入口引导检索。成熟候选的固定版本、许可证、实际读取的文件与缺失项见[选型 ADR](../../../decisions/0031-select-upstream-assets.md)和 selection/inventory-expanded.json。措施的取舍包括 Git bundle 可保留完整历史，实际临时仓的历史删除标记仍能在接收端找回；普通共享包按明示文件打包。普通提交无上游联网步骤。

## 原条目对照

| 条目 | 结果及边界 | 独立可查输入 |
|---|---|---|
| A01 | PASS。普通绑定 Codex 找到项目声明 RC8、RC9 候选、代表运行记录及其出处，并指出当前解释器未装 NT。装错版本的负例退出 1。业务部署版本未知。 | host/codex-15.txt、nt/mismatched-wheel.log |
| A02 | PASS。固定能力导航覆盖运行节点、生命周期、行情、缓存、订单、风控恢复、交易所及相邻回测。原生 Parquet 查询、合并及连续性开关经实际绑定验证。 | 资产 files/capabilities.md、nt/probe-catalog-rc8.log、nt/probe-catalog-rc9.log |
| A03 | PASS（代表消费者）。维护函数默认调用遇缺口有变化，按行时间戳的只读报告在相同输入上无影响。按文件范围补采是间接风险，Redis、Binance、拒单与业务动态注册保持未知。 | nt/representative-consumer.py、两版同名日志、资产 files/comparison.md |
| A04 | PASS。Linux x86_64、glibc 2.43、CPython 3.14.4 两个独立 venv 均加载指定官方 wheel。连续分片均能合并。RC8 默认合并缺口，RC9 默认拒绝且保留原行；显式允许缺口的控制通过。 | nt/replay-probe.log、两版 probe-catalog 日志与 validated-provenance JSON |
| A05 | PASS（代表项目）。最终产品下两领域各持 SPEC、原票、写者工作树及相同固定资产修订。目录 RC9 候选失败，禁止接回；随后原报告票在自己的工作树验证 788 件旧修订、真实行数据，提交并由登记人接回。双领域仍各用 RC8，另一项目 C 采用 RC9。 | domains/README.md、domains/fixed-tickets.json、domains/maintenance-refused.json、domains/report-closed.json |
| A06 | PASS（同机隔离）。三个独立 Kit 项目、新 HOME、bwrap 独立网络命名空间、路由数 0，原路径不可见；逐件 SHA、发布快照、索引命中与小节原文可查。另在无 reference 原件副本的新项目冷启动 Codex，只给移交包及项目采用记录，得到可复核的 RC9 心跳原件与续维护步骤（最终产品 215.00 秒，首次候选 199.63 秒）。 | runs/reviewed-offline/journey.json、host/reviewed-received.txt 与 JSON |
| A07 | PASS。A 初版→B 心跳补证→A 对照；A 从旧父另行补证，预览为 fork，经显式保全与双父合并恢复单一分支头。重复接同包得 present，旧引用逐个仍可查。 | runs/reviewed-offline.log、runs/reviewed-offline/journey.json、两个 NT ZIP |
| A08 | PASS。身份/同标签异指纹、授权交接、损坏父载荷、未知格式、错误摘要、成员路径及不安全文件被拒，首次写失败不留下可枚举 ID。真实三项目旅程保全并接回同父冲突。 | tests/targeted/junit.xml、methods/journey.py、runs/reviewed-offline/journey.json |
| A09 | PASS（所交清单）。两版原件保留 LGPL-3.0-only、GPL 正文、版权和商标声明。派生资料列共享范围。两个 NT 包只有清单所列的共享成员，项目私有采用、凭据和官方 wheel 均不列入其中。 | 各包 asset.json、files/originals.json、files/README.md、files/SHA256SUMS |
| A10 | PASS。首次取得 GitHub 发布页及 PyPI 信息，保存观察范围与取得时间，快照复算 RC8→RC9。在线重试遇 403 返回 unavailable 和非零。无持续轮询；新上游事实须再核。 | nt/discover-snapshot.log、nt/discover-live.log、files/release-snapshot.json |
| A11 | PASS（代表合同）。原 Kit 工单上的 RC9 候选按真实旧合同失败，拒绝接回且 RC8 基点仍在。另一个模拟批准的合同允许缺口被拒、原行保全，候选通过并接回。用新提交恢复 RC8，复跑原入口通过。 | runs/reviewed-gate/{gate,refuse,allow}.json、methods/gate.py |
| A12 | PASS。第二对象为 Kit 实际采用的 Matt Pocock code-review，固定 v1.3.1/v1.3.2、MIT 原件。实际登记和生成投影匹配 v1.3.2，旧版不能顶替；B 补充公平审核时应使用新上下文的约束，C 接回后比较多出一份补证。 | 第二对象的两个 ZIP、methods/second-adoption.json、同一 journey.json |
| A13 | PASS（本题）。隔离 Codex 首答对照的独立盲评为 a14 8/10、候选 9/10。两组都说明间接消费者和部署未知，都漏了同父分叉处置。候选能给出可执行的修订接回与差额核验。 | host/blind、host/runs.json、host 下两份首答及命令、runs/measure.json |
| A14 | PASS（本机受验入口）。Codex 普通绑定冷启动使用已生成项目规则、手册及 asset find。Claude Code 2.1.332、Sonnet/medium 在只读工具模式完成同题，找到项目采用、官方证据、接回与分叉步骤。本次 Claude 未给 shell 写权。 | host/claude.json、host/claude.txt、host/codex-15.txt、双宿主生成检查 |
| A15 | PASS（固定产品，本机 Linux）。全量 649 项通过、0 失败、0 错误、3 项可选插件跳过，实际退出 0。固定 wheel、sdist、Git 安装与 pyz 运行已核。真实 a14 在途角色拒绝就地更新，独立根预览无写入，升级后恢复所有 407 个文件的摘要；旧角色沿原票提交。定向 51 项全部通过；可选 pytest-testmon 的 3 例在另槽通过。 | runs/reviewed-install.log、runs/reviewed-sdist.log、runs/reviewed-upgrade/observations.json、tests/targeted-reviewed/junit.xml |

## 官方资料与成本

RC8 固定源码 `d53849b216e20f2c122ca01b4dd0da377638b186`，RC9 为 `da6b57aefdd62b44f675e434ffcfefca7f4025dd`。RC8 归档 368 个官方文档、示例及接口文件，RC9 归档 380 个。同步读取 Git 对象或核准的同提交快照，保留上游路径和许可证。首版资产清单 788 件，精选 73 件与官方大集重叠时复用一份。完整源树差异只作目录级覆盖，未逐个分析全部变动；动态行为用实际 wheel 另核。[NT 源仓与标签](https://github.com/nautechsystems/nautilus_trader/releases/tag/v2.0.0rc9)

RC8 原件读取 4,882,575 字节。RC9 复用 226 件，新增 12 件，变动 142 件，删除 0；只向新上游读取 154 件、4,075,510 字节，另读本地旧原件 1,164,714 字节及上版索引。再从 B 已接收的实际多版修订选择 RC8 为 --previous-commit，只提供 154 件变动的新上游原件、固定 Git 树和零网络路由，重新生成了全部 380 件 RC9 原文和语义相同的索引（runs/reviewed-continued.json）。最终制品直接对同一 RC9 本地快照各跑一次：全量 1.767 秒，增量 2.040 秒，381 个输出逐字节一致。增量少取了 226 件上游输入，本机这次耗时反而增加 0.273 秒，缓存和并发未独立控制。见 runs/sync-cost.json。已导出的两版资料、索引、版本差异和研究随包带入，B 的补证全程无需再次同步。索引并非任何查询都成本最低。对同一题，RC9 全集朴素查找读 5,240,224 字节，已知准确文件时只读 28,395 字节。索引查询读取清单 123,348 字节、压缩索引 1,441,136 字节，原件读取 0；首命中为 live.md 第 495 行，同时返回两个相邻语境。同词组 heartbeat intervals 的全量顺序搜索将正确原文排在第 2 位，索引排在第 1 位。将三条输出对齐为路径、行和片段，两者均为 422 字节；索引完整 CLI JSON 含出处等字段，共 2,582 字节。另用固定产品在禁网接收端核 BacktestNode、ParquetDataCatalog、StrategyConfig 及心跳四个已知查询，四个首命中都在预期官方文件，返回的 12 个片段均与对应固定原文相符。一条不存在的查询返回 0 项。见 runs/lookup-cases.json。查到小节后还需读原文。见 official/ 和 runs/measure.json。

预注册的两份完整首答固定于 a14 与 a15 的 `5a5c383`，沿用原盲评。后继只修输入校验、调整代码位置；技能源、模板、原件及题面相同。a14 与 a15 使用相同参考树 `c85a0285738271a82f81e34f17dc578e1f849e14`、相同代表代码、同题、同一 gpt-6.2-sol/medium 和每份 300 秒上限，工具只读且断网。a14 首答 205.08 秒，17 次 shell、66,494 个宿主报告 token；a15 首答 177.60 秒，13 次 shell、57,631 个 token。两者没有完全相同的重复命令头。候选实际在用资产索引前也搜索了本地参考树；省下的 27.48 秒及 8,863 个 token 只适用于这一对观测。无法逐项还原模型的内部读取或思考成本。首轮启动预检遇临时配额和宿主超时，无有效答卷，修复隔离启动后保留两组第一份完整回答。没有新增独立强制技能。

## 纠正、复现及余项

初审独立 reviewer 在 `62b8eb2` 指出首次接入半成品可见、后继未核父载荷两项 P1，以及维护人交接、预览成员和空收件箱分流三项差额。继承修订与定向 JUnit 可逐项核对。A05 首轮只有三个项目台账，独审要求补独立领域原票。最终固定产品已补实证：26 条 Kit 命令中 24 条成功、2 次预期拒绝，两个领域各自可查原票和 Git blob，见 domains/。

复审独立逐件重算两个 NT 版本的全部 748 个 Git blob 和索引行、四个共享包及父链，指出未封装旧索引丢行可传播。用空行集、错误 documents 类型和缺标题三个反例补测，修复后拒绝写出后继。全量还暴露 250 行结构约束，保留首份失败的逐例 JUnit。按来源读取、索引检索和同步三个职责拆分，升级手册清单移入现有索引登记模块，定向含规模门禁 51 项通过，未放宽门禁。

此前 `e96aae0` 在旧项目升级中遗漏新手册索引，实际严格检查拒绝继续，首失败见 runs/upgrade/run.log。终止该版全量，部分 125 项记录独立保留；修复提交并从原 a14 重跑。测试夹具曾缺 pytest，补齐开发测试环境后恢复验证。

Linux 上将 kit-release.zip 解到 kit，将 evidence.zip 解到 evidence。在支持无特权用户命名空间的环境，以新的空目的路径重放全部 84 步。脚本会生成另一分支包、合并包、两个真实对象的后继包以及逐步 JSON。每个受试项目只见本项目、绑定的程序和本次移交件。

```sh
python3 evidence/methods/journey.py kit/devkit.pyz nautilus-trader.zip code-review.zip ./three-projects
```

NT 的运行复验见包内 README.md、replay.py；离线运行探针须预置正确 wheel、uv 和匹配的 Python。Kit 回归使用固定检出中的 `python3 toolkit/scripts/run_tests.py`，完整环境包含项目开发依赖和 Node 24。升级实测的脚本和逐文件结果在 runs/reviewed-upgrade/。真实第二台物理机、生产部署、JBL/NLY 源码与业务签收，其他 OS/ABI 及远端 CI 保留未测。网页 ChatGPT 由所有者转交回执后独立主审。最终差额由独立 devkit-reviewer（Codex，gpt-6.2-astra/high）核验，确认 P2 和 A05 已关闭、A01–A14 在代表项目范围内无剩余核心阻断。A15 的固定产品全量结果已收录，所跳过的三个 pytest-testmon 参数用例在带插件的独立环境另行通过。

产品原始 Git 提交链也在 evidence.zip 的 source/product.bundle。含 main 基点的检出可用 `git bundle verify /path/to/product.bundle`，再以 `git fetch /path/to/product.bundle HEAD` 取得固定产品并核对 FETCH_HEAD。该包以 main 的 9dfad476 为前置。

最终无参全量共 652 项，用时 2344.5 秒，649 项通过、0 失败、0 错误、3 项可选插件跳过，退出 0。可在[全量 JUnit](../../../handoff/upstream-assets/regression.xml)查看逐例结果。测试员独立核对运行环境与实际退出。定向与可选插件结果均另列，未计入全量通过数。

## 远端任务分支

已提交至私有仓库的 change/toolkit/wk-a15 分支。GitHub 上可直接阅读[受测产品源码](https://github.com/zhimiyouwu33/workflow-kit/tree/5983ddb3b3b7c186efb1933e55eef10ab5f77ffa)及[完整交付目录](https://github.com/zhimiyouwu33/workflow-kit/tree/bd70244cf6ce6d6056cd4ef7cbfe0bda32528d96/docs/handoff/upstream-assets)。核验时 main 为 9dfad476，a15 正式发布及网页主审仍待对应流程。

本机 HTTPS 缺有效 Git 凭据，SSH 身份对该私有仓库无权。获授权的 GitHub 应用分九次提交，逐次对上完全相同的 Git 树。GitHub 给提交分配了自己的作者与时间，产生另一组提交号。受测源码本地 86b58d3 对应远端 5983ddb，完整交付本地 603bc70 对应远端 bd70244，两端交付树同为 `f250bb3e106839dd4f3ecbc10865e03bb248de0e`。每对完整 SHA、树及原始提交对象见[传输回执](../../../handoff/upstream-assets/transport.json)。

从远端固定提交实际回下载 NT 首版 6,594,872 字节、后继 6,595,399 字节及 Kit 制品包 1,693,399 字节，三件 SHA-256 均与 checksums.txt 一致。另从该提交回读证据 ZIP、第二对象的两件 ZIP、全量与定向 JUnit、机器回执，六份内容均与本地一致。

## 主审差额签收

原 A06–A08 的收件与持续维护补入坏索引和旧修订反例；A04、A13 补入真实业务题的固定原件查询、引用及读取量。A14、A15 在修补产品上完成独立安装、在途升级恢复、57 项定向和无参全量，655 项通过、3 项可选插件跳过、0 失败、0 错误。其余与此次纠偏无关的判断沿用前述固定证据。实际运行 SHA、制品与原始回执见[本轮签收入口](../../../handoff/upstream-assets/index-review/INDEX.md)。
