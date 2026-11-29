# 项目绑定与旧项目导航差额验收

- 状态：有效
- 更新：2026-11-29
- 负责：toolkit

2026-11-29 网页主审核对固定产品、交付、实际源码、证据包及原始 JUnit，裁决 WK-RELEASE-LIFECYCLE-01 整体功能通过，Q1、Q2 关闭。签收对象为产品 `3b2aa22e1960f786500c169321e7918cc53558d4` 和下列 wheel，原交付为 `cb9bc080ff034f6820746d70db6f898162fb2b9b`。所有者授权接回 main，正式 GitHub 发布另行处理。

## 已签收制品

产品提交 `3b2aa22e1960f786500c169321e7918cc53558d4`，树 `62fd9e0cdee17dc1cf7bba049ea6f0eb07000ecb`。制品提交 `a2e2247c0dfcc198469e49efff1846c4f5889edc`。同号候选以固定提交和 wheel 摘要区分，本页列出签收的 0.2.0a16。原验收文件可从[上轮固定交付](https://github.com/zhimiyouwu33/workflow-kit/tree/dcf981a6dd50f13890df1a2e87430b5f4bdb4e4d/docs/handoff/release-lifecycle)回读。

- [固定安装归档](https://github.com/zhimiyouwu33/workflow-kit/blob/a2e2247c0dfcc198469e49efff1846c4f5889edc/docs/handoff/release-lifecycle/scope-release.zip) SHA-256 为 `d1446d840dd26d445100acdb6dd9050767fd11b721843a706578f4fd9ddbec84`。
- wheel `devkit-0.2.0a16-py3-none-any.whl` SHA-256 为 `ca4e1b35c2654a5b6c3b4563a15bb4502cec8ddc3f7196d839ee0d6656979b0b`。
- [本轮实证包](scope-evidence.zip)内含原问题与反例、两项目逐条命令和输出、恢复前后文件摘要、独审记录、安装回读和测试 JUnit。摘要见本页末尾。

下载固定归档到新目录，按以下命令安装到独立槽。把 project 和 kit 分别设为实际项目及含本次签收登记的 Kit main 完整 Git 检出路径。

```bash
printf '%s  scope-release.zip\n' d1446d840dd26d445100acdb6dd9050767fd11b721843a706578f4fd9ddbec84 | sha256sum -c - &&
  unzip scope-release.zip -d a16-files &&
  (cd a16-files && sha256sum -c SHA256SUMS) &&
  uv venv a16-slot &&
  uv pip install --python a16-slot/bin/python a16-files/devkit-0.2.0a16-py3-none-any.whl
a16-slot/bin/devkit update --discover --root "$project" --repository "$kit" --json
```

## Q1　共享更新与项目实际采用

**复现。** 两个隔离项目在同一 HOME 与 XDG_CONFIG_HOME，原项目入口分别绑定已签收 a15 和原审 a16 的独立 wheel 与槽。先用真实共享 CLI 在隔离的共享工具安装中应用 fixed a16，再用 `update --channel candidate --wheel ... --repository ... --yes` 采用签收 a15。原审 a16 的项目启动器和独立控制槽给出的项目建议随共享策略一起改变，两项目整树和绑定记录均保持原样。原 a15 的 `doctor` 输出固定入口与摘要，旧启动器不支持 `update --discover`。隔离宿主缺少部分 doctor 检查项，其非零退出及诊断保存在包内。

**修正与实测。** 在原两项目旁各建一个最终候选启动器，保留原入口，并另装独立控制槽。两个项目 × 两种入口 × 两种共享策略共八次成功查询。原入口仍可读回各自身份。共享策略切换前后，两项目整树、模板清单、原启动器及新增启动器的逐字节比较全等。所有发现查询均为只读。见 `pair/reproduction.json`、`pair/successor-verification.json`、`pair/commands.json` 及 `pair/logs/`。

- `preference.scope` 和 `shared_cli_recommendation.scope` 均为 `shared_cli`，策略来源是用户配置。共享建议随本次共享更新变化。
- 经校验的最终项目启动器报告本次入口、槽、版本及 wheel 摘要。控制槽单凭 `--root` 查询时报告启动器未知，可用原启动器的 `doctor` 另行取证。同一项目可同时保留不同的固定启动器。
- 项目模板版本、采用来源及待采用文件取自 manifest。两项目的模板分别为 a15、a16。旧清单没有来源时保留未知。项目自动跟踪策略没有登记，两项目均报告未知。没有新增项目配置。项目建议只由项目查询入口及绑定证据决定。用户配置故意写坏时，两个入口都将共享策略标为未知，各自项目绑定结论保持正确，见 `pair/malformed-shared.json`。

**反例。** 首轮修正 `8656f3b8` 的原生启动器对现有非 Git 路径输出堆栈。独审退回后，最终启动器沿用普通 update 的解析和错误处理。在两项目各用启动器和控制槽查询非 Git 目录，四次均退出 1、给出中文 Git 诊断。零次误报成功。见 `review/` 及 `pair/preceding-invalid-repository.json`。

## Q2　旧项目查询导航的正常升级路径

从真实 a14 安装创建项目，在两份自有文件写入项目约定。最终槽的 `upgrade --dry-run` 分别列出 `AGENTS.md` 和 `docs/agents/guide.md` 缺少的“版本发现：是不是最新”段落。确认应用后，模板从 a14 升为 a16，两份自有文件逐字节保持原样。再次预览文件动作为零，仍提示两处待人工采用。

从候选槽在仓外新建同选项参照，按[更新手册](../../manual/update.md)手工合入。先采用 AGENTS.md 的版本段，复查只提示 guide.md；后采用指南版本段，复查两条版本提示均消失。原有项目约定仍在，其他章节的独立提示由项目写者处理。模板恢复先预览再按回执应用，完整项目文件摘要回到原 a14；第二次应用后再演练人工采用。见 `navigation/exercise.py`、`navigation/calls.json` 和 `navigation/result.json`。

**升级后首次答卷。** 在已逐段采用导航的项目副本中登记实际 Kit 检出与独立启动器的位置。全新 Codex 会话只收到“我们项目现在用的 Kit 是最新版吗？有哪些可以选？先看看。” 首次自行调用项目启动器查询，识别项目 CLI 与模板为 a16、签收候选为 a15、共享 fixed a14 和项目跟踪策略未知，并注明远端未核实和宿主 doctor 的限制。只读断网环境、首答与调用记录见 `cold/`。

原样 a14 的两次冷会话保留在原证据包的 `cold/`。同一问题的一次首答找到 a15，另一次只读旧手册后止于远端未知。原网页主审已经审阅的 681 项及可选、定向报告归属于旧产品。[原始冷会话与原矩阵](https://github.com/zhimiyouwu33/workflow-kit/blob/dcf981a6dd50f13890df1a2e87430b5f4bdb4e4d/docs/handoff/release-lifecycle/evidence.zip)

## 最终门禁与发布余项

Linux 固定产品定向 30 项全部通过。默认锁环境全量 682 项，679 通过、3 项可选插件跳过、0 失败、0 错误，退出 0，用时 42 分 17 秒。在独立的 pytest-testmon 插件环境复跑这三项，3 项均通过，退出 0；该附加环境按预期提示与默认锁文件有差异。wheel、固定 Git 提交安装、单文件 pyz 分别初始化项目并通过严格文档及生成物检查。从远端制品提交重新下载归档，逐字节比对四件文件，安装读回的 wheel，实际发现仍已签收的 a15。首次以包含 `../` 的槽路径安装，uv 生成的解释器路径未通过槽校验，来源显示未知。改用规范绝对路径重装后，查询验证了 wheel 全摘要。Linux 的 Python 3.12 和 3.14 还分别从读回 wheel 建槽、绑定并成功查询实际制品身份。独审逐一比对 wheel 的 428 个产品文件与最终树。原审条件、回归和当前矩阵见包中对应的 JUnit 和 `review/`。

a15 仍已签收并接回 main。2026-11-29 GitHub 连接器读得 main 为 `36a7da46c46e095aabf1eff69b342fdb2bfb6093`。a15 产品 `f983de6a878170c3567a948bd0716c7cca058242` 的 Actions 运行记录为 0；tag 与按标签查询的 Release 都返回 404；本机 `gh api user` 退出 1、HTTP 401。既有条件发布授权及签收 wheel 继续有效。发布执行者须恢复私库认证并取得原固定产品通过的远端 CI，再使用原制品履行授权。[a15 发布回执](../upstream-assets/publication.md)

a16 的正式 GitHub 发布仍需有效的发布与附件权限、通过的固定产品远端 CI 和 a16 专项发布授权。接回与正式发布的登记见[版本事实](../versions.json)。

实证包 SHA-256 为 `0c46eb422a4fac592fe7b3bc178e88d62a44ce102754bcf52ebf604fa8ff0c3b`。解压后从 `run-index.json` 定位逐项记录。
