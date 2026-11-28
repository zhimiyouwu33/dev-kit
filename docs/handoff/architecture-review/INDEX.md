# a14 独立审核入口

- 状态：有效
- 更新：2026-11-28
- 负责：Workflow Kit 总包

固定产品为 `8de779cd1d24b754a54c325a9055aa5b02e96047`。本目录提供网页逐例核查和离线复验原件。无须先取回含制品的 2,390,213 字节大包。产品历史、E01–E08、A01–A15 的适用条件和旧项目采用清单见[候选验收](../../requirements/changes/add-architecture-evolution/acceptance.md)。[固定源代码](https://github.com/zhimiyouwu33/workflow-kit/commit/8de779cd1d24b754a54c325a9055aa5b02e96047)

追加全量在 2646.0 秒自然结束，619 通过、0 失败、0 错误、3 跳过，退出 0，pytest 未报告警告。两次用例身份完全一致，唯一变动为 Git 夹具用例由失败转为通过。三个跳过项在同一固定产品的插件环境另行通过。

## 逐项读取

| 要核查的事实 | 文件与使用方法 |
|---|---|
| wheel、sdist、pyz、SHA256SUMS 属于哪一版 | [制品身份与四份 SHA-256](identity.json)，可与草稿附件逐字节比较 |
| 原窗口在哪里失败 | [完整逐例 JUnit](baseline.xml) 含 622 项、完整失败回溯和三个跳过原因。[原测试输出](failure.txt) 含 Git 128 及标准错误 |
| Git 身份与可选插件的影响 | [定向 JUnit](controls.xml) 保留三个独立组。无身份的升级用例失败，仅设合成身份后通过；带 pytest-testmon 时三个可选参数均通过 |
| 追加窗口实际测了什么 | [追加窗口逐例 JUnit](gate.xml) 与[同一环境预检、命令、退出码及原结果哈希](gate.json) 配对核查。按行读取 XML 时每个 testcase 独立排版 |
| 旧项目看到什么、还缺什么 | [采用观察](adoption.json) 给出升级后六个路径的摘要、原报告及按旧手册只合入入口后的悬空链接 |
| 旧决定、后继决定、工单与写者 | [可读原件](journey.json) 含案例固定 HEAD、十份文件的 Git blob 和全文，以及 T2 区域成果与纠偏主线的祖先检查。工作室业务及负责人均为模拟 |
| 离线审核、纠偏运行及数据库 | [精简证据包](evidence.zip) 内含以上材料、试验 JUnit、工单和基线回执、运行命令与三份 SQLite 文件。解压后运行 `sha256sum -c SHA256SUMS` |

## 溯源与边界

原大包 SHA-256 为 `77db58be66771dbd99e84792fc7ad2e062bb03183e313c68e0a9cfc813d7064a`。精简包的 `sources.json` 列出材料对应的大包成员、工程 bundle 中的 Git 对象或追加窗口的原始哈希。原生全量 JUnit 保留所有用例、名称、时间、跳过原因及失败内容，屏蔽本机路径与主机标识，去除行尾空格并按行排版。原大包既有导出和制品身份维持原值。[含固定制品的原包](../architecture-evolution.zip)

案例的 `journey/snapshot.db`、`rollback.db` 各有一条旧借用。用只读 SQLite 打开 `journey/existing.db` 并执行下列查询，迁移后的三个事件依次为 A/17 借 camera、B/17 借 tripod 和 B/18 还 tripod。缩小包省去历史预演、完整项目 Git bundle 和安装制品；需重跑连续旅程时使用原大包中 `journey-evidence.zip` 的 README 和脚本。

```sql
SELECT desk, number, action, item FROM events ORDER BY rowid;
```

网页独审先前核过远端父链、产品差异、设计指纹及运行门禁、ADR 模板、失败用例与升级分类，并独立复现 Git 身份对夹具提交的影响。以上是当时审核范围。A01、A13、A15 的原部分结论保留；A10 的无关票已在原票下继续，进入纠偏后主线待真实项目核实；E08 的实际 Web 前端需求恢复待验。本轮未重跑音频档案、小修或连续业务旅程。
