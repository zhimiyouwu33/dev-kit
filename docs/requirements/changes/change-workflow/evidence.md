# 实验、复盘与上游依据

- 状态：有效
- 更新：2026-11-27
- 负责：Kit 总包

本次只有一个新 Agent 配对样本。两组交付质量相同，a8 多读了与该错字关系较弱的资料，也多做了项目严格检查。可立即验证的另一项减负是本地提取事件位置和计量，只在调查需要时打开工具正文。

## 真实小修 A/B

取 a8 A01 的手册“负责”字段错字。用原验收留存的 a8 pyz 初始化完整项目，SHA-256 为 `c3091d9041ea5581a706260526db929d2a694bb27b1459d702d832ecaacd843a`。先取安装物中的正确文件作独立预期，再只改该字段一个字构造两份相同输入。A 提供目标文件和最少项目说明，B 保留完整初始化项目、项目级技能和生成的实际会话简报。两组的目标、允许路径和权限一样。

实验前固定输入摘要 `17eccf4bcb885e4ac0f1cf4e5bd7c4962f494913d2e3afafc90d79923d7dab84`、预期摘要 `a3708794ab5845ec9786fec6d627499bcf94b4da5e148a5b92494769c5c4ecb2` 及评分项。两组串行 A→B，Codex CLI 0.172.0 各开临时会话，请求 gpt-6.2-sol/medium，workspace-write，无子助手、插件及 Apps。显式禁用枚举到的用户技能，忽略用户配置；两组共用安装与系统能力。仅携带 B 项目实际生成的简报，作为输入注入；用户级 hook 的安装、信任和逐次触发未在本对照检验。

| 实际结果 | A 原生 | B 安装 a8 |
|---|---:|---:|
| 正确文件摘要、仅目标路径、通过 Git 差异检查 | 3/3 | 3/3 |
| 进程退出、墙钟、shell 工具调用 | 0，23.86 秒，5 | 0，36.03 秒，6 |
| 累计输入，含缓存 | 121,201 | 171,707 |
| 缓存 / 非缓存输入 | 105,728 / 15,473 | 151,168 / 20,539 |
| 输出 / 其中推理 | 319 / 0 | 892 / 244 |
| 额外文件、子助手、执行中人工介入、修后返工 | 均 0 | 均 0 |
| 项目专属严格 lint | 原生无此入口 | 0 错误、0 警告 |

所有者批准每组 120 秒、6 次 shell 调用、各一次。实际两次共 59.89 秒、11 次调用，无超限、重试或额外模型裁判。计数单位是宿主工具调用，一次 shell 内可以运行多个 Git 命令。两组具有相同目标文件，B 另有 Kit 说明、参考和工具，这是比较的处理因素。两组应用同一外部评分，B 自身额外运行的 lint 单列。没有生产、账号配置、用户级安装或远端写入。

A 事件第 7 行读取目标，11、13 行检查差异。B 第 5 行读索引，7 行读 STYLE 和目标，9 行探查四个路径，返回全局设计模板和手册技能；14 行运行 strict lint，16 行核 Git 差异。两组均无额外工单。B 比 A 多 12.17 秒、5,066 非缓存输入；单次先后顺序、缓存冷热、项目文件集和自选命令都会影响差异。当前上下文占用、完整压缩遥测、实际服务端路由、内部深度、账户实付费用均未知。可见用量里的推理 0 不证明没有推理。

本轮全部原始数据保留在本机 `/home/apollo/.local/state/devkit/reviews/workflow-evolution.y46VA3bb`。预登记见 `pair-protocol.json`，宿主命令和夹具生成见 `pair.py`，两次回执见 `A/result.json` 和 `B/result.json`，对应 `events.jsonl` 首行有独立线程号。两路 stderr 为空。原始输入、运行事件及来自用户环境的路径仅限本地。

本地只读复核可在该私有目录运行 `sha256sum receipts.sha256`，预期 `830b9da037c65dc50a65f31ce1cb25218555b7e4dcc28f1c82d6f24255054cf9`，再运行 `sha256sum -c receipts.sha256` 检查 17 件材料。独立程序另核两个目标文件与反向单字变异，正确结果命中预注册摘要、错误结果命中原输入摘要。复核已存事件无需再次调用模型。

## 事件回放与反馈

先固定问题“该建议调用了几次命令、结束于哪一行、用量多少、属于哪个会话”。在 a8 A01 和 A02 的真实建议事件上，用全记录解析与只保留必需字段的逐行解析独立得到预先定义的结果，并交叉核对已封存的 receipt SHA-256、调用次数和 usage。命令仅取完成态并按 id 查重。两条历史记录分别覆盖有调用和零调用。

| a8 私有样本 | 全量事件字节 → 交给复盘者的字节 | 定位结果 |
|---|---:|---|
| `advice-simple/events.jsonl` | 21,400 → 272 | 5 次调用，完成回合第 15 行 |
| `advice-fixed-ticket/events.jsonl` | 3,102 → 204 | 0 次调用，完成回合第 4 行 |

两份均能恢复同一线程、已完成命令的行号及 ID、完成行、usage。原始文件仍须本地读取，摘要不回答“这条命令为何失败”。提取只减少复盘读者收到的正文，实际模型费用、全项目节约量未知。复核路径为本轮私有目录的 `protocol.txt`、`replay.py`、`replay-result.json`，以及 a8 验收页所指私有根的同名子目录。

在隔离的 XDG 状态目录对同一固定 pyz 实跑 `feedback record` 和 `show`，回读成功。旁路拦截仅允许本地 Git 身份查询，全程共 4 次 Git 调用，0 次模型、0 次外发。首次观测器误拦 Kit 正常使用的 `git rev-parse`，修正观测器后通过，产品未改。此结果覆盖本地记录与读回，外发授权沿用 a8 的独立门禁。

## a8 负担与反例

| 类别与证据 | 可能原因、取舍及反证 |
|---|---|
| 冗余读取。自举 AGENTS 为 55 行/4,695 字节，安装模板为 36 行/2,467 字节；两处 CLAUDE 各 1 行/11 字节 | 自举清单让各类接手按序读七份资料；目标模板已有按需提示。先定向缩短入口和手册触发，用 B 第 5–9 行作为反例。CLAUDE 的单指针保留。磁盘字节只度量文字规模 |
| 冲突的施工建议。`toolkit/skills/change-intake/SKILL.md` 头部和第 12–15 行提示用户可感知变化建三件套，后段允许已授权单区变更沿用原票；`session_brief.py` 先提示新需求建变更 | 小修 A/B 均未多建工单。已授权单区行为修正是静态冲突，有无额外审批尚待普通行为样本；优先修入口的条件，不能把历史样本登记为三份文件的节约 |
| 重复调查。a8 的 `advice-authoritative` 与 `advice-region` 超调用上限停止，回执为 −15，分别 7 / 13 次，28.50 / 25.64 秒；`advice-fixed-ticket` 用真实工单 0 次 shell、29.15 秒完成 | 优先提供已知路径与固定对象。三者题面不同，不能把差值当因果。EX3 仍需总包补一次正文；本轮初始 cwd 和预建图指向 a7，又发现目录局部索引并不存在 |
| 必要验证。真实 a7 显式空选错误返回成功，独审核出两条首次交付都漏掉 Node 原生选项 | a8 A10–A13 的退出码、真实消费者、空选、只收集、权限与集成保护继续保留。A01 的 strict lint 有低成本收益；一般 TDD 红灯与合理探索不计入返工 |
| 可选方法。a8 清洁盲评原 Kit 2/4、加 Matt diagnosing-bugs 3/4，44.44 / 58.14 秒，7 / 5 次命令；两组均漏安装消费者 | 早期 4/4 同分对照混入用户插件。后轮独有一项收益，新增整技能仍暂缓。a8 工程规范要求可判错的行为，固定 TDD 技能内部才要求先红后绿；本轮没有发现 Kit 全局要求所有任务 TDD |
| 委派与成本。a8 两路相同 Sol/medium，连续 905.4 秒、分段 988.8 秒，输入 6,417,933 / 6,406,121，重复提及十个文件仅为冷接线索 | 非缓存输入分别为 122,125 / 144,489。首次两路都漏原生选项，独审后产品另返工 694.8 秒。起跑订单补正、等待与缓存有差异；支持按耦合选写者。没有同模型不同深度证据 |

历史依据来自 [A01–A20 验收](../change-execution/acceptance.md) 所列同一私有根。已核 `ledger.json`、`context-reads.json`、两组 controls 的 `results.json`、上述建议与清洁试验回执、`suite/summary.log` 的索引摘要。A01 的 `simple.diff` 与状态文件可读，未列入原哈希索引。本轮新实验的预期另从已校验的安装物生成。

## 成熟原件（2026-11-27 核查）

| 原件与版本 | 可取的方法、宿主与实际代价 |
|---|---|
| Matt Pocock v1.3.2，`d1478fcb140db0b93c0c8df17bcfd311844749d0`，MIT。retro 2 件/4,515 字节，writing-for-agents 3 件/13,617 字节 | retro 在 Claude 声明人工触发，Codex 适配禁用隐式调用；它先加载 writing，再查指定会话，区分导航、自动检查及无效指令。writing 用触发条件决定是否读参考。两者均无运行脚本，借方法改现有反馈与文案；上游假设的额外审核与全局习惯须由 Kit 裁定。[retro](https://github.com/mattpocock/skills/tree/d1478fcb140db0b93c0c8df17bcfd311844749d0/skills/engineering/retro) [writing](https://github.com/mattpocock/skills/tree/d1478fcb140db0b93c0c8df17bcfd311844749d0/skills/productivity/writing-for-agents) |
| Superpowers v7.0.1，`2ce8aa15d05bd57213e6f746f953aafb7ded7a8b`，MIT。diagnosing-superpowers 20 件/41,699 字节 | 会话发现用路径、身份和时间确认；成本分析辨别增量与累计；定位到事件后才打开正文。整技能固定分派七名分析者，并面向上游归因和报告。仅借这三种取证方法，两个宿主的事件格式分别解释。[固定原件](https://github.com/obra/superpowers/tree/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b/skills/diagnosing-superpowers) |
| OpenAI Astra 指导 2026-09-11，Agent Skills Evals 2026-01-22 | 前者建议按场景缩短触发词、提供清晰完成条件；后者以固定提示、结构化事件、实物和确定性检查评分。本轮直接借用评估方法；对 Sol 的收益用实际 Sol 对照判断。网页未核出独立可再分发许可，仅引用，无新增运行库或 Eval 平台。[Astra 原文](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra) [Evals 原文](https://developers.openai.com/blog/eval-skills) |
| Codex CLI 0.172.0，官方公开源码 Apache-2.0 | 已核本机 `exec --help` 和三类实际事件，包括回合完成的计量。复用运行时已有 JSONL；一次性按字段筛取。CLI 源码许可与模型服务、网站文档分别适用。[结构化运行](https://developers.openai.com/codex/noninteractive) [源码许可](https://github.com/openai/codex/blob/main/LICENSE) |
| Claude Code 2.1.332，官方仓库列 Anthropic 商业条款 | 官方 hooks 说明提供会话标识、transcript_path、压缩事件；原生上下文支持 `/context`、`/compact`。只对获准的现成记录按需取证。本轮实测版本，未触发 Claude 会话或安装 hook；A15 的 6.09 秒只读回执不覆盖整包。[Hooks](https://code.claude.com/docs/en/hooks) [上下文](https://code.claude.com/docs/en/how-claude-code-works) [使用条款入口](https://github.com/anthropics/claude-code/blob/main/LICENSE.md) |
| Kit 0.2.0a8，feedback、精准测试、审核、私有记录 | 直接复用 `record/show`、Git、现有 JUnit 和审核回执。本包未引第三方运行依赖，未复制第三方正文。Kit 自有发布许可沿项目决策，不据上游 MIT 推定。[已有反馈选型](../../../decisions/0024-select-feedback.md) [已有执行选型](../../../decisions/0030-select-execution.md) |

三份技能目录与本机副本逐件比对，2/2、3/3、20/20 字节相同；两个上游许可原文均取自对应固定提交。路径、文件长度与摘要在本轮私有 `sources.json`。磁盘规模可用于估算维护面，加载 Token、完整 retro 或七角色方法在本项目的耗时及真实账单未知。若今后申请分发原件，另以相同输入做完整方法盲评并保留许可。
