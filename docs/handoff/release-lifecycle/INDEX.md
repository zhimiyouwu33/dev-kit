# a16 候选交付

- 状态：有效
- 更新：2026-11-28
- 负责：toolkit

WK-RELEASE-LIFECYCLE-01 的 a16 已固定待审。[安装归档](kit-release.zip) 包含 wheel、源码包、单文件程序和 SHA256SUMS，归档 SHA-256 为 `24248c1baa412a48f20ba3fbdb07b706968e29a1e3245dbe60cb4633ff6c52ea`。产品提交为 `8a49d945cc61e9991c1210adae26ba82246892af`，Git 树为 `f7b96d11768ffe81d1174f614f03888e814056fe`。最新已签收候选及实际发布须查[版本登记](../versions.json)。

下载归档并核对以上摘要，解压到新的本地目录，在该目录运行 `sha256sum -c SHA256SUMS`。按[更新与回退手册](../../manual/update.md)创建独立槽，在项目目录运行 `devkit update --discover --root . --repository /绝对路径/可信Kit检出`。

本次 wheel SHA-256 为 `3eba511f0eb2e5b128538a388ce395435bc7dff9439df5915a73e3d7287d4486`。前一同版本产品 `c6f2f0b` 全量有三项契约失败，旧 wheel `e6632416` 已被替代。

在途验证包含独立 Linux 全量、实际安装、冷会话以及 GitHub 发布条件回读。登记中的 a15 已签收，a16 等待网页主审。详见[任务单](../../requirements/changes/release-lifecycle/tasks.md)。
