# 操作指南

- 状态：草稿
- 更新：{{日期}}
- 负责：{{项目名}}

本文按任务写步骤：做某件事该怎么做。由项目自己填写。

## 创建节点变更单

在项目中运行 `devkit change new <节点路径> <变更名>`，例如 `devkit change new domains/billing add-export-csv`。使用拆分树里已登记的节点，按输出路径打开提案，填写目的、规格差异和任务，确认后开始施工。

## 故障处理

## 记录或上报反馈

反馈随实验版 `v0.2.0a2` 提供。安装后运行 `devkit feedback --help` 检查入口。原始反馈按项目保存在本机私有目录。已有项目先用 `devkit upgrade --dry-run` 审阅模板差异。

```sh
id=$(devkit feedback record --owner project --kind bug --assist "描述遇到的情况和期望结果")
devkit feedback list
devkit feedback show "$id"
```

不加 `--assist` 时，原文仅保存在本机；加上后，该条用户指定原文会发送给 Codex 模型，在独立会话整理建议。记录、模型整理和 GitHub 发布是分别触发的步骤。检查 `show` 的原文和建议后，明确指定仓库、归属与可共享标题和正文；`--suggestion` 只用于选取建议作为待审阅内容。发送前核对完整预览及指纹：

```sh
repo=owner/repo
devkit feedback prepare "$id" --repo "$repo" --owner project --suggestion
devkit feedback preview "$id"
devkit feedback send "$id" --approve '粘贴预览显示的完整指纹'
devkit feedback export "$id"
```

也可在 `devkit feedback prepare "$id" --repo "$repo" --owner project` 中显式提供 `--title "标题" --body "可共享摘要"`。`export` 只输出可共享 Markdown。自动发送须先用 `devkit feedback policy allow --repo "$repo" --kind bug` 开启，再对明确可共享的短摘要使用 `prepare ... --shareable`；用 `devkit feedback policy off` 关闭。`$devkit-report-feedback` 是技能入口；`devkit-feedback` 是用户级 Codex 角色。更新 CLI 后先预览模板升级，再运行 `devkit gen --install-user` 查看角色安装计划，确认后加 `--yes`。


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
```

4. 存量路线使用 `route = "existing"`，填写 `as_is` 和 `migration` 两个来源路径。已批准的跨领域单向公开边使用 `[[public_edges]]`，分别给出 `caller`、`provider` 和 `interface`，并在顶层 `boundary_tests` 指定实际运行源码边界工具的项目测试。把相应的锁、例外和工具配置列入 `inputs`。
5. 运行 `devkit design inspect`。独立 Reviewer 从该提交和指纹核对规格、工程及失败反例。修正发现后重审，在 `docs/architecture/design-review.toml` 登记 `fingerprint`、`reviewer`、`specification`、`engineering` 和字符串列表 `evidence`。只有两轴实际通过才能填写 `"pass"`。将报告提交后，按负责人真实决定运行 `devkit design approve --decision "<批准记录>"` 和 `devkit design verify`。
6. 从同一基点运行 `devkit spawn <叶节点> --base <完整提交>`。区域按 SPEC 施工，通过 handoff 及独立代码评审后由总包接回。布局、公共合同等变化须定向复核。未改公共输入的局部任务沿用原设计批准，按当前提交复验行为。
7. 有映射的项目使用 `devkit brownfield candidate <独立候选目录> --base <SHA> --select <节点>=<提交>`，每个参与区域给一项 select。运行 `devkit design reconcile` 查目标目录与实际 Git 树。源码依赖由项目工具验收，真实运行及跨端行为由测试验收。

升级前保存项目提交和当前 CLI 版本，在干净副本中先执行 `devkit upgrade --dry-run`。同名宿主技能冲突先确认归属，保留自定义文件，再执行升级。出现 .merge 或 .new 时审阅差异。在途任务按原提交及原工具链完成。回退时同时还原项目提交、锁文件及对应的 CLI 安装；未提交数据独立备份。
