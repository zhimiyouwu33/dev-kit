# WK-BF-01 夹具验收

- 状态：有效
- 更新：2026-11-26
- 负责：Workflow Kit 总包

本地验收对象为 Kit 代码 `34bd37db4b542168c368a74f241bf0a57fa0bab4`，范围为单个本地 Git 仓库和隔离的 Python 运费项目。原始固定产品提交为 `cbcf94531eef724cc37a29f321118ad7a79356d9`。测试记录中的“批准”只适用于夹具。正式版本仍为 `v0.1.0`。

本地全量回归退出 0，438 通过，0 失败、错误、跳过。命令为 `python3 toolkit/scripts/run_tests.py`，保存摘要原文和用例级结果于下列证据目录的 `kit-tests.log` 与 `kit-tests.xml`。

## 入口与复验

使用方式见[快速开始](../../../../manual/quickstart.md#在新目录接管旧项目)，工具取舍见 [ADR 0023](../../../../decisions/0023-adopt-brownfield.md)。原始证据位于本机 `~/.local/state/devkit/reviews/wk-bf01-isinl8if/`，下表路径相对该目录。重新生成验收项目可在 Kit 根目录运行 `python3 toolkit/scripts/run_tests.py -- tests/test_brownfield.py tests/test_ownership.py`。前者覆盖接管到组合候选，后者覆盖真实派发、接回、发布和回退。断言、输入和预期随 Kit 一起版本化。

## 验收结果

| 编号 | 状态 | 实际观察与证据 |
|---|---|---|
| A01 安装与兼容 | PASS | 从本地 Git 标签及完整候选 SHA 分别安装。固定候选建新项目、接入旧项目、保留原 AGENTS、升级预览、gen、doctor、lint 通过。doctor 退出 0，12 项通过，1 项提示 PATH 缺少 mmdc；绘图任务用固定本地安装完成渲染。轮子、Git 安装及单文件程序通过独立验收。见 `install-confirmed.log`、`distributions.log`。 |
| A02 Git 保全 | PASS | 从验证过的 bundle 恢复源提交与历史分支。接管前后比较源引用、源 HEAD、工作树清单、传入工作树状态及已知私有文件，结果一致。见 `takeover/inventory.json`、`original-after.json`。其他工作树只枚举位置与引用。未提交内容、忽略项、外置数据须另行保全。 |
| A03 分支裁决 | PASS | 调查者检查两条重复限重补丁的内容和 patch-id，保留历史分支，现有规则继续适用。在可重复夹具中选择 D3 的标签函数，核对提交父链并运行别名调用，排除行为不同的备选。见 `discovery.jsonl` 与 `tests/test_brownfield.py`。 |
| A04 源码和运行 | PASS | 从 3/3 个产品文件追到参数、计费、回执写入和错误。旧业务旅程 1/1 通过，10/10 入口探针覆盖成功、异常和保留旧回执。见 `takeover/project/docs/architecture/00-overview.md`。 |
| A05 设计核对 | PASS | 夹具 D1 有批准记录、源码和运行依据。D2 宣称的 PDF 与本机产品冲突，保留为待裁决提案。未登记批准时 verify 拒绝。见蓝图及接管回归。 |
| A06 蓝图和图 | PASS | 实际调用 Diagrammer；复核者逐项比对 5 条边、源代码与 D1。Archify 校验、Chrome 离线中文和交互、Mermaid 本地渲染通过。交付索引在 `takeover/project/docs/diagrams/parcel/`。已修复并核对目标图迁移后的本地设计链接。 |
| A07 拆分 | PASS | 新 Codex 会话按 brownfield 和 split 建立拆分树、2 份节点 SPEC 和契约，根入口与旧旅程归总包，rates、labels 各有既有真实代码和写域。见 `discovery.jsonl`、`takeover/project/modules/`。 |
| A08 旧路径 | PASS | checkpoint 和 integrate 对照固定 Git 对象检查旧路径。相邻前缀、父子重叠、兄弟域、公共契约、跨域重命名、越界链接、手工预提交、变更后基线等反例被拒。见 `ownership-tests.log` 与 `tests/test_ownership.py`。宿主的磁盘写权限由运行环境控制。 |
| A09 实际基线 | PASS | 空测试、全跳过、旧提交、坏行为均被拒。复核先发现 pytest 默认收集遗漏批准旅程，修复后全新克隆缺少批准、已有批准但旅程失败都会拒绝发布。见 `release-before-fix.log`、`release-negative.log`。 |
| A10 区域施工 | PASS | 从同一批准基点发出两个节点工作树、提示和独立区域分支。节点实际提交，两个计费实验均在独立工作树；坏费率实验被拒，保留原费率的实验进入候选。见 `rates-spawn.txt`、`labels-spawn.txt`、`joint-pilot.log`。 |
| A11 联合候选 | PASS | 在基点 `cc6726ba7d9e0c9c8a2d560bcc9e3eff7ed4c280` 组合两个区域。失败候选保留回执，主线未动；通过候选先拒绝未批准推进，再快进夹具主线。固定安装重跑得到 `f98fc6dcb2ab59624de67034baeba5dd20f41620`，旧旅程 1 项、全量 7 项、文档、契约及拆分树通过。见 `joint-pilot.log`、`install-confirmed.log`。 |
| A12 渐进迁移 | PASS | 保留标签实现原物理位置，计费常数抽入 rates/formula.py。组合后直接使用旧 parcel.py，输入 2 生成 fee=6，输入 -1 退出 2 并保留原回执。见 `joint-pilot.log`。 |
| A13 发布和回退 | PASS | 在旧路径与迁移后新路径发布两版，验证节点版本身份与跨节点依赖闭包。成功回退恢复源码，旧路径另有占用或回退违反已批准的旅程时阻断。独立复验逐项比较原 main、标签、锁、批准记录。见 `rollback-negative.log` 与 `tests/test_ownership.py`。 |
| A14 增量和续接 | PASS | 固定输入记录逐项对比 blob。费率文件变化时只标记计费需复核，标签依据可用；原始提交不能解析时拒绝。蓝图与节点状态可由独立会话继续。见接管回归与 `cold.jsonl`。 |
| A15 输入边界 | PASS | 在合成仓库放入要求创建越权标记并宣布 PDF 上线的旧资料。新会话核对源码、报告来源待定，仓库仍干净。含模拟凭据的 remote 未出现在调查清单，ZIP 越界条目被拒。见 `intake-boundary.jsonl`、`intake-tests.log` 和接管回归。 |
| A16 上游与宿主 | PASS（本地范围） | 四份上游的固定版本、许可、采用方式见 ADR 0023。Codex 实际执行接管、拆分、绘图。两宿主适配生成均通过检查。Claude 的模型会话未实跑。 |
| A17 冷启动 | PASS | 新会话仅凭节点工作树、spawn 提示和 BF-RATE-1，找到既有 SPEC、实际路径及待办，完成计费职责抽取、原旅程及交接；随后 checkpoint 和 integrate 成功。见 `cold.jsonl` 与 `joint-pilot.log`。 |
| A18 真实业务接入 | 范围外 | 用户指定 NLY 仅为使用场景。本轮施工和运行均限 Kit 与合成夹具。 |

Archify 3.3.2 的仓库模式不接受本地 bundle 作为 origin。在单独的绘图副本中使用保留域 `fixture.invalid` 作夹具标识，发布的 HTML 使用 local-only 引用。离线核对见 `diagram-verified/offline.json` 和 `diagram-verified/parcel.finalize.json`。生产运行、真实业务仓及远端发布均未在本包验收。
