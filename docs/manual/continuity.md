# 接手区域与移交写权

- 状态：有效
- 更新：2026-11-27

接手时在实际工作目录执行 `devkit brief --inspect --root .`。核对工作树、分支、派发基点、当前票及前置成果。用 `git show <基点>:<路径>` 查看适用的规范、接口及资产。根目录查项目进度，区域内再查节点 SPEC 和 STATE。缺派发依据时联系总包核实。

## 会话与角色

第二个会话默认只读。具名票用宿主会话标识区分写者与评审者。Codex 可使用 `CODEX_THREAD_ID`，宿主未提供标识时由负责人为该会话设置 `DEVKIT_SESSION_ID`。每个会话单独设置，使用独立的名字。此标识用于同一用户控制下的协作，文件系统访问权仍由操作系统和宿主配置管理。

用 `devkit role node --host codex --base <完整提交>` 查施工档位，`node` 也可换成已登记的 `reviewer` 或 `tester`。Claude 会话可用 `--host claude`。角色、工具和深度以固定版本登记为准。额度用尽时，给出实际不可用的模型，通过 `--unavailable <模型>` 查询剩余的同档替代。没有符合预算的预设时报告延期，独审由独立会话完成。

### 模型选择与尝试次数

`devkit role` 从 `--base` 的 `toolkit/agents.toml` 读取角色和宿主档位。`alternatives` 按先后登记由用户认定的同档模型，已登记到更低档的候选会被拒绝。选择器检查配置中的档位与名称；模型的实际能力需由配置责任人核实。

`max_attempts` 默认 1，限定“首选 + 备选”中本次查询可用的前几项。调用者用重复的 `--unavailable` 告知已失败的不同模型；同名只计一次。解析器返回首个可选模型或阻断，重复查询不会累计扣次。配置不探测供应商配额，不执行重试，不记 Token、时间、费用或跨任务余额。启动、权限和独立评审仍由获准调用者及宿主管理。实跑范围见[验收交接](../handoff/verification.md)。

## 具名票与接替

总包在自己的会话使用 `devkit spawn <节点> --ticket <票号> --writer <施工会话> --receiver <接回会话>`。普通单区任务可继续沿用原派发。具名票在实际施工工作树核权、停工和移交，例如：

```sh
devkit spawn --root . --check-writer
devkit spawn --root . --stop-writer --decision "当前修改与未提交项已交代，停止施工"
# 在登记接回人的会话中执行，--root 指向同一施工树
devkit spawn --root <施工树> --transfer <新会话> --decision "确认原写者已停工，移交给新会话"
```

接替者复核写权及现场差异后再编辑。Git 状态和 STATE 只提供工作信息；外部会话是否运行由写者确认。

## 同区两票

在同一个已确认的 `tasks.md` 中，为两个独立的 ready 子项分别登记 `[tickets.lane]`。沿用现有票号、结果 blob、前置及父旅程。下面是一票的字段示意。另一票互指本票，使用另一位写者，并给出各自实际评估结果。

```toml
[tickets.lane]
peer = "B"
writer = "writer-a"
receiver = "lead"
paths = ["labels/receipt.py"]
interfaces = []
states = []
resources = []
behaviors = ["receipt-render"]
```

由总包与区域负责人核对路径、对外接口、状态写权、共享资源与业务行为，填写统一标识。空数组表示已确认本项无线程间争用。无法判明影响或有重叠时使用串行工单。区域 SPEC、工程规范、共享进度和契约仍由原负责人维护。

接回人在项目根分别执行 `devkit spawn <节点> --ticket A --side` 和对应的 B 票命令。每票使用单独的 `change/<扁平节点>/<票号>` 分支及工作树。两位写者完成获准成果，由负责提交的人按项目约定分别固定 tip，写者随后显式停工。接回人用原联合候选入口同时选择两个具名分支：

```sh
devkit brownfield candidate <仓外候选目录> --root . --base <固定基点> \
  --select <节点>=change/<扁平节点>/A --select <节点>=change/<扁平节点>/B --close <父票>
devkit brownfield promote <已验候选提交> --yes --root .
```

接回核对票据、当前写者停工依据、工作树真实差异、固定成果与依赖，并验证同区合成 tip 和父旅程。推进前再次对照同一组依据。缺票、超域、活动写者或联合验收失败时，保留两张支线及提交。若父票还包含其他区域，同次候选也需选择对应成果。

总包只更新基础设施期间，施工票继续按原版本交付。接回人选当前已验证基点，程序核对连续的更新回执、两版工单、规范和契约，将固定成果与当前基线合成后重跑共同旅程。接回成功后执行 `devkit design advance <节点>` 和 `devkit git tidy`，释放已接回的支线供下次派发。

历史普通票未登记会话名时，接回人核对原工单及原写者身份。原写者在自己的会话执行 `devkit spawn --root . --stop-writer --receiver <接回会话> --decision "已核实原派发并停止施工"`。登记的独立接回人再按需移交或接回。身份无法核实则保留现场。固定票的 sync 会延期，具名 checkpoint 要核当前写者。
