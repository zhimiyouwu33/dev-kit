# 0031. 上游资产采用标准 ZIP 与现有收件校验

- 状态：已采纳
- 日期：2026-11-28

所有者已确认 ZIP 清单方案。直接复用 Kit 的安全解包、项目身份、写权与锁；最小适配负责共享名单、修订指纹、同父分叉与项目内定位。Git bundle 可离线迁移对象历史，但独立发布仓仍须筛查历史和对象类型。单独 intake 导出能保全来源原件，缺少共享资产的后继接回语义。当前保持零运行依赖，停用时保留已导出的开放格式与旧采用记录。资产规模大到单包不可行或已有注册表经两处真实验证满足同一合同，再复查。

| 固定候选 | 许可 | 本次用途与边界 |
|---|---|---|
| [upstash/context7](https://github.com/upstash/context7/tree/e8d84b8ebcc82866703f7ea86a61c7261dbc07d4) | MIT | 发现文档；检索结果另核精确来源。此次未装 MCP。 |
| [andrewyng/context-hub](https://github.com/andrewyng/context-hub/tree/67dcbeb2eb42c808549f08397920ad58be7c2206) | MIT | CLI 有本地注释、私有来源及构建入口，依赖 Node 和额外包；没有验证项目间谱系接回。未装全局 CLI。 |
| [marcelorodrigo/agent-skills](https://github.com/marcelorodrigo/agent-skills/tree/99d50948fbc18bce6107dafc74a92e86634acbc2) | MIT | 调研方法借鉴。清单、锁、消费者和迁移步骤可复用，技能本体未接入。 |
| [bolens/agent-skills](https://github.com/bolens/agent-skills/tree/5eecc6f4195c02bb71417eb9c4b382b98af27dad) | NOASSERTION | 按风险分组和回退方法借鉴。LICENSE 内含 MIT 文本，API 返回 NOASSERTION；不移植外部流程。 |
| [renovatebot/renovate](https://github.com/renovatebot/renovate/tree/82bb4540b68f34793fae95db5bdf9e900e7924d4) | AGPL-3.0 | GitHub release 数据源可发现候选，配置机器人及其服务并非离线移交的前置。 |
| [dependabot/dependabot-core](https://github.com/dependabot/dependabot-core/tree/198c21e0dba3c3e4961167abd15d240b2dc4cf68) | MIT | 现有包管理生态的检查器可提出升级；技能资产与知识修订需另处理。 |
| [mkdocstrings/griffe](https://github.com/mkdocstrings/griffe/tree/27a10245138d47ca4d6fb52eb57e72fa3a4ddfaa) | ISC | Python 静态 API 分析有价值；运行时 Parquet 行为需对照实测。 |
| [oasdiff/oasdiff](https://github.com/oasdiff/oasdiff/tree/6a299d2414e703f1aecde5962935ab65f2c5ae3f) | Apache-2.0 | OpenAPI 差异用于有相应合同时；本次对象无此输入。 |
| [pact-foundation/pact-python](https://github.com/pact-foundation/pact-python/tree/17c42098727e96d8c5f90867154ac528f5e2dfec) | MIT | 消费者提供方契约测试需要双方契约；保留已有 Kit 旅程和真实 wheel 行为探针。 |

许可、读到的原件摘要与抓取缺口随验收证据保存。候选软件未作为生产依赖安装。
