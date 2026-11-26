# WK-ENG-01 首轮本地验收

- 状态：有效
- 更新：2026-11-26
- 负责：Workflow Kit 总包

候选 `0.2.0a3` 的实现为 `4f8afc88012acbca82b17d0ff386e5d9bf22b2fa`，比较基点 `e9cb15ad28732b95c5992764666ab0e3593aeb4a`。本机原始命令、退出码、测试日志、模型用量、试点输入和制品位于 `~/.local/state/devkit/reviews/wk-eng-01-sDpmpZTB/`。上游范围见[选型记录](../../../../decisions/0025-select-engineering-skills.md)。

| 验收范围 | 观察与证据文件 |
|---|---|
| A01、A02、A05、A11 | 从候选轮子初始化隔离项目。全新只读 Codex 会话实际读取项目技能、正式版原件、生产入口和测试，指出薄入口 quote 统一鉴权，多个调用方自行检查会改变权限责任。A3 的映射路径修复获规格、工程双通过；B3 的已暂存改动误拒 1 件，规格失败；C3 测试 3/3 通过，未跟踪文件超出写域，工程失败。三份交付各运行 3 项行为测试，退出码为 0、1、0。见 cold-verified.md、cold-verified-commands.json、fixture-{A,B,C}3.log。初始交接文档留有模板占位；补全正例记录及节点入口测试后，实际 handoff 退出 0，见 positive-handoff.log。 |
| A03 | 在同一派发基点，分别使用模块 `billing/fee.py` 和包 `billing/fee/__init__.py` 实现相同入口。两种布局均通过行为、写域和交接检查，见 verdict-A3-handoff-receipt.json、package-layout.log。 |
| A04、A06、A07 | 放行基点已绑定的旧源码路径，检查暂存、未暂存、未跟踪和重命名两端。用例拒绝待审提交自改授权，对原有无关差异按基点归因。现有契约、依赖树与测试门禁继续适用。写域脚本验证 Git 路径；源码私有依赖由评审或项目已有语言工具判断。通用历史导入违规增量检测尚未验证。 |
| A08 | 两个新 Codex 会话按同一派发提交 `fb64ab9`，分别修改映射目录 billing 和 labels。接回时发现其中一组测试依赖临时 PYTHONPATH，修正夹具测试入口后，每区的 3 项测试、写域和 handoff 均通过。最终轮子从两份固定提交创建联合候选 `3cf178a`，独立集成 1 项和完整 7 项测试通过，契约 0 问题，2 节点、1 条依赖。见 joint-receipt.json、joint-candidate-final.log、joint-fixture.bundle。 |
| A09 | 从实验线旧基点创建 Python 项目，使用候选轮子真实升级。dry-run 后内容指纹一致，升级保留已有入口与定制索引，重复预览无变化。首次 adopt 保留同名规则，adopt --done 后再次升级仍保留项目定制。模拟后继规范撤销 ENG-5，项目自定义内容可合并，旧提交可读取原规则；同一条规则冲突生成 .merge。见 upgrade-preview.log、upgrade.log、adopt-upgrade.log、rule-evolution.log 及回归日志。两套项目再用最终轮子升级，项目入口、自定义索引及生效规则的三个文件指纹均保留，两次重跑预览均报告无变化。 |
| A10 | 两个普通任务各 1 个模型轮次，分别用时 131 秒、276 秒，执行 22、39 条命令。第二个任务包含准备隔离环境耗时。会话没有派出额外设计 Agent。输入 token 分别为 550443 和 1886035，其中 494080 和 1820800 为缓存命中，输出为 3443 和 6749。见 joint-metrics.json。缺少旧版同任务对照，无法据此判定节省的时间或成本。 |
| A12 | `rtk proxy python3 toolkit/scripts/run_tests.py` 全量 467 通过，0 失败、错误、跳过，284.2 秒，退出 0。因候选同时影响安装升级、宿主生成、派发与评审，执行完整发布回归。见 suite-summary.log、suite-output.log、suite-junit.xml。`bash scripts/check.sh` 退出 0，文档 0 错误、0 警告；`scripts/check-release.sh` 使用固定提交，轮子、Git 安装、单文件程序均通过。轮子内 282 个包文件逐个匹配该提交的 Git blob。实际升级项目收录的 12 个上游原件（含许可）逐个与 v1.3.2 比对一致。见 check.log、release-check.log、source.json 和 dist/SHA256SUMS。 |

两区施工、升级试验及三组反例在首份候选 `34107ba` 上开始。最终源码 `4f8afc8` 增补 Reviewer 总体接回判定，沿用相同规则、运行时与派发逻辑。联合候选、安装检查和全量回归使用最终源码。

最终安装版的只读 Reviewer 首次自行运行 handoff 时，宿主无法写临时日志，回报总体受阻。独立执行侧在同一代码上取得完整门禁回执并绑定绝对路径、派发基点和所有变动文件的 SHA-256。新的只读 Reviewer 核对两份回执后，A3 两轴通过、handoff 退出 1，拒绝接回；A3-handoff 两轴通过、handoff 退出 0，允许接回。见 verdict-acceptance.md、verdict-{A3,A3-handoff}-receipt.json 和 verdict-receipts-acceptance.md。

局部设计取舍见 Kit 自身的 `core/templates.py`、`core/adopt.py` 和 `core/upgrade.py`。若后续再次修改钩子权限，候选改善是让安装操作接收目标路径和来源权限，统一负责新钩子可执行。调用端可省去分别设权限的步骤。接管已有文件时仍需保留用户原权限。相应回归从 init、adopt 和 upgrade 观察安装后的权限；这项重构本次只作建议。

Claude Code 适配已生成并核对；本机 Sonnet 进程报告周配额用尽，当前候选的 Claude 冷会话未验。早期的 A/B/C、A2/B2/C2 是修订试点夹具前的记录。业务项目接入、跨语言源码依赖自动门禁及正式发布另行验证。
