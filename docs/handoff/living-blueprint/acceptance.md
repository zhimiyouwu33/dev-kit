# 持续蓝图开发候选验收

- 状态：有效
- 更新：2026-11-30
- 负责：Kit 总包

WK-LIVING-BLUEPRINT-01 已通过本次独立验收与本地回归。产品 `ed831fa5adf079a4308e519db1419263a8a02899`，树 `f24b12e80abc4bb049e03ba6209fa1332bf147dd`，wheel SHA-256 `a76f10f08f964f26236abbebf370f07b88f88f3c0fb6292ed2068830dfad1c20`。四件程序制品见 [packages.zip](packages.zip)，三轮独立审核与测试见 [evidence.zip](evidence.zip)。

## 实际使用

在项目根运行 `devkit design blueprint --out ../project-blueprint`，离线打开 index.html。比较时指定 `--since`，Agent 可读同一目录中的 blueprint.json。命令采用原项目门禁、固定历史、布局和证据，当前收件和本机工作树可用性会影响观察结果。[使用手册](../../manual/design-readiness.md)

## 裁决依据

- 首版漏掉跨逻辑域的工程参与方，将游离的区域规格列入 S4 批准视图，缺少私有核验资料时仍允许嵌入正文，遗漏布局公共目录，已有 Mermaid 图仅能读源码。独审在后继上用同一反例与正向样例逐项复验通过。
- 中间候选在仓库的单文件 250 行上限检查失败，保留首轮全量 JUnit；最终候选按职责拆分源文件与测试，再跑完整矩阵。独立审核者重跑 17 组导出，34 份 HTML 和 JSON 与上轮原件逐字节一致。
- 原 a19 正式匿名阶段样本保留三个工程范围与两份共享约定；新增四个逻辑域的演示提案须回到 S3 独审。一个没有施工上下文的新会话只读导出 JSON，正确说明停点、归属和改判条件。
- Linux/Python 3.12 收集 707 个测试，704 通过、3 可选项跳过，已逐例核对集合；装入可选插件后 3 项全部通过。Linux/Python 3.14 定向 14 项通过。wheel、源码包、单文件程序独立运行成功。
- 静态离线页、锚点、转义和 CLI 均已核对。真实浏览器交互、macOS、JBL/NLY 现场采纳和正式 Release 仍分别保留待验状态。复杂 Mermaid 保留源文件和降级提示。

本回执用于识别固定开发候选。正式升级来源和发布继续按[发布规程](../../manual/release.md)管理。
