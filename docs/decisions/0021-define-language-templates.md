# 0021. 语言模板的叠加、登记与升级

- 状态：已采纳
- 日期：2026-11-25
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-25 确认
- 依据：需求 K6、H3、C3；ADR 0005、0016、0017、0019、0020；试点卡点 X1 到 X3

## 背景与问题

现有模板与语言无关：`init` 生成的项目没有依赖管理、测试和格式化配置，节点间怎么导入也没有约定。语言模板要同时满足三件事：`init` 生成后能直接跑测试；`node add` 自动完成登记；`upgrade` 之后语言相关文件仍按 ADR 0017 的三类规则处理。

## 决策

1. **叠加**：包内模板分两层。`templates/project/` 是与语言无关的底座，`templates/lang/<语言>/` 是语言叠加层，叠加层的文件按同一路径覆盖底座。`init --lang python|node` 先复制底座，再复制叠加层；不带 `--lang` 时和现在一样，不加叠加层
2. **项目标识**：`init` 新增 `--slug`，限小写字母、数字、短横线，用于包名与导入名。默认从目录名推出，推不出（比如目录名是中文）就要求显式给出
3. **清单**：`.devkit/manifest.json` 的 `options` 记录 `lang` 与 `slug`。`upgrade` 和 `adopt` 读取这两项，用同样的底座加叠加层生成目标文件，三类规则不变
4. **文件分类**：
   - 根 `pyproject.toml`、`package.json`、锁文件归 scaffold：生成后归用户，`node add` 也会改它们
   - CI 工作流、`biome.json`、`tsconfig.json` 归 merge
   - 叠加层带来的节点模板文件随 `modules/_node-template/`，同为 scaffold
5. **节点登记**：`node add` 复制项目里的 `_node-template`，渲染新增的 `{{包名}}` 与 `{{包路径}}` 占位符（目录名中的占位符也渲染），然后按清单里的 `lang` 调用登记函数：
   - Python：在根 `pyproject.toml` 的 `packages` 列表追加节点包，再运行 `uv sync`
   - Node：在根 `package.json` 的 `workspaces` 列表追加节点路径，再运行 `npm install --package-lock-only --offline`
   - 登记函数只改模板自己写出的列表段落；找不到这一段就报错，不猜测用户改过的格式
6. **工具链脚本**（运行时，ADR 0016）：
   - `run_tests.py` 按根目录的清单文件判断语言：Python 用 `uv run pytest`；Node 用 `node --test` 加 JUnit 报告器，把 `-- modules/<节点>` 转成该节点的测试文件 glob
   - JUnit 解析兼容 `node:test` 的输出结构
   - `deps_check` 的 D003 扩展到 npm，用 `npm ci --dry-run --offline` 检查
   - `doctor` 与 `envcheck` 检查所选语言要用的命令行工具
7. **根命令占位符**：叠加层带根 `AGENTS.md` 的命令（安装、测试、构建、检查），解决 X1 的剩余部分
8. **契约样例**（C3）：节点模板带一个可运行的样例，包括提供方接口、fake 和用 fake 的测试，生成后直接通过

## 不做

- 一个项目同时用两种语言
- `adopt` 时给已有项目加语言叠加层：已有项目自带工具链，只做底座

## 后果

- 新增语言只需加一个叠加层和一个登记函数，不改底座
- 语言相关文件的升级依赖清单里记录的 `lang`；如果用户手工改成另一种语言，`doctor` 会报出清单与实际不一致
