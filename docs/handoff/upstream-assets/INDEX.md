# WK-UPSTREAM-01 交付入口

网页主审已签收 Q1–Q3。安装、移交及 GitHub Release 进度见[发布回执](publication.md)。

本轮移交请使用[主审纠偏候选与安装包](index-review/INDEX.md)。下表保留首次交付的证据和两个沿用的 NT 资产。NT 首版和后继都是完整的 ZIP 资产包。后继首次使用前先接入其父修订。

| 文件 | 用途 |
|---|---|
| [read-first.md](read-first.md) | 第一次移交、查资料、续维护和回退 |
| [nautilus-trader.zip](nautilus-trader.zip) | NT RC8、RC9 原件、索引、发布事实及探针 |
| [nautilus-successor.zip](nautilus-successor.zip) | B 补充官方心跳约束后交回 A 的完整修订 |
| [code-review.zip](code-review.zip) | Kit 已采用的 Matt Pocock code-review 两个固定版本 |
| [review-successor.zip](review-successor.zip) | 第二对象的跨项目后继 |
| [kit-release.zip](kit-release.zip) | 固定产品的 wheel、源码包、pyz 及 SHA256SUMS |
| [evidence.zip](evidence.zip) | 两个 wheel 的运行日志、84 步跨区记录、宿主首答、JUnit 和复验脚本 |
| [transport.json](transport.json) | 九个提交的本地与 GitHub 树对应、原提交对象及远端逐件回读 |
| [receipt.json](receipt.json) | 受测源码、制品、资产谱系、双领域合同和冷测的机器可读回执 |
| [checksums.txt](checksums.txt) | 对照可信固定提交，逐个校验供移交的 ZIP 文件 |
| [regression.xml](regression.xml) | 最终产品全量 JUnit，可直接复核每项结果和跳过原因 |
| [targeted.xml](targeted.xml) | 最终产品的 51 项定向 JUnit，可直接按测试名复核 |

[固定产品与 A01–A15 逐项验收](../../requirements/changes/add-upstream/acceptance.md)
