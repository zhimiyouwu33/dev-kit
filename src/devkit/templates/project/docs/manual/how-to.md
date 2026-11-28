# 操作指南

- 状态：草稿
- 更新：{{日期}}
- 负责：{{项目名}}

本文按任务写步骤：做某件事该怎么做。由项目自己填写。

本机与项目升级见[统一更新](update.md)，区域移交见[协作指南](continuity.md)。

## 创建节点变更单

在项目中运行 `devkit change new <节点路径> <变更名>`，例如 `devkit change new domains/billing add-export-csv`。使用拆分树里已登记的节点，按输出路径打开提案，填写目的、规格差异和任务，确认后开始施工。

## 跑测试与检查

从受影响的真实用例开始，用 `devkit test -- <测试路径>` 看摘要。核对所选用例实际执行，记录计数、跳过和日志位置。全量门禁用无参 `devkit test`。按[工程规范](../engineering.md)决定何时扩面。

Python 选一个用例可用 `devkit test -- tests/test_api.py::test_create`，也可在测试文件后加 `-k`。显式筛选未命中时查看真实退出码、日志和 JUnit；空项目、全部跳过和实际通过各自报告。项目启用了 pytest-testmon 时，模板、配置、其他进程或共享资源的变化可能漏选。把实际消费者作为路径传入，例如 `devkit test -- tests/test_template.py --testmon-noselect`，或使用该插件的 `--no-testmon` 禁用加速后运行所选范围。插件无需装入 Kit。

## 故障处理

## 记录或上报反馈

用户指定复盘，或遇到重复返工、异常成本、明显负担、审核拒绝时，可保留一条私有反馈。下例只读取获准的已结束 Codex JSONL 回执前缀。把参数换成实际绝对路径、线程 ID 和目标行号，目标是该行的 `turn.completed`。
```sh
python3 - /absolute/path/to/events.jsonl THREAD_ID 42 <<'PYTHON'
import json
import sys
from pathlib import Path

try:
    path, thread, line = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
    if not path.is_absolute() or not thread or line < 2:
        raise ValueError
    with path.open(encoding="utf-8") as receipt:
        first = json.loads(receipt.readline())
        if first["type"] != "thread.started" or first["thread_id"] != thread:
            raise ValueError
        for number in range(2, line + 1):
            raw = receipt.readline()
            event = json.loads(raw)
            if event["type"] == "thread.started" or event.get("thread_id", thread) != thread:
                raise ValueError
    if not raw.endswith("\n") or event["type"] != "turn.completed":
        raise ValueError
except (OSError, ValueError, KeyError, AttributeError, TypeError, IndexError):
    sys.exit("定位待补：文件、线程或目标行未核实")

usage = event.get("usage")
observed = {}
for key in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"):
    value = usage.get(key) if isinstance(usage, dict) else None
    observed[key] = value if type(value) is int and value >= 0 else "未知"
print(thread, line, event["type"], observed)
PYTHON
```

从项目内用 `devkit feedback record --owner unknown --kind bug "现象与已核定位，或明确写定位待补"` 保存，用 `devkit feedback show <编号>` 复核。记录可见用量及口径，缺项写未知；按需记可能原因、预期收益、风险和验证，之后可精简、按需、交程序、保留或暂缓。宿主或模型原因留私有正文。

整理和上报另行授权。指定记录用 `feedback assist <编号>` 整理；`prepare` 选归属及仓库并提供可共享标题和正文，或用 `--suggestion` 选已获准草稿。核对 `preview` 的完整内容及指纹后，以 `send <编号> --approve <指纹>` 逐单发送。自动发送和关闭方式见项目的 `devkit-report-feedback` 技能及 `devkit feedback policy --help`。

## 从总蓝图到联合候选

1. 新项目运行 `devkit init <目录>`。旧项目先用 `devkit brownfield start <已有仓库> <独立目录> --revision <SHA>`，在副本接管并恢复原有旅程。核对需求、运行入口、数据写者与存量行为，从项目内点名适用的专业技能。进入项目后运行 `devkit skill list` 可核对来源和启用情况。
2. 在 `docs/architecture/00-overview.md` 给出逻辑职责、实际产品入口、公开契约、失败语义、区域接回次序。用 Diagrammer 登记目标组件及关键运行流。旧项目另给出现状及保留、迁移与回退。Split 此时预览工作树，填写树、SPEC、契约、验收及物理布局。
3. 编写 `docs/architecture/layout.toml`。下例为有持久状态的订单项目。将所引用的资料、测试和验证工具的锁文件提交到 Git 并登记文档索引。多个视图可以引用同一份有实际内容的设计。散布的产品目录在 `ownership.toml` 映射到实际写者。单包采用默认节点路径时可省略映射。

```toml
route = "new"
author = "orders-design"
architecture = "docs/diagrams/components.mmd"
flow = "docs/diagrams/submit.mmd"
policy = "docs/architecture/operations.md"
scope = "journey/test_submit.py"
targets = ["orders/public.py", "clients/command.py"]
shared = ["journey", "docs", "contracts", "pyproject.toml", "uv.lock"]
inputs = ["pyproject.toml", "uv.lock"]
boundary_tests = ["journey/test_import_boundaries.py"]
```

4. 存量路线使用 `route = "existing"`，填写 `as_is` 和 `migration` 两个来源路径。已批准的跨领域单向公开边使用 `[[public_edges]]`，分别给出 `caller`、`provider` 和 `interface`，并在顶层 `boundary_tests` 指定实际运行源码边界工具的项目测试。把相应的锁、例外和工具配置列入 `inputs`。多个区域暂缺适用的源码检查时，必须用 `boundary_exemption` 说明原因和未覆盖范围。有跨领域公开边时必须运行边界测试。`retain` 列出需要保留的旧路径，`retire` 列出批准撤除的旧路径。
5. 运行 `devkit design inspect`。独立 Reviewer 从该提交和指纹核对规格、工程及失败反例。修正后重审，把实际结果登记到 `docs/architecture/design-review.toml`。下例中的身份、指纹、结论和路径均须替换为本次已核实的记录。将依据文件和审核记录提交后，按负责人决定执行 `devkit design approve --decision "<批准记录>"` 和 `devkit design verify`。

```toml
reviewer = "项目独立审查者"
fingerprint = "<design inspect 输出的完整指纹>"
specification = "pass"
engineering = "pass"
evidence = ["写明核对的真实入口、反例及修正结果"]
evidence_files = ["docs/architecture/design-findings.md"]
```

6. 从同一基点运行 `devkit spawn <叶节点> --base <完整提交>`。区域按 SPEC 施工，通过 handoff 及独立代码评审后由总包接回。布局、公共合同等变化须定向复核。未改公共输入的局部任务沿用原设计批准，按当前提交复验行为。
7. 使用 `devkit brownfield candidate <独立候选目录> --base <SHA> --select <节点>=<提交>`，每个参与区域给一项 select。运行 `devkit design reconcile` 查目标目录与实际 Git 树。源码依赖由项目工具验收，真实运行及跨端行为由测试验收。新增行为可将独立用例写进 `modules/integration/tests/receipt_cases.py`，用布局顶层的 `candidate_tests` 显式列出；该文件在设计时固定，联合候选逐项执行。常规骨架仍运行已有的自动发现套件。
8. 在本地试点批准接回后，`devkit brownfield promote <候选 SHA> --yes` 快进 `main`。执行 `devkit design advance <参与节点>` 同步已合入的区域，再用 `devkit git tidy` 清理已合入的施工工作树。下一轮对当前提交执行 `devkit design verify` 后正常派发。只有设计依据或审核证据改变才需重新批准。

升级前保存项目提交和当前 CLI 版本，在干净副本中先执行 `devkit upgrade --dry-run`。同名宿主技能冲突先确认归属，保留自定义文件，再执行升级。出现 .merge 或 .new 时审阅差异。在途任务按原提交及原工具链完成。回退时同时还原项目提交、锁文件及对应的 CLI 安装；未提交数据独立备份。

若 Codex 的同名用户技能被优先启用，可在该项目目录运行以下命令，只为新开的会话选择列出的项目副本。普通会话仍按宿主现有选择启动。

```sh
selection=$(devkit skill codex-config tdd codebase-design) && codex -c "$selection"
```

参数使用已安装的 Codex CLI 读取当前生效设置。它保留无关技能的选择，项目固定技能缺失、已停用或项目副本有改动时会提示原因。不同工作树的绝对路径不同，要在实际施工树中运行。

## 局部规格与联合工单

仅当设计独审能列清公共错误语义、状态写者、可变的私有源码和足以区分它们的测试时，才在 `docs/architecture/layout.toml` 启用局部模式。旧项目不填，仍固定整份 SPEC。例：

```toml
ticket_books = ["modules/a/changes"] # 也可登记一份固定的 tasks.md
[local_specs.a]
checks = ["journey/test_receipt.py"]
public_sources = ["app/entry.py", "app/store.py"]
private_sources = ["app/internal_label.py"]
```

公共实现和测试按原字节固定；变动私有源码时，在正式线已确认增量的 tasks.md 记录 `- 已核私有成果：路径 完整Git-blob`，不是施工者在自己分支自批。即使区域已确认成果，也不能仅凭该标记放行代码；公共行为不能证明未变时，默认升级到独审。私有源码只允许列入已登记写域内的普通文件。未分类的区域实现按公共输入处理。普通文本编辑仍须复核。区域 SPEC 末尾的 `## 已验局部增量` 只收 `- 完整提交:modules/a/changes/fix-label/delta.md`；该可达提交必须含已确认的 proposal、delta 和 tasks。同一规格不再誊写一次。公共引用、公共语义有疑问或不能证明只影响本区时，停止并定向独审。

受影响代码定点独审仍写原 `design-review.toml`，不用另一份审批台账：`[[implementation_review]]` 记 `node`、`path`、`before` 和 `after` 两个确切源码 blob、`cases = ["journey/test_receipt.py::test_denial_keeps_receipt"]`。仅支持文件中的普通顶层 pytest 函数：按完整 `相对文件.py::test_名称` 单独选择并核对报告的文件、模块归属和唯一实际通过结果；同名类方法不能抵替。其他烟测成功、跳过或缺失都不能顶替。此快捷方式不适用于未证明的其他语言宿主，用常规复核。范围无法确定时不登记。

先讨论并确认 delta，区域实现后，在固定候选实跑共同旅程及 local checks。将增量引用合回 SPEC，变更单移到 archive；新 SHA 必须再次运行 `devkit design verify`。冷克隆不拷本机收据：存量项目在原 layout 声明 `source_revision` 完整源提交；在可达的原批准 SHA 按原决定重新登记，再切回交付 SHA 实跑。不能提供真实决定/可达原件就停，不能创建虚假授权。

已登记 changes 目录只读取活动变更的结构化 tasks.md，归档不再派发；已结算父票仍查原候选回执。有真实跨区依赖时，在已有 tasks.md 放唯一一段 `devkit-tickets` 围栏（内容为 TOML）。示例：

```devkit-tickets
parent = "P1"
journey = "journey/test_receipt.py"
[[tickets]]
id = "T1"
node = "a"
state = "done"
result = "app/store.py"
blob = "替换为已实现文件的完整 Git blob"
needs = []
[[tickets]]
id = "T2"
node = "b"
state = "ready"
result = "cli/receipt.py"
blob = ""
needs = ["T1:result"]
```

`blob = ""` 是待实施状态，不是成果。在同目录的 proposal.md 由负责人确认当前范围，写 `- 状态：已确认`、`- 确认：负责人及依据`、`- 已核规格：delta.md 的完整 blob`、`- 已核票据：tasks.md 的完整 blob`。内容变更后须重核本单，不重开全局审批；单独改状态不能授权。由总包在真实基点用 `git rev-parse HEAD:路径` 更新本单；不再建 tracker。状态可用 draft/blocked/ready/done。需要已批准的公共契约写 `T1:contract`，该前置票的 result 指向 contracts 下的固定原件；需要实现写 `T1:result`，勾选完成不能代替基点上可回读的结果。派发用 `devkit spawn b --ticket T2`；同一工作树开始新票用 `--reuse`，不清理在途工作。终验先固定所有必要成果的 blob。

`devkit brownfield candidate ../joint --base 完整提交 --select a=A提交 --select b=B提交 --close P1` 只有全部必要区域、结果和指定旅程一致且通过才产生父票结算记录。「未指定 --close」只代表这次选区集成，不能宣称父旅程结算。负责人另行批准后才可 promote。续派先在新基点 verify，再 design advance 指定区域；未并入提交和在途工作树不会被自动清理。

### 按派发票接手和续派

在施工工作树的根目录或节点目录运行 `devkit brief --root .`。正式派发将票号、节点和固定提交存入该工作树专用的 Git 引用 `refs/worktree/devkit-dispatch`。启动提示和新会话从该提交读原工单，给出票号、父票、工单位置、写域、区域测试、成果路径与共同旅程。按提示执行 `git show 完整提交:工单路径` 可查原文。预览和失败的派发保留上一次成功选择。切换分支导致引用失配时应回到登记工作树核对。此引用属于本机工作树，另一个克隆须重新按工单派发。
局部规格要写入有效 SPEC 时，由负责公共边界复核的人核对增量文字与真实入口的行为。涉及所有入口、契约或拒绝后状态的变化走公共设计审核。若决定只影响本区域，在正式线原有 `docs/architecture/design-review.toml` 末尾追加 `[[local_spec_review]]`，仅填写 `node`、`folder` 和 `source`。后者是包含已核 proposal.md、delta.md、tasks.md 以及当时私有源码的完整提交。已有公共审核原文及证据保留。旧项目已有自由文字附录时，首次复验须回到历史来源核对三份原文，并在原审核文件补登记。更新已声明私有实现时，在同一文件追加 `[[implementation_review]]`，绑定实际前后 blob 和具名边界用例，tasks.md 登记准确成果。下轮以前一轮接回的源码为起点。到新基点执行 `devkit design verify`，按需 advance、派发或复用。定点审核复用现有负责人和审核记录。

契约依赖在 SPEC 的“依赖”节写 `- 契约 名称 ^X.Y`，或沿用 `- requires: 名称 ^X.Y`。无依赖可写“无”。遇到 K005，按报错中的 SPEC、行号及原文改正后，再做契约检查、派发或预览回退。

## 按任务找资料与方法

收到材料时先运行 `devkit intake scan`，沿[收件和历史恢复](../../toolkit/skills/research-digest/curation.md)找原件与专题索引。未发现待办时结束盘点。普通咨询解释现有能力和例外，小修沿用原票，重大需求才转入独立调查。推荐技能时交代理由、当前阶段和授权；手动项需要显式调用，读正文和执行动作分别留证。项目注册技能、宿主和触发方式见[当前清单](../agents/skills.md)。新会话从票据 SHA 读有效规则和可复用资产，继承工作时核实当前写者。

架构实验、真实骨架及关键约束的操作见[持续开发中的架构验证](continuity.md#在项目中验证架构决定)。
