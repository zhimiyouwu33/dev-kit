# 入口施工与验收

- 状态：有效
- 更新：2026-11-29
- 负责：Kit 总包

基点为本地及远端 main 的 1947b7fcf62193c9b0748e8d585159a7823c88af，施工在 wk-a17。对外入口在 commands，选择逻辑属于 core，复用 project_program、checkout_lock、派发 Git 引用和 upgrade_worker。已有包较宽，增加同层选择模块可把账户写入与固定 launcher 分开，无须搬迁模块或引入依赖。

以实际 wheel 验收两个项目和关联工作树。检查普通新 shell、切换目录、rtk proxy、版本、asset、doctor、局部升级成功与失败、原回执回退、固定任务和新会话。先跑定向，独审后在固定产品跑必要回归。用户手册、Agent 规则和项目模板随本票维护。

## 定向实证

在隔离账户目录核验签收的 a15、a16 wheel 摘要，并构建安装本票 wheel。两个独立项目分别选 a16 和 a15。通过日常入口派发 T2 到 Git 工作树，随后将主工作树升至 a17。新终端、rtk、asset、doctor 的程序身份、失效 launcher、旧槽保留与原升级回执恢复都已演练。原生 Codex 0.172.0 的新 exec 会话连接本机确定性 Responses 测试服务，其实际终端在两个目录执行同一条 rtk 命令，依次返回 a16、a15。

独审指出派发身份、子进程 PATH 和账户配置路径存在错选风险。修订后日常命令保留中性 PATH，统一更新核对共享 uv，登记跟随实际日常入口，派发校验分支和票据。选择过程拒绝在旧槽或原 launcher 上覆盖不同程序。带不存在目标目录的版本查询沿用 a16 的结构化未知状态。

## 首个冻结产品的回归差额

首个产品 `2d18535e470ef5b717f25aad14e089f8a4da0b7a` 的定向旅程、31 项子命令帮助对照、安装和独立评审通过。一次默认全量收集 683 项，677 通过、3 失败、3 跳过，退出 1。两份语言模板缺少项目级 Agent 入口规则，另有两个 Python 文件超过既有 250 行限制。此产品不作采用依据。

修补在相同写域同步 Python、Node 覆盖层，把账户入口配置与逐次执行路由分到同层的 entry_registry 和 daily_entry。固定 launcher 和原子登记沿用原接口。复验包含文件大小、覆盖层、安装旅程及冻结产品回归。

## 后继固定产品与复验

产品提交 `af5f7aa66631390bc73a1208875ef36bb9827c63`，Git 树 `8211a4815bfa248cee98a5067ad1bc8d8dc2c3a1`。独立评审复核了模块迁移、旧入口及语言覆盖层。最后的 15 个定向用例全部通过，0 跳过，其中包含首轮失败项和真实签收 wheel 的升级、派发与回退。

[四件制品](../../../handoff/project-entry.zip) 的 ZIP SHA-256 为 `1e05f1ea7714c9eaca31b5a797332cac8f4cdfc075c758fe6f771a4f5d2ca590`。解压后先运行 `sha256sum -c SHA256SUMS`。wheel SHA-256 为 `1fe090d467b7ad05d8253bb32bdb87ae16481c5713c9f756a3ac25c68632e992`，与后继定向旅程所装 wheel 逐字节一致。[首次配置、逐项目切换及回退](../../../manual/update.md#工作树日常入口a17)。

独立干净检出执行 `bash scripts/check.sh` 退出 0，严格文档检查 0 错 0 警。构建一套四件制品，`scripts/check-release.sh` 从 wheel、固定 Git SHA 与 pyz 分别完成初始化、严格文档和适配器检查。uv 提示隔离安装目录未加入账户 PATH。a16 登记身份检查通过。

原生 Codex 0.172.0 两次新会话以相同中性 PATH 启动。实际 shell 在 A、B 中执行同一条 rtk 命令，分别得到升级前 a16 / a15、升级后 a17 / a15。试验用本地确定性响应，无在线模型调用。真实 NLY、JBL、账户共享槽采用及远端平台矩阵待验证。

Codex 主会话及只读 reviewer 的当前回合记录为 gpt-6.2-astra / high，两次独立 testagent 为 gpt-6-luna / high，服务档位字段未记录。

后继产品在 Linux 独立干净检出执行 `python3 toolkit/scripts/run_tests.py`，45 分 06 秒，退出 0。683 项中 680 通过、3 跳过、0 失败、0 错误、0 警告。3 个跳过项在 pytest-testmon 2.4.1 独立环境全部通过，退出 0，附加环境按预期提示与默认锁不同。日常入口和原槽的 31 个子命令帮助输出及退出码逐项一致。隔离账户的 doctor 退出 0，12 项通过、0 项失败，两项警告分别是 Codex hooks 信任未登记和缺少可选 mmdc。

[原始报告与实装回读](../../../handoff/project-entry-evidence.zip) 包含首轮失败、后继定向、全量与可选 JUnit，以及实际终端、安装、doctor 和 31 条命令对照结果。本地产品可交主审并隔离试装。业务采用须分别取得项目写者与账户入口所有者授权。
