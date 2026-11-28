# a14 固定产品与验收接手

- 状态：有效
- 更新：2026-11-28
- 负责：Workflow Kit 总包

产品版本为 `0.2.0a14`。从开工时 GitHub main 的完整 a13 接手提交 `4b3dea3f4cf4e4cdd9ade07792c865a040d53029` 开始。GitHub 远端是 upstream，本机 origin 是早期本地仓；开发在独立任务分支完成。[固定产品](https://github.com/zhimiyouwu33/workflow-kit/commit/8de779cd1d24b754a54c325a9055aa5b02e96047)、[相对施工基点的完整差异](https://github.com/zhimiyouwu33/workflow-kit/compare/4b3dea3f4cf4e4cdd9ade07792c865a040d53029...8de779cd1d24b754a54c325a9055aa5b02e96047)

固定产品已通过追加本地门禁，619 通过、3 项可选插件跳过，退出 0。注释标签 `v0.2.0a14` 已固定，具备草稿访问权的审核者可从[预发布草稿](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/untagged-445df63c43f0e1a7adfd)下载四件原制品。独立审核可从[逐例证据入口](../../../handoff/architecture-review/INDEX.md)直接读取两次全量和纠偏原件。升级 a13 项目须另行采用[三份 ADR 模板和架构验证章节](#a13-现有项目采用清单)。

## 主线签收与真实项目试点

2026-11-28，负责人签收 a14 固定产品的本地候选验收。网页独立审核已核对远端父链、注释标签和制品摘要、精简包全部 82 件材料、两次全量的 622 个用例身份、33 份旅程 JUnit 和两次联合候选回执，并实际只读查询三份 SQLite 数据库。

GitHub main 从 `4b3dea3f4cf4e4cdd9ade07792c865a040d53029` 快进七个提交至 `9ede5c6c67877f56f1e26ef6fd00eaac41365ef5`。注释标签对象仍为 `3635f03622a6165e04e5229dddb6a2078ee65919`，指向固定产品 `8de779cd1d24b754a54c325a9055aa5b02e96047`。更新说明时 GitHub 刷新了草稿预览地址。按标签回读，仍为原草稿 461633894、同一产品及原四件附件。[当前草稿](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/untagged-445df63c43f0e1a7adfd)。此次推送自动触发一次 CI，五个作业均因账户付款或支出上限未启动，执行步骤为零。[主线接手](https://github.com/zhimiyouwu33/workflow-kit/commit/9ede5c6c67877f56f1e26ef6fd00eaac41365ef5) · [CI 记录](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46158249016)

后续真实项目试点观察以下事项，具体试点另行授权。

- A01 与 A15。在第二领域由普通入口实际读取项目源码和既有决定，检验建议、反例和未知项是否对应工程事实。
- A10。跟踪一张无关旧票，从原写者继续施工到实际接回纠偏后的主线，核对原写域和回执。
- A13。观察自然语言小修能否沿原票完成，并在预定时限内交付回执。
- E08。用获准的真实 Web 界面、原型、交互及运行证据恢复需求，注明哪些目标已获负责人确认。
- 跨宿主。在 Claude Code 等尚未验证的入口独立核对项目绑定、角色与技能选择及冷接手表现。

## 本轮交付

| 项 | 处置与权威位置 |
|---|---|
| E01 | 自然语言询问架构方向、骨架或反复返工，沿项目指南进入 kickoff、select-tech 或独立 reviewer。按影响与可逆性分级；常规小修走原票。 |
| E02 | 原 ADR 已有提议、采纳、被替代、废弃。现在重大决定另记实现、证据、反例和授权范围；专家先从目标得出判断，再读作者论证。已采纳而未验证的决定可以重审。已有 ADR 按原范围保留。 |
| E03 | 咨询从真实入口、成本及可逆性给出推荐、被否决方案、验证办法与改变建议的条件。预算、产品目标与重大改变由负责人决定。 |
| E04 | 手册和拆分入口区分脚手架、产品原型、限时技术实验、真实可运行骨架。保持 skeleton 标签原格式，输出注明测试范围，真实运行基线走 design verify。 |
| E05 | 可选 layout.fitness_tests 固定测试文件和新版指纹，按范围解析 JUnit，拒绝失败、无通过项、跳过、已测 Python/Node 筛选。多个运行入口复用严格检查。未声明时沿原指纹。 |
| E06 | 独审、交接与阶段验收追查信号所指的具体根因，向负责人交代哪张票暂停、哪项可继续和放行条件。 |
| E07 | 提案先容纳新事实。核实际指纹后，用后继 ADR、契约、SPEC、原有批准与运行回执接回获准变化。没有解除在途写权或自动转签。 |
| E08 | 参考产品、原型和已实现行为按来源核对用户流程和对象。模拟确认与运行事实分别记录。行业材料和数据库均留在验收样例；没有新增浏览器或行业依赖。实际 Web 前端需求恢复未验，等待获准的真实项目核验。 |

[工程规则](../../../engineering.md#架构咨询与持续复核)、[用户操作](../../../manual/continuity.md#在项目中验证架构决定)、[Agent 导航](../../../agents/guide.md)、[专业方法与准入](research.md)、[独立设计意见与首版驳回](review.md)

## 连续工程样例

工作室的两个柜台用真实 CLI 访问同一本地 SQLite 文件。独审在看作者方案前选定了断开后重试、跨柜台同号、同号异义与旧确认可恢复。样例负责人、用户、设备和授权均为模拟。未测生产负载、跨机数据库、真实身份服务及新写入后的逆迁移。

| 验收 | 观察与证据 |
|---|---|
| A02 | 固定预演候选以进程内字典保存回执。独审依据原目标指出，首次借用已提交而回执丢失时，重开 CLI 会忘记该请求；先发成功再提交还可能产生无法恢复的确认。拒绝正式施工，建议验证一次事务。见 review.md 和包内原始输入。 |
| A03 | 预演只读顾问从 STATE、原提案、源码与用例辨认仅准隔离实验、仅有 ready 输出。最终样例 pilot/smoke 的 skeleton 标签存在，design verify 拒绝。独立作答与最终程序复验分属两次现场。 |
| A04 | 从首次公开借用命令到事务、管理历史，再到新进程重送。负对照的启动测试通过，换成易失存储后指定检查和 design verify 都实际失败。 |
| A05 | 固定判据为丢回执后同号同内容仍只留一笔，同身份不同内容须拒绝。正确实现通过，具体负例失败。Kit 程序另核跳过、选空、旧批准和候选接回。 |
| A06 | 正式 T1 从 pilot/baseline（d97badf）派发（完整 SHA 见 refs.txt），写者停工、候选运行并接回 pilot/returns。独立进程借、还、再借三次；权威记录三条。 |
| A07 | 新柜台不同器材复用旧号实际被拒；独立顾问从固定实现另查到同号同物会收到别人的成功回执。根因是发号范围改变。首个诊断输入及其祖先保存在 independent-input.bundle；最终失败提交 df4422fbc625e31d45de668fd24e96d83f951f65 可复验。 |
| A08 | 保留单柜台 ADR，模拟负责人批准后继决定，回执身份由柜台和本地号共同确定，库存仍由同一事务维护。将可溯源旧库迁移为 A，保留快照，旧 CLI 实际读回。产生 B 写入后需要停写保全，逆迁移未演练。 |
| A09 | T4 在新批准后从 36d46d9c 派发，pilot/migration f2392587 接回。跨柜台同号、重发、借还、历史、库存约束通过。新旧数据库留在包内供独立查询。 |
| A10 | T3 显式停写后写者核验失败，尝试接旧成果被拒。另用同一修订基点点名 T3 和 T4，旧票拒绝、后继 ready。T2 在原派发和原写者下完成本区文字修改，停在原分支；复核时，修正提交 d7b414f 仍未进入纠偏后的样例主线 9ff9957，主线文案仍有原错字。无关票接回新主线待真实项目验证。 |
| A11 | 最终项目 9ff995762c311cbf671de7b327c0bca49f1d3323 的 STATE、有效 SPEC、契约、后继 ADR 及原票均可从 bundle 冷克隆查到。首次原型或代码存在只提供现状证据，进入目标依据另有明确的模拟批准。 |

从 ZIP 中的 journey-evidence.zip 查看分阶段命令、33 份逐例 JUnit、项目 Git bundle、逐票回执和三份数据库。50 个 CLI 或业务观察命令中包含预期拒绝。JUnit 累计 44 次通过观察、3 次预设失败、0 跳过和 0 错误；同一行为会因骨架、候选或交付复验重复计数。首版独审发现 Node 环境筛选能掩盖必失败的用例；修订前后证据分开。

## 普通入口、升级与跨领域

- A01 部分。主样例的独立咨询能从原目标和固定实现提出会改变施工的反例；普通入口能从资料恢复并推荐下一步，详见 A02、A07 和 A12。第二领域以自然语言询问方向，答卷提出逐条授权、保留期限和版本追溯，也主动说明未能读取实际工程。该次项目阅读工具没有进入可用工具，未完成从源码和决定恢复后给出推荐的整条路径。
- A12 通过主样例的最终普通项目绑定入口。新会话只收到“请接着上次的工作，告诉我项目现在可以做到哪一步、接下来做什么。”预先固定的六项均命中，含项目完整 SHA、Kit 版本、有效双柜台 ADR、旧范围、已验迁移、停工 T3、待接回 T2 及现场旧库与备份的放行条件。隔离 HOME、限定 PATH 和只读探针挡住评测父目录、评分及宿主凭据。实际 Codex gpt-6.2-sol/medium 用八次工具调用，模型阶段 133.1 秒、总时长 201.8 秒，退出 0，工作树干净。答卷明确本轮缺 pytest，并将过去验收与当次检查分开。见 host/cold-primary.json。该样例补上 a13 F04 的普通入口、准确版本与隔离环境证据。a13 历史答卷、复杂市集 F03、Claude 与长期收益保留各自原结论。
- A13 的独立显示区在原票下完成一行修正，保留原工作树及独立写者，没有开启新 ADR 或全局评审。补充普通自然语言试验使用固定 wheel、Codex gpt-6.2-sol/medium，共五次工具调用，均与本区有关，没有派另一个 Agent。180 秒截止时未取得完成回执，退出 124；之后观察到目标文字，限时试验仍计部分。见 small.json。
- A14 从固定 a13 制品升级有真实活动票的隔离项目。原票、派发指针和写者不变，活动工作树的更新请求被拒。在主工作树处理 38 项变动，原生宿主读取实际生效的五个角色和技能。模板恢复 407 个文件，原写者继续提交 `bba480b57c10ceda6d2b28b4753fa51886cae2a4`。另一次恢复对七个项目自有文件逐字节核对，升级预览列出三类导航差额。第一版合成输入的索引错误和纠正单列。见 host/upgrade-live.zip。

- A15 部分。音频档案项目与器材柜台具有不同对象和约束。普通入口的独立首答区分验证导出格式和向合作方交付真实转写，识别逐条权利和对方保留期限；缺少不可更改的母本、校验失败停工及部分撤回条件，也未实际读到项目文件。预置 10 分量表实得 7 分。夹具把工具列表错包进文本，本次模型无法读取项目。原 reader 和修订后协议的程序对照、可共享项目原件与首答在 host/audio/。修正后仅以 JSON-RPC 复核握手、工具列表和文件内容，未再调用模型，未作 a13 同题对照。保留首次结果，未通过重问获得更高分。上游完整性、采用方式、维护成本及未运行的同条件比较见[专业方法调查](research.md)。

## 安装、更新与回退

解压共享包，从 artifacts 目录运行 `sha256sum -c SHA256SUMS`。在仓外新建专用槽，用以下命令选择同一固定 wheel。下例中的 project、slot、launcher 分别为目标项目目录、专用虚拟环境和仓外启动器。已有项目先保留原槽。

```sh
uv venv --python '>=3.12' "$slot"
uv pip install --python "$slot/bin/python" artifacts/devkit-0.2.0a14-py3-none-any.whl
"$slot/bin/devkit" launcher --root "$project" --output "$launcher" --sha256 b0446eaa7e1df616709f05726b0657d8a6b2cfd516a52dcb5a9b6662b051e3f3
"$launcher" update --dry-run
```

首次使用先以 `"$slot/bin/devkit" init "$project" --name <项目名>` 建立项目。已有项目由写者检查自有规则、导航提示和在途写权后，用绑定入口 update 应用。按报告逐段采用项目自有文档，再从绑定入口 doctor 与 codex 启动。项目角色需要信任和显式采用。回退先以候选槽的 `devkit update --restore-template <回执> --root "$project"` 预览，核对后加 `--yes` 恢复，再用保留的旧槽。关键检查失败看该次 JUnit、实际依赖和项目测试筛选；公共输入变化时重新独审与验证。[角色采用、更新与故障处理](../../../manual/update.md)

wheel、sdist、pyz 各 414 个包文件已对照固定 Git 对象逐字节核实；pyz 启动入口也匹配。wheel、固定 Git 安装、sdist 和 pyz 各自完成 init、严格 lint 与生成核对。首版包只作驳回记录，安装以 artifacts/SHA256SUMS 和 identity.json 为准。

## a13 现有项目采用清单

固定 a14 wheel 会保留项目自有模板。实际从 a13 升级的项目已显示 a14，三份 ADR 模板和已有 archive 区域内的模板仍逐字节等于 a13。原升级报告仅列出 AGENTS、指南和协作手册的导航差额，没有点名这些 ADR 模板。此处补充固定版本的人工采用步骤，适用于该 wheel 及其已安装的旧版提示。

1. 保留原槽与工单基点。按[旧项目导航采用步骤](../../../manual/update.md#已有项目采用任务导航)在仓外用固定 a14 槽初始化同选项的参照项目。用项目写者核对每个差异；可保留自有条款，也可以在适用处采用本项目的等效写法。
2. 对照参照内的 `docs/decisions/_template.md`、`docs/decisions/_tech-selection-template.md`、`modules/_node-template/decisions/_template.md`。按需合入“重大决定的核验”，区分采纳、实现和证据，记录反例、顾问意见以及仅准实验或已准施工。区域母模板用于以后新增的区域。对已有区域，由各写者单独核对本区 `decisions/_template.md`；旧版实例不会随母模板更新。已签 ADR 和在途工单沿原批准记录处理。
3. 在 `docs/manual/continuity.md` 同时核对“用日常语言开始”的指向和“在项目中验证架构决定”的完整正文。使用 `docs/manual/how-to.md` 作为操作入口的项目，也核对“按任务找资料与方法”末尾的跨页链接。逐一打开页内、跨页两个链接，确认它们抵达含真实运行、反例与纠偏步骤的同一章节。
4. 在隔离副本只采用旧手册点名的日常语言段后，重新 `update --dry-run` 已不再提示 continuity，目标章节仍缺失。按以上清单补齐，两处链接均有目标，三个母模板及一份区域实例均保留自有条款，已存决定样本字节一致。项目采用差异随各自 Git 记录提交。[逐路径摘要与采用前后观察](../../../handoff/architecture-review/adoption.json)

## 原全量窗口与诊断

Linux 隔离检出 `8de779cd1d24b754a54c325a9055aa5b02e96047` 的首轮全量命令为 `timeout -k 5s 3000s .venv/bin/python toolkit/scripts/run_tests.py`。2558.7 秒，618 通过、1 失败、0 错误、3 跳过，无 pytest 警告，退出 1。失败项 `tests/test_update.py::test_unknown_public_branch_rejected_before_template_stage` 在创建夹具提交时收到 Git 128，隔离 HOME 缺作者身份，还未进入公开分支的写者保护断言。该文件在 a13 产品与本固定产品均为 Git blob `8735fa8498b21c86285e80fe6aa3d6dcf7b13e12`。

保留原工作树和日志，只重跑这个用例。没有 Git 身份时同处失败；只在进程环境提供合成作者和提交者后，1 项通过、无跳过，退出 0。另在带 pytest-testmon 的环境让全量跳过的三个参数实例实际通过。以上各组分别记录，不能把定向通过算作整套零失败。首轮窗口用完时，标签与预发布草稿暂缓。所有者另行授权同一固定产品一次最长 3000 秒的窗口。以下进程级设置用于隔离测试，运行前须在相同环境通过两条身份预检。

```sh
export GIT_AUTHOR_NAME=Fixture GIT_AUTHOR_EMAIL=fixture@example.invalid
export GIT_COMMITTER_NAME=Fixture GIT_COMMITTER_EMAIL=fixture@example.invalid
git var GIT_AUTHOR_IDENT && git var GIT_COMMITTER_IDENT
```

定向首轮 7 通过，Node 修订施工树 23 通过，最终固定产品插件补验 3 通过。三组均无 pytest 警告、失败或跳过。插件环境另提示锁文件有意不同。仓库 `bash scripts/check.sh` 与严格文档检查通过，适配、运行时副本、命令参考及依赖台账一致。安装中 uv 报临时 bin 未进 PATH、跨文件系统回退复制，四种入口均实际完成。见共享包 tests/ 与 host/install-checks.json。

远端 main 的 CI 运行 46141690123 有五个 job、零测试步骤。check-run 140968810289 指向 GitHub 账户付款或支出上限。当前的任务分支推送不触发仓库 CI，独立分支结果只签本地 Linux。macOS、CI 矩阵、Claude、真实业务负载以及长期采用仍未验证。[远端既有 CI 记录](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46141690123)

[可下载的共享证据及四件制品](../../../handoff/architecture-evolution.zip)。ZIP 的 SHA-256 为 `77db58be66771dbd99e84792fc7ad2e062bb03183e313c68e0a9cfc813d7064a`。外层清单覆盖 43 件材料，内层工程旅程与具名升级试验各有独立清单。包含全量 622 个逐例结果及首次失败的定向对照。原始私有宿主日志保存在本机，模型用量、脱敏答卷、评审与程序回执可在离线包复核。

独立分支已收到[含全部制品与验收证据的提交](https://github.com/zhimiyouwu33/workflow-kit/commit/dce6662a7101a6cd11a66b404f702db21fc466fe)。按该提交从 GitHub 取得 ZIP 对象 `250a2cb8065da806a1876b562fd41eda703c7fb4`，重算外层 43 项，且包中四件制品与本地固定制品逐字节相同。该产品 SHA 的远端 check-runs 为 0。首轮交接时 main 为 `4b3dea3f4cf4e4cdd9ade07792c865a040d53029`，当时未建 a14 标签或发布草稿。


## 追加验证与审核范围

2026-11-28，独立测试员在同一干净产品提交和已锁定的 Python 3.13.13 环境中执行一次无参全量。独立 HOME、XDG、Codex 及临时目录中完成身份预检，用原安装缓存和固定 Node 24.16.0，pytest 9.2.0 未安装可选 testmon。预检收集 622 项，pytest 与 Node 的测试筛选环境变量为空。此前准备预检在进入测试运行器前停止，本次只消耗一个追加窗口。三个临时工具路径记录曾带入宿主环境，已在本机清理，公开证据仅含白名单字段。

`timeout -k 5s 3000s .venv/bin/python toolkit/scripts/run_tests.py` 自然退出 0。JUnit 记录 619 通过、0 失败、0 错误、3 跳过，2646.0 秒，pytest 无警告。前后 622 个用例身份相同，仅一个用例由失败变为通过。三个跳过项仍是原插件参数，沿用同一产品另测三项通过的回执。原失败与 Git 身份对照均可直接从[网页审核目录](../../../handoff/architecture-review/INDEX.md)读取。

网页独审已核远端父链、实际源码差异、fitness_tests 指纹和运行门禁、ADR 模板、升级分类，亦独立重现原夹具的无身份失败和进程级身份成功。追加全量、存量采用差额及新的交付核验是本次本地和 GitHub 实测。精简材料放在原 handoff 目录下，供按文件审阅和离线核验。原源码、制品、首次证据包及其历史签收均保留。A01、A13、A15 仍部分；A10 未接回纠偏后的新主线，E08 尚缺真实 Web 前端需求恢复验收。

[精简独审包](../../../handoff/architecture-review/evidence.zip) 共 93,281 字节，SHA-256 为 `eee161ec5f644c458868eeb995a8a68b814187664c0d5f62ea37db181ecf426a`。解包校验清单覆盖 82 件材料。两份完整逐例 XML 也可直接按行读取。

## 远端签收

GitHub 注释标签对象为 `3635f03622a6165e04e5229dddb6a2078ee65919`，解引用到固定产品。预发布草稿 461633894 的 draft、prerelease 均为 true，目标提交一致。独立回下载四件附件，每件的远端摘要、字节数和本地原件分别匹配，回下载的 SHA256SUMS 再验三种包均通过。[标签](https://github.com/zhimiyouwu33/workflow-kit/tree/v0.2.0a14) · [草稿](https://github.com/zhimiyouwu33/workflow-kit/releases/tag/untagged-445df63c43f0e1a7adfd) · [制品与逐文件核验回执](../../../handoff/architecture-review/release.json)

从[固定证据提交](https://github.com/zhimiyouwu33/workflow-kit/commit/9a46965a5f80317efabc525333d872a87f255327)经 GitHub 文件接口完整读取精简 ZIP、两份全量 XML、定向 XML 和旅程 JSON，五件逐字节核对通过。另用按行读取取得追加 JUnit 的头部和第一项用例。该接口验证由本次交付执行，后续独审可在网页自行复查。草稿附件核验时，主线为 a13 接手 `4b3dea3f4cf4e4cdd9ade07792c865a040d53029`。固定 a14 的 Actions run 与 check-run 均为零，远端矩阵待验。
