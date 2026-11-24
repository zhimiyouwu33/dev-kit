# 目标产品架构：可安装、可升级、可发布

- 状态：草稿（方向已定，细节由接手 Agent 在 Phase 1 与 Phase 2 细化并用 ADR 记录）
- 更新：2026-11-24
- 图见 `component-devkit.mmd`

## 结论

做一个 Python 命令行包 `devkit`。运行时只用标准库，把种子里的脚本重构成包内模块，把模板和技能作为包数据打进去。用户用 `pipx` 或 `uv tool install` 安装，用 `devkit init` 和 `devkit adopt` 把工作流装进项目，用 `devkit upgrade` 升级。本项目用 CI 构建轮子、源码包、单文件可执行包和校验和。

以下选择都是初步倾向，没有做过选型调研。动手前对每一项运行 `select-tech`，用 ADR 定案。

## 初步技术倾向

| 能力 | 倾向 | 理由 |
|---|---|---|
| 命令行解析 | 标准库 `argparse` | 零依赖；命令不多 |
| 模板渲染 | 简单字符串替换 | 占位符是 `{{...}}`，用不到模板引擎 |
| 配置读取 | 标准库 `tomllib` | 需要 Python 3.11 |
| 打包 | `pyproject.toml` 加一个常用构建后端 | 待选型 |
| 测试 | `pytest`（仅开发依赖） | 待选型 |
| 单文件分发 | 标准库 `zipapp` | 零依赖 |
| 格式与静态检查 | 待选型 | |

## 包结构建议

```
devkit/
  pyproject.toml
  src/devkit/
    cli.py  __main__.py
    commands/   init adopt upgrade doctor node change lint gen tree spawn release rollback
    core/       manifest templates merge gitutil lintrules treelib agentscfg
    templates/  由种子整理而来，随包发布
  tests/
  scripts/dev-setup.sh
  .github/workflows/  ci.yml  release.yml
```

种子脚本与新模块的对应：`docs_lint.py` → `core/lintrules.py`，`gen_adapters.py` → `commands/gen.py`，`tree_to_mermaid.py` 与 `treelib.py` → `commands/tree.py`、`core/treelib.py`，`spawn.py` → `commands/spawn.py`，`session_brief.py` → `commands/brief.py`。规则编号（N001、I002 等）保持稳定，因为文档和 hook 回传的错误信息引用它们。

## 清单与文件分类

`devkit init` 在目标项目写 `.devkit/manifest.json`：

```json
{
  "devkit_version": "0.1.0",
  "options": { "agents": ["claude", "codex"], "lang": "python" },
  "files": { "docs/NAMING.md": { "class": "merge", "sha256": "…" } }
}
```

文件分三类：

| 类别 | 含义 | 例 | 升级行为 |
|---|---|---|---|
| managed | 工具拥有 | `.claude/skills/*`、`.agents/skills/*`、`githooks/pre-commit` | 用户没改过就覆盖；改过则不覆盖，写 `.new` 文件并报告 |
| scaffold | 只创建一次，之后归用户 | `AGENTS.md`、`docs/architecture/*`、`docs/tech-stack.md` | 不动 |
| merge | 用户可能扩展 | `docs/NAMING.md`、`docs/STYLE.md`、`.gitignore` | 用保存的基线做三方合并，冲突则停下 |

具体哪个文件属于哪一类，由接手 Agent 在 Phase 2 逐个确定并写进 ADR。

## 升级算法

1. 读取清单，计算新版本模板的文件集合
2. 逐文件按类别处理，规则见上表
3. 结构性变化（重命名、移动）通过 `migrations/<旧版本>-<新版本>` 脚本表达
4. 先生成计划并打印；`--dry-run` 到此为止
5. 执行前把将被改动的文件备份到 `.devkit/backup/<时间戳>/`
6. 执行后更新清单，并运行检查和 `gen --check`

红线：任何情况下不静默覆盖用户改过的内容。

## 命令集

`init`、`adopt`、`upgrade`、`doctor`、`node add`、`change new`、`lint`、`gen`、`tree`、`spawn`、`release`、`rollback`，以及 hook 使用的 `lint --hook` 和 `brief`。

生成的 hook 优先调用 `devkit` 命令（找不到时退回 `python -m devkit`），这样也解决种子里 `python3` 与 `$(git rev-parse …)` 在 Windows 上的问题。

## 开发环境（本项目）

`scripts/dev-setup.sh` 一条命令：创建虚拟环境、以可编辑方式安装、安装开发依赖、启用 git hooks、跑一遍检查和测试。README 里写明克隆后的完整步骤。

## 测试策略

| 层 | 内容 |
|---|---|
| 单元 | 每条 lint 规则一个正例一个反例；树解析；清单与合并 |
| 夹具 | 在临时 git 仓库里测 `spawn`、`release`、`rollback`，参照 `seed-status.md` 里的沙箱步骤 |
| 黄金文件 | `init` 的输出与期望文件树逐文件比对 |
| 升级 | 「用户未改」「用户已改」「双方都改」「结构迁移」四类 |
| 端到端 | 空目录 → `init` → 示例拆分树 → `spawn` → 在 worktree 里改文件 → `lint` 失败再通过 |
| 真实工具 | 在真实 Claude Code 与 Codex 里手动验证 hook 和技能，结果记入 `docs/design/compatibility.md` |

## 发布

- 版本号单一来源，语义化版本，tag 形如 `v0.1.0`
- 打 tag 触发 `release.yml`：运行全部测试，构建轮子、源码包、`devkit.pyz`，生成 `SHA256SUMS`，上传到发布页
- 安装验证：在干净环境里分别用轮子、`pipx install git+地址`、`devkit.pyz` 运行 `devkit init` 并通过检查
- 是否发布到 PyPI 见待确认问题 Q5
