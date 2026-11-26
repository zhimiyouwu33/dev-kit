# 绘图助手试点验收

2026-11-26，Kit 自身本机试点 **ACCEPTED**。[可打开的图、图源和上游回执](../../../../design/dispatch-view/README.md)已登记。本机审计目录为 `~/.local/state/devkit/reviews/diagrammer-ba45fd8/`，表中现场证据均相对此目录。

| 编号 | 结果 | 实际观察 | 现场证据 |
|---|---|---|---|
| A01 | PASS | 点名与手动技能均在新会话派给同一具名角色。角色自身轮次为 gpt-6.2-sol / medium。 | named.jsonl、manual.jsonl、角色线程 |
| A02 | PASS | Archify 3.3.2、Node 24.16.0、Chrome 157.0.8103.50。doctor 成功，真实 finalize 的浏览器检查通过。 | doctor.txt、reviewed/stdout.json |
| A03 | PASS | 独立审查 15 个节点和 14 条边。修正 force 警告的适用条件，补入口与缺配置行为，终审通过。18 条源码引用均有效。 | reviewed/candidate.json、reviewed/dispatch.finalize.json |
| A04 | PASS | 已采纳的 ADR 0007 与 0022 固定在图中。Mermaid CLI 11.12.0 实际渲染两版，解析最终 SVG 并核对中文。 | design/baseline.log、design-updated/render.log |
| A05 | PASS | 新会话只改 design.md，新增一条交互图派生关系，原有两条边保留。旧版见 Git 5b01a04。 | design-revision 的 git diff、design/design-1.svg |
| A06 | PASS | 不存在的源码与缺失 nodes 的候选都被拒绝，退出 1。模型环境渲染失败保留日志，另开候选区成功。旧 HTML 字节未变。 | bad-source/diagnostic.json、bad-schema/diagnostic.json、html/finalize.receipt.json |
| A07 | PASS | 只读挂载的源快照和另一个工作树都拒写（EROFS），输出区可写。相同边界执行 deliver 成功，得到与浏览器签收件完全相同的 HTML。 | isolation.json、protected-delivery/result.json |
| A08 | PASS | Chrome 断网以 1440×900 和 390×844 打开本地 HTML。两档均见中文和主路径，无页面横溢。实际切换主题并放大至 125%，没有 HTTP 请求。 | offline.json、offline-1440.png、offline-390.png |
| A09 | PASS | 文档员登记项目索引；新会话由索引找到设计源并增量更新，另一个只读新会话从索引复核成品、哈希、回执与源码行。 | manual.jsonl、handoff.jsonl |
| A10 | PASS | 未变时仅运行 Python 返回 0；源码、图源或工具变化返回 1，缺清单返回 2。活 PID 的并发锁使 deliver 退出 1，原锁与原 HTML 完整保留。 | fingerprints.json、occupied/diagnostic.json |

## 复核与环境差异

- 源码基点为 `ba45fd824b659e83d12c1d945b8175b33664398b`，设计增量基点为 `5b01a040b0d06ab571e52940d04af5921f62d61e`。固定 Archify 提交见 [ADR 0022](../../../../decisions/0022-select-diagram-renderer.md)。
- 具名绘图线程为 `01a217ba-a5ed-7c10-92e9-742e27fa7875`，手动入口线程为 `01a217c0-bffc-72a2-a593-dd607aef9c45`，只读接手线程为 `01a217c4-64d9-70a1-a10a-810bab226c08`。核对角色自身 turn，派发前继承的历史含父轮次的 low。
- 渲染命令为 `node <固定工具>/bin/archify.mjs finalize workflow candidate.json dispatch.html --repo-root <固定源码> --quality showcase --json`。首次在子会话启动 Node 子进程遇到 EPERM。主线用同版 CLI 在独立候选区完成校验，修正事实后重新通过四项门禁。
- Linux 的只读挂载实测覆盖源和兄弟工作树。在受限挂载内，`deliver` 产物哈希等同最终版；直接启动 Chrome 在该挂载遇 SUID 沙箱限制。实际浏览器签收在本机独立候选区完成，两处没有降低 Chrome 的沙箱设置。
- 只实测派发流程 HTML 和设计目标 Markdown。JBL、NLY、其余图型及生产运行不在此次签收范围。

## 回归检查

`python3 toolkit/scripts/run_tests.py -- tests/test_codex_user.py tests/test_adapters_and_hooks.py tests/test_flow_skills.py tests/test_init.py tests/test_vendor.py tests/test_skills.py tests/test_file_size.py` 通过 79 项，失败、错误、跳过均为 0，日志无警告，退出 0。日志在 `/tmp/devkit-tests/codex-phase6/20261126-041653-z0t21b3v/output.log`。`bash scripts/check.sh` 与严格文档检查均退出 0。

[独立复核摘要](../../../../design/dispatch-view/pilot-checks.json)保存两个入口的角色运行设置、现场 token 计数、浏览器交互、隔离、负例与指纹结果。token 数含缓存和会话上下文，不能直接换算为账单。此次只签收标准档，没有据此更改模型分配。

最终生成的手动技能又在独立工作树重复了同一任务。实际子线程 `01a217c9-b8a0-73e3-a5eb-9bd3b28d43e4` 为 `gpt-6.2-sol / medium`，返回指定的一条新增关系。日志为 `manual-medium.jsonl`。
