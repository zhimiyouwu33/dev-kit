# a16 候选交付

- 状态：有效
- 更新：2026-11-28
- 负责：toolkit

WK-RELEASE-LIFECYCLE-01 的 a16 已固定待审。[安装归档](kit-release.zip) 包含 wheel、源码包、单文件程序和 SHA256SUMS，归档 SHA-256 为 `dc6c1210eecd5e176c30f559c5fb3c2e43c7905edc350d3a3c1d7dd6b485d9b1`。产品提交为 `c6f2f0bb1c0fa814f3e1c156ce6e346ea9588a0e`，Git 树为 `c2b1dd300f82f948c144f489b12b468d269c9d61`。最新已签收候选及实际发布须查[版本登记](../versions.json)。

下载归档并核对以上摘要，解压到新的本地目录，在该目录运行 `sha256sum -c SHA256SUMS`。按[更新与回退手册](../../manual/update.md)创建独立槽，在项目目录运行 `devkit update --discover --root . --repository /绝对路径/可信Kit检出`。
