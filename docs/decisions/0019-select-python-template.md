# 0019. 选型：Python 语言模板

- 状态：已采纳
- 日期：2026-11-25
- 调研日期：2026-11-25（检索与实测由 `researcher` 完成，嵌套节点与单根项目由总包补测）
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-25 确认
- 影响节点：Python 模板生成的目标项目

## 结论

目标项目用一个根项目：一个 `pyproject.toml`、一个 `uv.lock`。各节点的代码放在 `modules/<节点>/src/<包名>/`，由 `hatchling` 的 `packages` 列表以可编辑方式装进同一个环境。测试用 `pytest`，加 `--import-mode=importlib`。格式化与静态检查用 `ruff`，锁定与漂移检查用 `uv`，CI 用按 SHA 固定的 `setup-uv`。后三项沿用本项目已采纳的 0012、0013、0015，`pytest` 沿用 0008。

## 候选对比（节点布局）

| 维度 | 单根项目加 hatchling 包列表 | uv workspace（每个节点一个成员包） | 只用 pytest `pythonpath` |
|---|---|---|---|
| 嵌套子节点（拆分技能允许 `domains/billing/invoices`） | 可用（实测 3 个节点含 1 个嵌套） | 不可用：子节点在父成员目录内时，`uv lock` 报 `references a workspace ... but is not a workspace member`（实测）；glob 碰到没有 `pyproject.toml` 的目录直接报错（实测） | 可用 |
| 运行时导入（外壳节点要能运行） | 可用，`uv sync` 写入 `.pth` | 可用 | 只在 pytest 内可用，试点就是这样（X2） |
| 新增节点要改的根文件 | `packages` 列表加 1 行；锁文件不漂移（实测 `uv lock --check` 仍为 0） | 成员列表加 1 行，再运行 `uv lock` | `pythonpath` 加 1 行 |
| 普通 `uv sync` 的陷阱 | 无 | 根项目有 `[project]` 时，普通 `uv sync` 会卸掉成员包，必须加 `--all-packages`（实测） | 无 |
| 节点依赖是否显式 | 不显式：节点依赖以 SPEC 依赖行与契约检查为准 | 显式，但 uv 官方说明不能阻止越界导入 | 不显式 |
| 来源 | 实测，hatchling 文档 | https://docs.astral.sh/uv/concepts/projects/workspaces/ 与实测 | 试点 |

## 为什么不选其他

- uv workspace：节点之间的依赖可以显式声明，但不支持嵌套子节点，和拆分规则冲突；另外普通 `uv sync` 会卸掉成员包，Agent 容易踩到。
- 只用 pytest `pythonpath`：节点代码离开 pytest 就无法导入，外壳节点跑不起来。

## 默认配置要点

- 包名：`<项目标识>_<节点路径，斜杠与短横线改为下划线>`，如 `todo_domains_todo`。加项目前缀，是为了避免 `platform` 这类名字和标准库撞名
- `[tool.pytest.ini_options]`：`testpaths = ["modules"]`，`addopts = "-q -p no:cacheprovider --import-mode=importlib"`。pytest 官方现在对新项目推荐 importlib（https://docs.pytest.org/en/stable/explanation/goodpractices.html）。代价是测试模块之间不能互相导入，共用的辅助代码放进 `src` 或 conftest 夹具
- 单节点测试：`run_tests.py -- modules/<节点>`，会连带该节点的子节点
- 外部依赖统一写在根 `pyproject.toml`，照常登记台账，由提交前检查拦截

## 隔离与替换

布局只体现在根 `pyproject.toml` 与 `node add` 的登记函数里。以后改成 uv workspace，只需替换登记函数和节点模板，节点代码的导入名不变。

## 风险

- 所有节点共用一个环境，节点越界导入只能靠契约检查和评审发现，各语言都一样
- `hatchling` 用作目标项目的构建后端，版本约束跟随 0011
