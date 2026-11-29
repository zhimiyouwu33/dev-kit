# a16 签收交付

- 状态：有效
- 更新：2026-11-29
- 负责：toolkit

WK-RELEASE-LIFECYCLE-01 已整体签收并接回 main，Q1、Q2 已关闭。签收产品为 `3b2aa22e1960f786500c169321e7918cc53558d4`。请从[主审差额回执与安装方法](scope.md)取得签收制品；[修订制品](scope-release.zip)和[实证包](scope-evidence.zip)与下文原验收分开保存。

以下为原产品 8a49d945 提审时的历史记录，供追溯当时的安装命令、版本发现和逐项验收。

## 原产品 8a49d945 的验收记录

WK-RELEASE-LIFECYCLE-01 的 a16 曾固定待审。[当时的安装归档](kit-release.zip) 包含 wheel、源码包、单文件程序和 SHA256SUMS，归档 SHA-256 为 `24248c1baa412a48f20ba3fbdb07b706968e29a1e3245dbe60cb4633ff6c52ea`。产品提交为 `8a49d945cc61e9991c1210adae26ba82246892af`，Git 树为 `f7b96d11768ffe81d1174f614f03888e814056fe`。最新已签收候选及实际发布须查[版本登记](../versions.json)。

下载归档并核对以上摘要，解压到新的本地目录，在该目录运行 `sha256sum -c SHA256SUMS`。按[更新与回退手册](../../manual/update.md)创建独立槽，在项目目录运行 `devkit update --discover --root . --repository /绝对路径/可信Kit检出`。

## 使用与发布现场

制品提交为 `96974162434d51ec41ebf12b652997ffc422bb81`。wheel 的 SHA-256 为 `3eba511f0eb2e5b128538a388ce395435bc7dff9439df5915a73e3d7287d4486`。远端对象下载后，四件与独立构建目录逐字节相同；重新安装所得的查询程序识别了已固定 a14 的项目和已签收 a15。现有项目可在原槽继续工作，以独立控制槽只读查询。

```bash
# 先在已下载的 kit-release.zip 所在目录运行。槽和解压目录应当是新目录。
printf '%s  kit-release.zip\n' 24248c1baa412a48f20ba3fbdb07b706968e29a1e3245dbe60cb4633ff6c52ea | sha256sum -c - &&
  unzip kit-release.zip -d a16-files &&
  (cd a16-files && sha256sum -c SHA256SUMS) &&
  uv venv a16-slot &&
  uv pip install --python a16-slot/bin/python a16-files/devkit-0.2.0a16-py3-none-any.whl
a16-slot/bin/devkit update --discover --root /绝对路径/项目 --repository /绝对路径/本次审核检出
```

审核检出需要完整 Git 历史。获准访问私库的用户可用 `git clone --branch change/toolkit/wk-a16 https://github.com/zhimiyouwu33/workflow-kit.git`。线上查询用 `devkit update --discover --root .`；生效的 main 尚未带入本分支登记时，请用上面的固定检出核验候选。安装策略的选择、迁移、分槽应用及分别恢复见[用户操作](../../manual/update.md)。接回和发布须按[维护流程](../../manual/release.md)。

2026-11-28（太平洋时间）GitHub 连接器读取到九条 Release，已公开的最高稳定版为 0.1.0，预发行版为 0.2.0a11。a9、a12、a14 均为草稿。真实 main 为 `36a7da46c46e095aabf1eff69b342fdb2bfb6093`，源码版本为 0.2.0a15。旧实验分支 feat/wk-design-01 实际指向 `5640e43`，源码版本为 0.2.0a7。a15 无远端标签，固定产品提交的 Actions 查询返回零次运行。签收 wheel 与原归档保持可取。[a15 原发布回执](../upstream-assets/publication.md)

本机 `gh api user` 返回 HTTP 401，私库 Release 列表在该身份下返回 404。连接器查得该 GitHub 账户在库内为 admin；当前本机 gh 凭据未能认证。连接器可读取发布事实及写入审核分支。发布执行者须恢复对私库的 Release 和附件写权，核对固定产品实际通过原 CI 门禁，再使用已授权的 a15 标签、原制品和预发行说明。a16 等待网页主审、获准接回及其自身的发布授权。

本轮所有者授权将固定源码、制品和证据推入 `change/toolkit/wk-a16`。a15 授权针对 `v0.2.0a15` 指向 `f983de6a878170c3567a948bd0716c7cca058242`，在恢复权限并通过原门禁后，用已签收制品创建 GitHub 预发行并回下载。后继版本接回、打标签、发布按各自阶段另行裁决。

原案中的“零差额”来自 a14 的 `upgrade --dry-run` 比较本机内置模板。“已发布预发行 a11”与实际 Release 列表相符。旧更新程序只解析当前策略目标，缺少跨策略的签收候选查询；a15 本身另有发布门禁和认证阻断。旧 Agent 从这些局部结果推断“a14 是最新候选”，这一步缺少签收依据。原业务项目未识别，复现和迁移均在隔离项目完成。

## 逐项验收

网页审核者可直接读[逐项运行回执](verification.json)，其中给出固定身份、制品校验清单、测试计数、独立审核原答、三类新宿主首答及实际调用。原始 JUnit 和全部证据保存在 ZIP 中。

原始命令、输出、退出值、JUnit、首次答卷和失效候选见[证据包](evidence.zip)。带“隔离”的场景使用真实 Kit 程序及独立项目。涉及远端写入的演练使用本地 Git 和模拟 GitHub 发布响应。

| 编号 | 结果 | 运行事实与证据包内入口 |
|---|---|---|
| A01 | 隔离复现 | 原业务会话未定位。以签收 a14 运行 `upgrade --dry-run`，报告 a14 到 a14、零动作；新控制槽在同一旧项目找到 a15。模板比较、历史实验分支和 Release 列表各自覆盖不同范围。见 `baseline/`。 |
| A02 | 通过 | 查询分别报告执行槽、PATH、模板、策略、已验候选、main 和两类 Release。隔离在线用例逐项核对；真实 GitHub Release、main 与本地输出分别取证。见 `discovery/`、`github/`。 |
| A03 | 通过 | 固定 a14 的查询可见 a15。测试逐字节核对项目清单、策略、索引；真实 a16 绑定启动器只读查询成功。见 `discovery/`、`cold/`。 |
| A04 | 通过 | 在隔离 uv 工具槽装入 a14，保存旧 experimental；发现与迁移预览保留原配置，确认后才写 candidate。保留显式实验分支入口。见 `migration/`。 |
| A05 | 通过 | 独立 Git 标签、草稿、已验未发布、缺附件、第五件附件及 wheel 不可下载分别检查。缺附件的发布不能用于升级，独立签收依据仍能核验。见 `tests/`、`review/`。 |
| A06 | 通过 | 真实 gh 查询私库返回 404，三个目标均报未知。模拟断网、登记冲突及仅有历史观察分别返回未知、冲突或陈旧。见 `github/github-cli-discovery.txt`、`tests/discovery.xml`。 |
| A07 | 通过 | 两个同号 a15 wheel 分别核对；替换下载字节、历史附件或清单的反例拒绝采用。8 项独审使用原 a15 归档。见 `adoption/`、`review/`。 |
| A08 | 通过 | 从固定 GitHub 提交下载整个 a16 归档，核对四件，装入全新槽并发现 a14 项目的已签收目标。wheel、Git、pyz 及 sdist 独立安装均通过。见 `install/`。 |
| A09 | 通过 | 签收 a14 项目对 a15 预览、应用、复跑零差额、模板回退；独立 CLI 迁移另测原槽恢复。见 `journey/`、`migration/`。 |
| A10 | 通过 | 已派发工单的工作树拒绝越区升级。原派发基点、写者 scribe、旧 CLI 槽和分支保留，恢复后原写者实际提交。见 `journey/observations.json`。 |
| A11 | 通过 | 两个隔离项目从 a14 与修补前 a15 各自发现和采用签收 wheel；逐文件摘要确认另一项目保持原样。见 `pair/`。 |
| A12 | 隔离通过 | 本地 Git 固定候选及模拟批准、接回前发布受阻、接回后的产品差异检查、原件导出通过。实际工作流发布段在模拟 GitHub 上完成草稿及全部附件回读；权限拒绝与重复发布均受阻。最后用独立安装的 CLI 策略回读同一次模拟发布，选中原签收 wheel。见 `lifecycle/`、`rehearse/`。 |
| A13 | 外部阻断 | a15 有明确的条件授权。实际 API 回读未找到远端标签和通过的产品矩阵，发布身份 401。见 `github/remote-observation.json`。 |
| A14 | 通过 | README、快速开始、更新、发布手册、Agent 导航、版本登记、变更记录及生成参考已衔接。文档与代码风格、命令参考、适配和副本检查通过。见 `tests/check.txt`。 |
| A15 | a16 新项目及已采用导航的 a14 通过；原样 a14 首答不稳定 | 相同普通问题，原样旧项目一次找到 a15，另一次止于旧手册和远端未知。只在隔离项目采用供应方 AGENTS 版本查询段并登记可读检出的位置，保持 CLI、模板和 fixed 策略在 a14；新会话首次自行调用 a16 只读入口，准确列出 a15 和发布状态。由 a16 wheel 初始化的新项目首次答卷正确区分在用 a16、已验 a15 与历史发布。题面未给命令、技能或答案。见 `cold/`。 |
| A16 | 冷会话通过 | 全新维护者首次答卷核对当前固定提交和分支谱系、识别审核推送授权；实际发布校验器因 a16 为 pending 拒绝，答卷列出网页签收、接回、CI 和本版本发布授权。上一轮独立首答还核对了 a15 的发布余项。见 `cold/maintainer/`。 |
| A17 | 通过 | 全量中 38 项业务验收、工单及 release.lock/回退用例通过。领域拆分、派发和接回使用原有程序。逐例结果见 `tests/full.xml`，实际写者接续见 `journey/`。 |
| A18 | Linux 核验；远端矩阵待验 | 固定本地源码 `95700117ee2fb33d5be99f74773674e188a56c17` 与 GitHub 产品源码的根树相同。构建、实际安装、逐文件核验、独审与回归见 `tests/`、`install/`、`review/`。Linux 上另以 3.12、3.14 安装 wheel 并发现 a15；GitHub 的 Ubuntu/macOS 3.12、3.14 矩阵及网页签收另列。 |

普通宿主使用 Codex CLI 0.172.0、gpt-6.2-sol medium，分别从使用方项目及 Kit 维护仓启动。测试机显式登记本机可信检出的位置，查询环境只读、无远端登录；首次答卷、实际调用与退出状态均归档。仓库实现独审使用 gpt-6.2-astra high，独立全量测试使用 gpt-6-luna high。宿主未单列服务档位。

### 固定源码复验

从拥有完整历史的审核分支检出目录运行以下命令。填入未使用的工作树目录，制品目录使用前面已校验并解压的 a16 归档。完整 JUnit 在命令输出所指目录。

```bash
product=8a49d945cc61e9991c1210adae26ba82246892af
checkout=/绝对路径/a16-verify
artifacts=/绝对路径/已解压的a16
git worktree add --detach "$checkout" "$product" &&
  cd "$checkout" &&
  uv sync --frozen --python 3.13 &&
  PATH="$PWD/.venv/bin:$PATH" .venv/bin/python toolkit/scripts/run_tests.py &&
  bash scripts/check.sh &&
  bash scripts/check-release.sh "$artifacts" "git+file://$PWD@$product" 0.2.0a16
```

Linux x86_64、Python 3.13.13 的无筛选全量共 681 项，678 通过，3 项因可选插件跳过，失败和错误均为零，退出码 0。独立安装 pytest-testmon 2.4.1 后，同三项全部通过；该附加环境由此与默认锁文件不同。证据包 SHA-256 为 `2a3a39620a34188f3d15b7976b2f4737f869c8bec5a050d60a900647e0e20911`。

## 被替代的候选

首个 GitHub 产品 `4da1a9ebfb6a2e40b2a3bde8e78b3d7375cb31c3` 对应 wheel `3525b602e525432f47c6481bf573ebd803541aa24740dbfc33c9eb11352ed012`。独审发现接回前采用、发布附件和历史身份的缺口，此轮全量在修订后终止。复审源码 `5716825802e12a253f427404dd166aa69a3fd71a` 对第五件附件及历史 pyz 检查仍有缺口。后续本地 `212e1bd2` 对仅登记 SHA256SUMS 的历史发布仍允许修改 wheel 的 ZIP 注释。最终产品已通过该反例及相应正例；早期 wheel 仅供复核。

上一轮制品的独立全量为 675 通过、3 失败、3 跳过，退出 1。两个 Python 文件超过 250 行，两种语言的 AGENTS 模板少了基模板的版本查询段。该轮 [GitHub 固定归档](https://github.com/zhimiyouwu33/workflow-kit/blob/cdb6b72e0af23d45bce3b9a25e86b35108679874/docs/handoff/release-lifecycle/kit-release.zip) 保留原 wheel `e66324166bf911970e1930736fd947d095424cc7c7327c008546fe4b0051cb57`。后继按职责拆分模块并同步语言模板。独审核对 21 个生产定义、25 个测试与夹具定义的 AST 完整，原三项失败及历史制品的 8 项独审复验通过。见 `rejected/contracts/`、`review/`。

## 原提审记录

原候选提交网页主审时使用以下任务。

> 请独立审核 WK-RELEASE-LIFECYCLE-01。先从本页所在的固定交付提交核对源码树、版本登记、四件制品和证据包。用 A01–A18 逐项判断，特别核对真实发布和隔离演练、冷会话首答、旧项目写者与同版本不同制品。请指出阻断或给出对固定源码及 wheel SHA-256 的签收意见。a15 的既有签收与发布授权见原回执和本轮施工单。

最终签收与接回以[版本登记](../versions.json)为准，a16 的正式发布仍需专项授权和通过的远端矩阵。
