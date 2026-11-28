# a9 工作流减负与按需复盘验收

- 状态：有效
- 更新：2026-11-27
- 负责：Kit 总包

产品 `0.2.0a9` 固定于 `62cb555955eb130809f10116e4f04f116453756a`。方案 `b1b593c9c3468be1b582b27b72a23dd7c121a08c` 和固定产品各经独立规格、工程审核通过。用户给予条件施工授权和 C 组一次实验额度。**a9 已具备本地候选签收条件。** 本轮从验收交接 `df2a560283c10a9c55398d814df495946b34014e` 接续，在固定产品的干净独立工作树完成无参全量门禁。最明确的收益是同题小修少读两份资料，同时保住严格文档检查。项目整体工期、费用和跨宿主效率仍未验证。

## 原生、a8 与精简指引

原错字任务 A/B 的预注册和来源见[既有证据](evidence.md)。C 从 B 的相同 Git 输入 `dd0066886f8c1bd7586bd6827250a767da98bff8` 建隔离副本，只投影已安装产品 P1 的 12 份源文件或生成说明，保留 a8 的目标手册及独立正确摘要。P2 正好改了同一手册，直接用新版全文会污染题目。C 与 B 使用同一简报注入方式。请求同一 CLI 0.172.0、Sol/medium、权限和用户技能限制，预检复核 51 个禁用路径及同一 argv，串行执行。

| 结果 | A 原生 | B 完整 a8 项目 | C 精简指引 |
|---|---:|---:|---:|
| 正确摘要且只改目标文件 | 是 | 是 | 是 |
| 项目 strict lint | 没有此入口 | 通过 | 通过 |
| Git 差异检查、额外工单数 | 通过、0 | 通过、0 | 通过、0 |
| 实际完成的 shell 调用 | 5 | 6 | 6，全部退出 0 |
| 墙钟、宿主退出 | 23.86 秒、0 | 36.03 秒、0 | 20.43 秒至截停、−9 |
| 累计输入 / 其中缓存 | 121,201 / 105,728 | 171,707 / 151,168 | 未取得回合计量 |
| 非缓存输入 / 输出 / 其中推理 | 15,473 / 319 / 0 | 20,539 / 892 / 244 | 均未知 |

C 的有效成本包括定位手册、单文件编辑、strict lint 和 Git 差异验证。C 的首个工具调用仍读了手册技能和 STYLE；B 另外读取索引和全局设计模板。B 相关读取返回 22,674 字节，C 为 18,555 字节，两者均包含目标文件。正文读取请求由 Agent 选择，无法把耗时或 Token 精确拆给某条规则。原错字本是三件套的例外，三组都没有建新票。C 消除了本样本的部分额外读取，未证明所有小修都能跳过技能。

C 的采样器为保证最多六次命令，在第六次串行调用完成后立即结束进程。当时独立答案、限定路径和验证均已通过，但未产生最终答复与 `turn.completed`。因此 C 的完整交付用时、节费比例、上下文峰值、压缩及账单未知。未重跑 A/B/C，未新增模型实验。此项限制也使 A/B 的正常退出时间不能与 C 直接比较。

## E01–E08 的实际处置

| 需求 | 处置 | 实物及剩余边界 |
|---|---|---|
| E01 | 已实现调查、有证据保留严格检查 | B 第 5、7、9 行显示实际读取。旧简报与根说明要求索引/STYLE，旧 manual 对“更新手册”触发宽泛；B 还自行探查架构文件。C 第 5 行仍读 manual 和 STYLE。没有证据把全部成本归给建票 |
| E02 | 已实现 | 根、core、Python、Node、节点及 change-intake 入口按既有授权、写域和契约分流。历史 EX1 在已批准 GROUP 内修复可见行为，提交 `74b5fea` 只改 4 个实现/测试文件。a9 对同题空选、真实匹配和失败保留真实退出；会改变合同或写者的决定仍需原审批 |
| E03 | 复用 TDD，修正 Kit 指导 | 固定上游仍为 auto，描述涵盖集成测试，正文要求测试前确认边界、先红后绿。项目说明把已批准的接口与判据作为确认依据；边界未知或变化才再问。重要缺陷用旧错误与正确行为相判。a7 显式空选退出 0；固定 a9 相同输入退出 5，匹配、无筛选合法空项目、故意错误期望分别退出 0、0、1 |
| E04 | 有证据保留，深度效率后置 | 在固定产品上分别查两个宿主的 node/reviewer/tester。Codex 为 Sol/medium、Astra/high、Luna/high；Claude 配置为 Sonnet/medium、Opus/high、Haiku/low。普通任务可由现写者完成。独审实际 Astra/high、施工 Sol/medium、独立测试 Luna/high；宿主未给出可核实的服务档位。没有发现配置缺陷；只有同类任务反复出现质量/预算失配才申请同模型只变深度的对照 |
| E05 | 复用已有能力，按需借方法 | 固定 Matt 与 Superpowers 原件的许可、宿主和成本见 evidence。复用证据定位、按条件读资料和程序评分；额外安装、七助手调查、模型路由平台均未引入 |
| E06 | 已实现于现有 feedback | 从安装手册实际提取代码，核对获准的已结束事件文件、线程、事件类型、行号与计量；缺字段输出未知。真文件与错误线程、错误类型、越界、混线程、文件缺失、截断对照可复核。record/show 真实进程仅需本地身份查询，默认 0 助手、0 发送 |
| E07 | 已完成一次有限对照，复杂收益未验证 | A/B 两个完成回合及 C 一次受控复测。复杂功能、冷接、协作以历史真实旅程和候选定向/全量作回归证据；没有同条件原生整包、不同深度或 Claude 整包效率结论 |
| E08 | 复用升级、验收、回退，退出决策已示例化 | 本次改既有规则与技能触发，保留 TDD/角色表，反馈允许删除、合并、改按需、程序化、修正、保留或暂缓。用独立 uv 槽位走过 a8→a9、模板恢复与 CLI 恢复；证实可以退回 |

## 本地复盘入口

从消费项目运行 `devkit feedback record --owner unknown --kind idea "现象及获准证据位置"`，再用 `devkit feedback show <编号>` 查看。将路径、线程和行/事件编号连回原件；需要解释原因时，只回查所需事件。若提出改进，写依据、可能原因、做法、收益、风险和验法。Kit、业务分别用 kit/project；宿主、模型和未定原因写入 unknown 的私有正文。整理与外发分别沿用现有授权。

本次把 B/C 的剩余读取实际存为本地反馈 `d6a2b8bf5b214495ac9d42185989f5e9`。C 的截停是预定实验边界，正常 TDD 红灯是预期验证；a8 独审反例迫使产品重新施工的 694.8 秒才记返工。是否因触发词过宽仍待证，建议保留严格检查，等同类案例再决定是否继续收窄手册技能。原始 B/C 文件哈希前后一致。回放不会自动判断原因，也不扫描其他会话。

## 本地验证与升级

本轮私有证据根为 `/home/apollo/.local/state/devkit/reviews/workflow-product.HFYHeRwq`。可复制日志、JUnit、打包字节比对、真实事件及更新日志均从此目录进入。这里只记录判据和结果，原始会话不进入仓库。a8 旧验收和私有根见[上一版本](../change-execution/acceptance.md)。

本机 `acceptance.sha256` 索引 38 件，索引 SHA-256 为 `82b7d3ae403d2dc6c321845c52bd4c6a5399b5df54c5aab6250ce07858e3fda8`；在证据目录执行 `sha256sum -c --status acceptance.sha256` 退出 0。

| 核验 | 实际结果与证据入口 |
|---|---|
| 施工自检、影响面 | `bash scripts/check.sh` 退出 0，自举和种子文档 0 错、0 警告。技能、适配、文档、反馈和角色六文件定向 61 过、0 跳，退出 0。pytest-testmon 2.4.1 真插件三条 3 过、0 跳，退出 0。见 `check-final.log`、`focused.log`、`plugins.log` 与 JUnit |
| 冷接与保护 | R2 经真实派票或拒绝、冷接和停工复用、双轴公共语义与联合接回；12 过、0 失败/错误/跳过，退出 0，485.3 秒。见 `r2.log`、`r2.exit` 和 `wk-delivery-zBEt2Tod/summary.txt` 及其 JUnit。另跑 4 个定向 nodeid 展开为 5 项，错前置 SHA 的新/复用区域、未批准私有来源改变公共语义、区外注入与只收集、区域无真实通过项均得到预期结果；5 过、0 跳、退出 0，92.5 秒，见 `controls.log`。 |
| 无参候选全量 | 默认受控窗口运行无参 runner，守卫在 1,800 秒到限返回 124，报告 TIMEOUT；没有 runner 的退出码、整套最终计数或完整 JUnit。见 `full-command.sh`、`full.log`、`full-outer.exit`、`full-guard.json`。本次按授权在同一产品的 50 分钟窗口完成，详见下节。 |
| 制品与模板 | wheel、sdist、pyz 各自的 405 个包文件与 Git 完整集合及逐文件字节相等。wheel、固定本地 Git、pyz、sdist 从项目外运行；core/Python/Node 各自 init、严格 lint、gen --check、brief 均退出 0，亦实际创建节点。见 `dist/SHA256SUMS`、`package-files.json`、`dist-codes.jsonl`、`release.log` |
| 真实复盘与费用 | `feedback/receipt.jsonl`、`feedback/proof.json`、`feedback/c-retro.json`；C 的预检、输入、原始事件和中止状态在 `C/`。A/B 沿用既有证据，无账单。候选执行角色信息见 `roles.json` 与 `actual-roles.json` |
| 更新与回退 | 在挂载隔离的本机私有槽位，固定 wheel+源码+摘要先预览，再前进至 a9，用真实模板和 CLI 恢复入口回到 a8。347 个既有文件及业务自有内容恢复一致。初次对比把 12 份恢复历史备份也算成差异；逐件核对其均为与原内容相同的留存备份。见 `upgrade/receipt.jsonl`、`upgrade/restored.json`、`upgrade/backup-verification.json` |

## 最终本地全量回执

2026-11-27（本机时间），独立测试员在 `/home/apollo/.local/state/devkit/reviews/a9-suite.tkaHe7RP/checkout` 运行一次无参 `python toolkit/scripts/run_tests.py`。完整 JUnit 共 576 项，573 通过、0 失败、0 错误、3 跳过。runner 用时 2,145.9 秒，runner 与守卫实际退出码均为 0，守卫结果为 COMPLETED。原始 pytest 日志未报告警告。跳过的三项分别为 pytest-testmon 的 argv、env、ini 用例，逐项对上既有插件 JUnit 中通过的三个用例。

证据目录为 `/home/apollo/.local/state/devkit/reviews/a9-suite.tkaHe7RP`。从上述 checkout 调用的守卫命令如下，变量指向实际绝对路径。内层命令、环境设置与退出码保全见 `payload.sh`。

```sh
evidence=/home/apollo/.local/state/devkit/reviews/a9-suite.tkaHe7RP
neuly-dev --policy "$evidence/policy-run.json" --report "$evidence/guard.json" run --timeout 3000 -- bash "$evidence/payload.sh"
```

- 身份见 `identity.json`。验收交接的直接父提交为固定产品。测试从该产品单独检出，前后工作树干净。Python 3.13.13、pytest 9.2.0、Node 24.16.0、uv 0.11.13，离线锁文件和环境一致。私有策略只有 `max_seconds` 从 1800 改为 3000，原策略内容前后一致。
- 完整 JUnit 与 pytest 日志分别在 `tmp/devkit-tests/checkout/20261127-161213-c_8bvmv4/junit.xml` 和同目录的 `output.log`。守卫与 runner 的摘要见 `full.log`，机器回执见 `guard.json`、`outer.exit`、`suite.exit`。本次 13 件证据的 `acceptance.sha256` 索引摘要为 `a491d8c6c9437a645dbd72a7d37530ab4533ac8344155d140a4e7001a230a7e7`。
- 原 38 件索引校验通过。本轮复核沿用 E01–E08 处置及独审、定向、R2、插件、安装升级与回退证据。C 组完整耗时与 Token 未知，模型深度效果、Claude 整包及复杂任务效率收益仍待验证。建议下一步在真实业务项目中试用固定 a9。

旧项目的 `AGENTS.md`、节点说明与用户手册属于 scaffold（初始化后由项目维护）。统一更新会刷新受管技能、简报并按既有规则合并工程规范；旧项目要采用新版入口措辞或手册示例，可比较在临时目录用固定候选 init 的对应文件，由项目负责人合入。升级所有者文档仍须保留自定义，不静默覆盖。

## 远端接手与发布阻断

从任务分支 `change/toolkit/change-workflow` 读取本页、[进度](../../../progress.md)和 [STATE](../../../../memory/STATE.md)。注释标签 `v0.2.0a9` 固定产品 `62cb555955eb130809f10116e4f04f116453756a`，其直接后继依次为验收交接 `df2a560283c10a9c55398d814df495946b34014e`、最终本地验收 `e90c676074283cafe97a8d9a16446ec2da5480c0`。运行 `git diff --name-status 62cb555 e90c676` 可见九个变动路径，均为验收、需求处置、索引及状态文档。相同产品沿用原构建与测试回执。

独审结论为方案通过、固定产品的规格与代码审核通过。审核确认同区小修可以沿原票执行，写域与契约升级仍受保护，复盘可从指定线程与事件定位原文。角色及回合定位见原 38 件索引中的 `actual-roles.json`；全量 JUnit 和原日志见 13 件索引。两份索引的摘要及本机路径见上文，持有私有证据者可在各自目录用 `sha256sum -c acceptance.sha256` 复核。

GitHub 上的 a9 为预发布草稿。四个附件为 wheel、sdist、pyz 和 `SHA256SUMS`，清单自身 SHA-256 为 `219a26378dcb49d86be384f9620f171110c51a32d1c84bac7279a1980a21cf11`。三件制品的下载校验已通过。当前可下载的预发布为 a5；a9 发布仍受 Actions 额度耗尽及固定产品缺少远端矩阵结果阻断。[GitHub 草稿](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/untagged-e2f136fdbee842a0efae)

**额度恢复后的验证。** 现有 `ci.yml` 接受 PR、指定分支 push 和工作流调用，未提供手动调度。普通 a9 标签也不匹配稳定版发布工作流。只推送无关联开放 PR 的接手分支不会运行该矩阵。[现有 CI](../../../../.github/workflows/ci.yml) · [标签发布条件](../../../../.github/workflows/release.yml)

1. 在获得远端验证授权后，以产品标签的完整提交建立临时基准分支。从同一提交派生验证分支，用草稿 PR 触发现有 CI。GitHub 默认检出 PR 的模拟合并提交。为让每项实际测试精确落在产品 SHA，验证分支仅将原 lint、test 两处 checkout 的 `ref` 固定为上述完整产品 SHA，并在检出后断言及记录 `git rev-parse HEAD`。保留原工作流的矩阵、命令、权限和通过标准。该临时 PR 只用于验证，无需合并或移动产品标签。[GitHub 对 PR 检出的说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#how-the-merge-branch-affects-your-workflow)
2. 留存 run URL、五个 job 的实际检出 SHA、步骤和退出结果。lint 以及 Ubuntu/macOS × Python 3.12/3.14 的四组测试均实跑通过后，才可登记远端通过。核对草稿制品和标签后按发布授权处理。仅有 PR 绿色标记、跳过的 job 或验收文档提交上的运行均不能签收固定产品。

## 真实项目试用前的观察项

- TDD 技能与工单都可能要求确认测试边界。若边界已在票内确认又被询问，记录原判据、重复提问和实际中断；若确有新增边界，记录变化。现阶段尚无足以启动修补的实例。
- 启用的普通 `githooks/pre-commit` 运行默认文档检查，错误会阻止提交；`scripts/check.sh` 使用 `--strict`，警告也会失败。试用时记录具体命令、警告和退出码，区分提交检查与候选验收。现有检查继续沿用。
- 既有安装升级证据覆盖隔离环境；上游源码比对和实验中排除用户技能也已记录。尚缺实际业务环境中对本机生效 CLI 的路径、版本、更新来源与项目模板升级预览，以及 Codex/Claude 实际发现和触发的全局 Matt、Superpowers 版本、来源及重叠项的完整回执。试用前先做只读核查，记下结果和需负责人决定的差异。
