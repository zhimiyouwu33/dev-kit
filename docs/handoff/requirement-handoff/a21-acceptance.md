# Workflow Kit 0.2.0a21 签收与接回

- 状态：有效
- 更新：2026-11-30
- 负责：Kit 总包

本版签收多来源需求研判、S2 功能树、S3 领域归属、S4 区域规格及现有施工门禁。常规版本号让 a19 等已有项目能从同一份候选登记找到本版、验证 wheel 并决定是否采用。[候选登记](../versions.json) 中的 `integrated` 记录实际 GitHub 主线接回点。

## 取得和采用

[程序制品](a21-packages.zip) 含 wheel、源码包、单文件程序和校验清单。固定产品为 [963edabad7f5b8aea9eae7edf54b8cd8c97bc525](https://github.com/zhimiyouwu33/workflow-kit/commit/963edabad7f5b8aea9eae7edf54b8cd8c97bc525)，Git 树为 `711fde0b3aa064237ca242b5c647d5990d9973ca`。独立构建检出的树与之相同。

| 固定项 | SHA-256 |
|---|---|
| a21-packages.zip | `8cd37bcfa417b56629c7bcfbd5825c1a4915b10787c4f5ce4b5a5dcceca9bfda` |
| devkit-0.2.0a21-py3-none-any.whl | `0e479588298737e316ac97f50d015bf122a275c5450aebf6dc109532db6894c5` |
| a21-independent.zip | `26f54d8536cc13b084e25e2b0bc93081e6d83cfea035c5ff4b20922f263d3dc0` |
| a21-validation.zip | `b89dd4478dd7a7af9f238a55764e604e3ef7a8e7cb9a50688b8730f77f5a251c` |

解压制品后，执行 `sha256sum -c SHA256SUMS` 核验四件包。可在项目专用虚拟环境运行 `python -m pip install --no-deps ./devkit-0.2.0a21-py3-none-any.whl`。已有项目先从自己的入口运行 `devkit update --discover`。使用可信本地 Kit 克隆时可指定 `--repository <Kit目录>`。采用、在途旧绑定和回退见[统一更新手册](../../manual/update.md)。

## 本次固定版验收

| 项目 | 实际结论 |
|---|---|
| 版本发现 | 旧 `a19` 与新 `a21` 控制器在隔离登记试验中都返回 a21、同一 wheel 和 `verified`，原有候选登记可读。`a21.dev2` 作为开发史料保留。 |
| 独立审核 | 从最终 wheel 安装，454 个包文件对上 Git 树和已装内容，458 条 RECORD 核验。178 次命令、175 项断言通过。S4 已审且 S5 材料齐全时实调派发，缺批准被拒，未产生新工作树。见[独审原件](a21-review.md)及[重放包](a21-independent.zip)。 |
| 本地回归 | Linux 上 Python 3.12.14 和 3.14.10 分别收集 749 项。各自默认环境 746 通过、3 项可选插件跳过，两组各自另装插件后通过相同的 3 项。四组分片逐项对账，无漏项或多项，运行零失败。仓库自检通过。 |
| 实装与回退 | 三种格式分别读取同一条来源及区域规格。a19 在有自有索引、未提交文件及另一工作树的情况下升级；重复预览后按更新回执恢复 17 项模板，核验旧清单和旧绑定。 |
| 实际资料 | 两项目固定设计片段在隔离副本执行 39 次命令。9 条原文回读、4 个区域小包、重复主责拒绝及缺规格时停止均取得回执。两个结构正确但语义错误的提案交独审退修。模拟审批仅用于隔离试点。 |
| 网页验证 | 上一固定版完成五个网页项目、增量和 S4 定向取件。S2 和 S3 首稿各退修一次。两版 wheel 内相同路径逐文件比对，仅版本常量及手册标题文字有变化。本次重新验证了程序与安装；网页历史答卷保留在[开发版回执](dev2-acceptance.md)。 |

[本地回归、安装、版本发现与匿名试点证据](a21-validation.zip) 包含 JUnit 结果、可选插件复验、托管任务记录及各自的证据范围。真实业务原件仅在有权的试点工作区核对，两项目的业务部署和生产行为另由其负责人验收。

## 发布状态

负责人明确批准本地验收和独审通过后合并。固定产品的 [GitHub Actions](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46443712289) 两次各有五个任务，均未获得执行器，零步骤。托管矩阵和 macOS 结果待验，正式 GitHub Release 仍须通过原发布门禁。
