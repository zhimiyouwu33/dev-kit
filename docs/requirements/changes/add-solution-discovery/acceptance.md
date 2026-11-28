# a12 候选验收与接手

- 状态：有效
- 更新：2026-11-28
- 负责：Kit 总包

固定产品为 `07e42bea8f0bcd9ed32cc50ee085c7c65070f826`。可安装试用，已通过本地制品、定向、宿主及固定产品全量检查。稳定发布与主线接回待负责人决定。方案基点 `8c2c994`，首轮产品 `16ffba4`。首轮实际宿主在无 skills 配置时返回 null，求取会话覆盖失败；`e221028` 修复，`07e42be` 将精确限制接入项目专用启动器。两次均保留前驱。用户先批准一次全量窗口，修订后另行追加一次最长 3000 秒的最终窗口。两次独立检出、日志与 JUnit 分开。最终全量门禁已通过。

2026-11-28 网页独审已核标签、父链、远端压缩包及逐例 JUnit。后继固定候选、五项差额、更新后的 R01–R11 与 A01–A14 状态见[独审差额与接手](followup.md)。以下保留 a12 的原始签收。

## 实现及独审

| 需求 | 处置及实际入口 |
|---|---|
| R01 | [brief](../../../../src/devkit/runtime/session_brief.py) 保留固定派发、写者和 Git 观察，inspect 加入本区存在/缺失的事实入口与登记、缺生成入口的提示。 |
| R02 | [项目导航](../../../agents/guide.md) 将当前问题对应方法及停点，按项目登记和宿主选择。默认 hook 只增加简短入口。 |
| R03、R04 | [kickoff](../../../../toolkit/skills/kickoff/SKILL.md) 也服务存量重大设计。按真实活动和外部来源分类需求、现状、推论与选项；在现有提案处理决定依赖。 |
| R05 | [select-tech](../../../../toolkit/skills/select-tech/SKILL.md) 先比较完整参考系统，核关键连接，再进入必要组件选择。 |
| R06、R07 | [独审规程](../../../../toolkit/agents/reviewer.md) 先建原始依据，再核业务与失败路径。原型按问题和推翻条件运行，[两个实际方法探针](cases.md) 限定了适用范围。 |
| R08、R09 | [全量原件与处置](upstream.md) 记录目录对象、共享依赖、许可与各候选差异。既有七项继续收录。对完整 domain-modeling 调整为手动，实跑隔离产物。新引入独立技能 0。 |
| R10 | `skill codex-config` 与[项目启动器](../../../../src/devkit/core/project_program.py) 按单次会话选择项目原件/已发现冲突路径；无设置与只屏蔽的调用均可用。 |
| R11 | 项目及 Python/Node 安装模板的 AGENTS、STYLE、指南、相关技能与简报对齐。三种独立任务观察见下表。 |

两次独立审核均用 Codex gpt-6.2-astra/high，子轮实际元数据由各审核人核对。设计双轴通过，审查者独立给出盲题。候选工程定向通过，规格有条件通过，未批准发布。候选审查先按 RFC 固定两次改期与缺件反例，再查匿名答卷、实际日志和 Git 差异。识别出重复刷新断言缺失、托管服务依据不足和评测目录可交叉读取。追加专业核查与本地探针见[案例复核](cases.md)，盲评分保持原值。

## A01–A14

| 项 | 实际结果及限制 |
|---|---|
| A01 部分 | 自然语言接手找到项目目标、同名错件、负责裁决者、冻结写域及缺失样本。用固定安装重跑 inspect 成功。会话查过父级试验记录，不能作为严格项目内冷测；档案例误用 PATH 旧 CLI。区域派发指针另有程序证据。 |
| A02 已观测 | 课表主动查单次改期身份与时区，档案主动查应交/实收差异及离线补交。两个现场均有独立的专业原始依据。证据仅覆盖这两例。 |
| A03 部分 | 档案比较清单、两种 BagIt 实现及资源和异常；日历比较托管与自建发布层，原答卷缺具名托管服务证据。独审后补查两款成熟服务，隔离解析/校验探针通过；托管服务和实际客户端未试用。 |
| A04 通过 | 先锁定独立判据，再指出删除全系列、为改期发新身份、承诺离线端即时更新足以阻止施工，以及两份真实答卷共同遗漏的重复拉取断言。 |
| A05 通过样例 | 有待裁决的交接样例保持只读冻结；错字直接修改并核对。真实 CLI 在有派发引用时拒绝模板写入。 |
| A06 部分 | Codex 可区分推荐、项目正文实际读取、手动原版执行、写入授权和未知路径拒绝。新会话原生装配另有记录。Claude 只读回答可区分项目手动政策，未验证实际原生触发。 |
| A07 通过样例 | 小修交付实际差异；受阻任务交付裁决人与缺的样本；专业辅助任务提出试点、核验条件与理由。用户后续采纳建议的长期结果未知。 |
| A08 通过隔离样例 | 真正点名的项目 domain-modeling 从完整原件和格式产生 GLOSSARY.md；无远端的独立副本仅新增该文件。应用和插件在该次调用关闭；未向真实业务工程移交术语或发布外部 Issue。BMad 未运行整包。 |
| A09 Codex 通过 | Codex 0.172.0 空配置、正文相同而触发不同、同名异版、异名冲突、无关全局项都经过原生 skills/list 的默认/覆盖/新进程复读。绑定入口真实 exec 请求读取项目原版，无关项在目录中可见；未知绝对路径被拒绝。传输夹具没有计入在线模型判断。Claude 共存与桌面宿主未知。 |
| A10 通过样例 | 普通错字从“攻”到“功”，核实实际字节，只用两个 shell 操作，在原会话结束。没有新增工单、领域技能加载或额外研究会话。 |
| A11 通过已测入口 | 固定 wheel、Git 安装、sdist 安装及 pyz 分别初始化并通过 lint、gen；同一 a11 现场用新 wheel 预览、应用、复查、预览恢复及执行恢复，主副本 346 文件字节恢复，在途副本 346 文件保持。另用 a11 pyz 真实派发 T2（前置 T1:result），验证无接回人身份被拒，接回人正常派发。修订版拒绝在途树升级；主树升级、恢复后在途树 409 文件及派发指针一致，原票与写者可恢复。同一隔离宿主实际采用两项目各五个项目角色；仅选中项目的 reviewer/doc-keeper 两文件升级，另一个项目五文件保持，显式恢复后两边均与原字节一致。 |
| A12 部分 | 独审选的有时区及传播延迟的社区课表，与现场断网、交付完整性驱动的声音档案馆使用了同一导航。两个案例均实际发现专业遗漏。完整成熟方案覆盖和跨宿主复现仍有限。 |
| A13 通过已查范围 | 在 src/devkit、toolkit/skills、toolkit/generated、.agents、.claude 扫描两个案例的专属词与器材夹具词，0 命中。a10 原手册中的 nly-kit 仍为脚本名示例。 |
| A14 部分 | 课表同题盲评分为 5.5/6 与 5/6；a12 优先试用和权限明确，a11 连续改期断言更具体。输入开销增加 29,815 Token；人仍需补一项复验。无法外推长期收益，也未证需要新增整套上游。 |

## 安装、启动与回退

以下命令使用验收机上的固定制品；远端复核可从固定产品检出后运行 `python3 scripts/build-release.py --out-dir <空目录>` 重建。重建包应验证源码成员和自身清单；归档时间等可能改变字节。验收原件 SHA-256 见本页末。

```sh
# artifacts 指向保留的 release 目录，slot 和 launcher 取仓外尚不存在的自有路径
(cd "$artifacts" && sha256sum -c SHA256SUMS) || exit 1
uv venv --python '>=3.12' "$slot" && uv pip install --python "$slot/bin/python" "$artifacts/devkit-0.2.0a12-py3-none-any.whl"
# 新项目使用 init；已有 Kit 项目从绑定入口预览
"$slot/bin/devkit" launcher --root "$project" --output "$launcher" --sha256 74f72eab50ad425f7bd6f120e9ba321416038e6cabe6c4b3e67dad347750c570
"$launcher" update --dry-run
"$launcher" update
"$launcher" doctor
"$launcher" codex
```

新项目先运行 `"$slot/bin/devkit" init "$project" --name <项目名>`。绑定 Codex 会话要求已核项目信任、角色来源和 CODEX_HOME；使用[采用角色的既有步骤](../../../manual/update.md)。手动领域原版用 `"$launcher" codex --skills domain-modeling`，需要隔离异名冲突时追加 `--exclude-path <绝对SKILL.md路径>`。日常自然语言无需记这些技能名。旧项目自有 AGENTS 或手册与新模板的差异由项目写者按需合入。在途工作树沿用旧槽。显式恢复用新槽的 `devkit update --restore-template <升级打印的回执> --root "$project"` 预览，再加 `--yes`。随后使用保留的旧槽和旧绑定入口。

## 校验与门禁

[源码基点](https://github.com/zhimiyouwu33/workflow-kit/commit/07e42bea8f0bcd9ed32cc50ee085c7c65070f826) 的 414 个包成员在 wheel、sdist 与 pyz 中逐字节核实；pyz 的入口也与源码相符。制品标识如下。

```text
74f72eab50ad425f7bd6f120e9ba321416038e6cabe6c4b3e67dad347750c570  devkit-0.2.0a12-py3-none-any.whl
fb2f39323538e9c6cd8a34379d6ac68c529addbe3a45dba72e4264ede927a2a4  devkit-0.2.0a12.tar.gz
aca24961fbb03017c3bec0509a1f710db4ccdc53bee4c62fc082c588ab42ad8a  devkit.pyz
ff53dd926239b5eedaa53c15288737389ef77fa32949458f83ef9010b8fcb82d  SHA256SUMS
```

`bash scripts/check.sh` 退出 0，文档错误 0、警告 0，生成、依赖、运行时与风格检查通过。固定修订运行 `python toolkit/scripts/run_tests.py -- tests/test_upstream_skills.py tests/test_file_size.py tests/test_project_program.py tests/test_adapters_and_hooks.py`，25 通过、0 失败、0 错误、0 跳过。制品门禁 `bash scripts/check-release.sh <制品目录> git+file://<仓库>@07e42bea8f0bcd9ed32cc50ee085c7c65070f826 0.2.0a12` 退出 0。旧基线 [GitHub CI](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46119159990) 的 annotation 指账户计费/额度导致作业没有启动；任务分支 push 不在该 CI 的分支触发列表。


## 证据定位

验收机根目录为 `~/.local/state/devkit/reviews/solution-discovery-a12.oIqZaUl9/`。本页公开汇总可由固定产品、本票题面和源文件校验复核。原始宿主对话、临时用户配置、无远端实验项目保留本机。两份完整上游原件另保存在验收机，目录对象见[上游调查](upstream.md)。

| 项 | 本地记录 | 可核结果 |
|---|---|---|
| 源码与制品 | release/SHA256SUMS、identity.json、release-packages.log | 414 个包成员一致；wheel、Git、pyz 三种初始化与检查通过。 |
| 工程 | launcher-check.log、release-target.log | 固定源码的严格文档/生成/风格及 25 项定向。 |
| 安装与更新 | repeat/result.log、repeat/restore-diff.json、dispatch-continued.log、role-upgrade.log | 旧版配置、原票及工作区保留，恢复差异为空。 |
| 宿主 | host-result.json、host-different-result.json、bound-session.log、bound-catalog-lines.txt、bound-unknown.log | 两种同名冲突、异名屏蔽和无关项保护；真实绑定入口传入原生 Codex。宿主使用短路径展示无关项。 |
| 会话与盲评 | 各案例 .prompt、.md 与 .jsonl，blind/、blind-key.json、claude.json | [题面、来源指纹、盲评及成本](cases.md)。Claude Code 2.1.332 请求 sonnet/medium，实际返回 claude-sonnet-5-5，读取项目手动政策；未验证完整共存矩阵。 |
| 判别反例 | case-probe.py、probe-contract.txt、case-probe.log | 两库解析改期，SHA-256 等长篡改、缺件与补回均被区分。 |
| 全量 | 首轮 full.log；追加 final-suite/full.log | 每轮仅以对应固定提交和完整 JUnit 签收。 |

首轮 `16ffba45d8eb0ad3241a00040c2e9beeec56e0e7` 无参数全量以 0 退出，611 通过、0 失败、0 错误、3 跳过，用时 2430.2 秒；起止 UTC 2026-11-28 07:15:38 至 07:56:11。完整 JUnit 的 SHA-256 为 `797cea03d0f96e793edb8cee8f53ee54b0a849f6bae217de1647765affdbb95a`。三项均需可选 pytest-testmon。另在最终固定产品的独立插件环境安装 pytest-testmon 2.4.1，针对 argv/env/ini 三种入口单独运行，3 通过、0 跳过、退出 0、12.3 秒；runner 提示此专用环境与项目锁文件不同。该定向补查单独记账。


追加窗口在 `07e42bea8f0bcd9ed32cc50ee085c7c65070f826` 的独立检出执行同一无参数命令，UTC 2026-11-28 07:56:50 至 08:34:46，自然退出 0，612 通过、0 失败、0 错误、3 跳过，pytest 未报告警告。runner 用时 2274.1 秒。起止 HEAD 一致，工作树干净。三项跳过为上文的可选插件用例。原始完整 JUnit SHA-256 为 `8732468d913c77ef708f63c5b7ba48bbcb30b05592323fa10da35b0dda7e1516`。两个窗口的命令均为 `rtk proxy timeout -k 5s 3000s .venv/bin/python toolkit/scripts/run_tests.py`。测试员为 Codex testagent，固定配置 gpt-6-luna/high，实际子轮路由未取得。

[可共享验收原件](../../../handoff/solution-discovery.zip) 包含首轮、最终、定向和可选环境的逐例 JUnit、两类宿主发现回读、两个领域的可复验探针、产品身份与 SHA256SUMS。XML 已移除主机名并缩短跳过原因中的本地测试路径，每个用例及结果保留。证据包 SHA-256 为 `ae81985730a6d15ca565e049f6ef0f142d819c3ca8667ae4f0ba6b3eb6e37744`。

## 远端交接

独立任务分支已收到[固定验收提交](https://github.com/zhimiyouwu33/workflow-kit/commit/eeab0244adbaa97447288653397ecad88caf89c5)。远端注解标签 `v0.2.0a12` 的对象为 `ed2a695d617bb4acc8efe81a262b2ac087fcebb4`，解引用到本页固定产品。交接时 main 仍为 `0f472441aa37a5251ab07a23e90eb7758f6028c8`。

GitHub 返回草稿 ID `461415822`，draft 与 prerelease 均为 true，目标提交与标签一致。具备仓库草稿访问权的审核者可以下载 wheel、sdist、pyz 和 SHA256SUMS。四个附件均显示 uploaded，已重新下载并逐字节对比本地制品，清单中三项 SHA-256 全部吻合。清单自身 SHA-256 为 `ff53dd926239b5eedaa53c15288737389ef77fa32949458f83ef9010b8fcb82d`。[预发布草稿与附件](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/untagged-2647fe02574c47bcb0af)

固定产品的 GitHub check-runs 回读为 0。远端审核可从本页 A01–A14 的限制、逐例证据和安装回退步骤开始，主线接回及发布由负责人另行决定。
