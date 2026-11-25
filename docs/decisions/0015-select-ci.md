# 0015. 选型：持续集成

- 状态：已采纳
- 日期：2026-11-24
- 调研日期：2026-11-24（检索与实测由 `researcher` 完成，总包审定）
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-24 确认
- 影响节点：本项目根

## 结论

选 GitHub Actions（成品服务，托管已定为 GitHub 私有仓库），用 `astral-sh/setup-uv` 配合 ADR 0012；矩阵为 Linux 与 macOS × Python 3.12 与 3.14，格式与静态检查只在 Linux 跑。

## 候选对比

| 维度 | setup-uv | setup-python |
|---|---|---|
| 最新发布 | v10.4.0，2026-11-20 | v7.1.0，2026-10-22 |
| 与 ADR 0012 配合 | 直接装 uv 并按需装 Python | 只装 Python，uv 另装 |
| 来源 | https://github.com/astral-sh/setup-uv | https://github.com/actions/setup-python |

## 费用

私有仓库按美元额度计费：Linux 2 核 0.006 美元每分钟，macOS 0.062 美元每分钟，约 10 倍（按官方单价推算，官方页面无「倍率」字样）。来源：https://docs.github.com/en/billing/managing-billing-for-your-products/managing-billing-for-github-actions/about-billing-for-github-actions

## 为什么不选其他

托管已定为 GitHub；其他 CI 需要额外账号与凭据。

## 隔离与替换

工作流只调用 `devkit` 命令与 `uv`，不写业务逻辑；换 CI 只重写 `.github/workflows/`。

## 风险

macOS 分钟贵：macOS 只跑测试，不跑格式检查；动作按完整 commit SHA 固定版本。
