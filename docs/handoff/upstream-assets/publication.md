# a15 发布回执

- 更新：2026-11-28
- 负责：Kit 总包

网页主审已签收 WK-UPSTREAM-01，Q1–Q3 关闭。签收交付 `b72d31c72e527c41ca0831c8f77599bac56ad569` 通过 [PR #4](https://github.com/zhimiyouwu33/workflow-kit/pull/4) 接回 main，集成提交 `1df163aabbe8ff0c7c4ff35d080e49c915946b8c` 和交付提交的树同为 `71b9ca5b3484ce2f59e04dd53d4d74db9d44809d`。受测产品 `f983de6a878170c3567a948bd0716c7cca058242` 到集成提交只有交付文档和证据变化。a14 注释标签对象 `3635f03622a6165e04e5229dddb6a2078ee65919` 仍指向 `8de779cd1d24b754a54c325a9055aa5b02e96047`。

## 已核验的程序

GitHub Release 附件发布前，可从[固定制品包](https://github.com/zhimiyouwu33/workflow-kit/blob/b72d31c72e527c41ca0831c8f77599bac56ad569/docs/handoff/upstream-assets/index-review/kit-release.zip)取得已签收的四个文件。下载和解压到独立目录，核对下列摘要再安装。相同版本号的早期 a15 安装包可通过这些摘要识别。

```text
ba301a57ffc54068c45df21368e128f3e815be410eb81334fe9e0c38304f83ed  devkit-0.2.0a15-py3-none-any.whl
9d4eca28f7a5fb63569105677aa855187927c5a5624e536164c89d7974242d17  devkit-0.2.0a15.tar.gz
75fe928dd05a01dafbcf1d9254058459e1663e0b069118a74001c4161d634f94  devkit.pyz
3590bab35ad2e56de407010cfba9caf3a4a06d28e7187a789463ab0e790b746f  SHA256SUMS
```

```sh
sha256sum -c SHA256SUMS
uv venv --python 3.13 ./kit-a15
uv pip install --no-index --python ./kit-a15/bin/python ./devkit-0.2.0a15-py3-none-any.whl
./kit-a15/bin/devkit --version
```

在现有项目先用该槽的 devkit 执行 `upgrade --root 项目路径 --dry-run`。核对在途票、项目私有改动和恢复回执后，由获准写者执行 `upgrade --root 项目路径 --apply`。使用固定槽启动器的项目按[升级手册](../../manual/update.md)绑定新 wheel 摘要。在途工作树继续使用原绑定。

此次从签收提交重新下载 Kit ZIP 并逐件核验，wheel、固定 Git、单文件与 sdist 的隔离安装或运行、项目初始化与自检均通过。复用同树 Linux 的 655 通过、3 跳过和补测 3 通过的 JUnit。GitHub PR 的五个检查作业均以 0 个步骤结束，未产生远端矩阵结果。[主审证据](index-review/INDEX.md) · [GitHub 检查](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46225177805)

同版本隔离升级已实测，旧 wheel 创建的项目在新槽首次预览列出 4 个托管文件，应用后文档及适配器检查通过，再次预览为 0 项。项目自有指南保留原文，具体操作见[升级手册](../../manual/update.md#从修补前的-a15-更新)。

远端 a15 注释标签、GitHub 预发布及 Release 附件回下载仍待完成。本机 GitHub CLI 返回 HTTP 401，当前连接的 GitHub 应用支持合并和提交，尚无发布附件入口。

## 单独移交 NautilusTrader

以下是独立资产。按[移交手册](https://github.com/zhimiyouwu33/workflow-kit/blob/b72d31c72e527c41ca0831c8f77599bac56ad569/docs/handoff/upstream-assets/read-first.md)核准摘要，先接入根，再接后继；按[持续维护手册](../../manual/upstream.md)查询或同步后继。此次已从固定提交重新下载两包并核对 SHA-256。

- [NT 首版](https://github.com/zhimiyouwu33/workflow-kit/blob/b72d31c72e527c41ca0831c8f77599bac56ad569/docs/handoff/upstream-assets/nautilus-trader.zip)　`a10a93bb3a049be96772542334dd6920944ade08bf135d4739cfcc72391ae49c`
- [NT 后继](https://github.com/zhimiyouwu33/workflow-kit/blob/b72d31c72e527c41ca0831c8f77599bac56ad569/docs/handoff/upstream-assets/nautilus-successor.zip)　`214075a4f02f0f49b8ec11de40033e45ed9b6c6ed8b6f0ae92f1ec08537e788f`

代表工程的验证覆盖本机隔离环境。JBL、NLY 的生产采用由各项目另行签收。
