# 全局方案准备候选

产品版本为 0.2.0a19，固定产品 `b3e52b0ba5e9c8380fb5fefae137ebfe96b22b7b`，产品树 `06c79d440c661f91effa6244b9517de7d38a80d8`。本目录保留一次构建的原制品，受独立审核约束的设计准备能力已由总审签收。[逐项验收与发布阻断](acceptance.md)。

| 路径 | 一句话 | 何时读 | 状态 | 更新 |
|---|---|---|---|---|
| acceptance.md | 程序、真实设计、退修与发布裁决 | 评估能否采用时 | 有效 | 2026-11-30 |
| stages.zip | 正式 S0–S3 原件、16 个提交与可复跑路程 | 检查真实退修与负责人逐步批准时 | 有效 | 2026-11-30 |
| evidence.zip | 原始题目、匿名作答、阶段记录、程序和平台证据 | 独立复验时 | 有效 | 2026-11-30 |
| kit-release.zip | wheel、源码包、单文件程序及 SHA256SUMS | 在隔离环境复核候选时 | 有效 | 2026-11-30 |

该包可在独立槽用于核验与候选试用。解压到空目录后运行 `sha256sum -c SHA256SUMS`，核对 wheel 的 SHA-256 为 `09f25513fc12736403fb6ec742b654d39c77c64dcbdb854bfb03e3e28dcaba5d`。真实业务项目是否采用由各项目负责人决定。

## 隔离安装与恢复

已有权限的 Kit 检出若缺交付提交，可以先获取专项分支。下面从该 commit 取出当时构建的原包，在 Linux 临时目录验证每个制品，再用专用解释器运行。演练结束可以关闭当前终端，原项目仍可使用先前的 launcher。

```sh
(git cat-file -e '8dff93aefcfc216c61c807a680d024ec7f4f8358^{commit}' || git fetch origin refs/pull/5/head) &&
install_root=$(mktemp -d) &&
git show 8dff93aefcfc216c61c807a680d024ec7f4f8358:docs/handoff/design-readiness/kit-release.zip > "$install_root/kit-release.zip" &&
(cd "$install_root" &&
  printf '%s  %s\n' 6c4f8a9ebe5d7083d1d9fee37dea62d6a18e518e95941587d96c090c686628b4 kit-release.zip | sha256sum -c - &&
  python3 -m zipfile -e kit-release.zip artifacts &&
  cd artifacts && sha256sum -c SHA256SUMS) &&
uv venv --python '>=3.12' "$install_root/slot" &&
uv pip install --no-index --python "$install_root/slot/bin/python" "$install_root/artifacts/devkit-0.2.0a19-py3-none-any.whl" &&
"$install_root/slot/bin/devkit" --version &&
"$install_root/slot/bin/devkit" design readiness --help
```

已有业务项目如决定采用，按[统一更新](../../manual/update.md)预览模板差额，保留专用绑定和旧槽。回退 CLI 或模板时使用原工作树的 launcher 与更新回执。项目若已提交正式 S0，审核记录仍在 Git 历史；删除当前阶段文件不会解除历史上的准备要求。在途票继续使用自己的固定依据。
