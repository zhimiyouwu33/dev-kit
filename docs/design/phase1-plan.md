# Phase 1 计划：可安装的命令行骨架

- 状态：有效（用户 2026-11-24 确认；7 个任务包已完成，CI 待推送验证）
- 更新：2026-11-24
- 负责：总包；任务包按 `AGENTS.md` 协作约定交给 `coder` 施工

## 结论

把种子脚本重构成 `src/devkit/` 包，提供 `devkit` 命令；检查脚本按 ADR 0016 单一源码、复制进目标项目运行。共 7 个任务包，P1 先做，P2 到 P4 可并行，P5 到 P7 在其后。退出标准见 `docs/roadmap.md`，CI 一项在阶段结束推送后验证。

## 包结构

```
src/devkit/
  __init__.py            版本号单一来源
  __main__.py  cli.py    argparse 入口；子命令自动注册
  commands/<名>.py       每个子命令一个模块：register(subparsers)、run(args) -> int
  runtime/               只用标准库、可单文件运行，会被复制进目标项目（ADR 0016）
    docs_lint*.py  treelib.py  tree_to_mermaid.py  spawn.py  session_brief.py  run_tests.py  deps_check.py  gen_adapters*.py
  core/                  只在包内使用：project（定位根目录）、codex_user（写用户级配置）、vendor、init、manifest
  templates/project/     由种子整理而来的项目模板（不含 toolkit/scripts，运行时另行复制）
```

子命令自动注册：`cli.py` 遍历 `commands/` 包，所以并行的任务包不会同时改 `cli.py`。每个文件不超过 250 行。

测试夹具把 `runtime/` 里已迁移的脚本覆盖到种子副本的 `toolkit/scripts/`，已有测试因此检验新代码。P5 之前，每个任务包合并时由总包把迁移后的脚本同步到本项目的 `toolkit/scripts/`，本项目的 hook 与提交前检查随即使用新代码。

## 任务包

| 包 | 内容 | 施工 | 依赖 | 验收 |
|---|---|---|---|---|
| P1 | `pyproject.toml`（hatchling、版本、`uv` 依赖组含 `pytest` 与 `ruff`、ruff 配置）、`uv.lock`、`cli.py` 与自动注册、`devkit --version` | coder | 无 | `uv build` 出轮子与源码包；临时环境里安装后 `devkit --version` 可用；测试检查轮子含模板目录全部点文件；`ruff check`、`ruff format --check` 通过；原有 41 项测试通过 |
| P2 | `docs_lint` 迁入 `runtime/`，拆成不超过 250 行的文件；`devkit lint [--hook] [--strict]` | coder | P1 | 规则编号与输出不变；原有检查测试同时对脚本和命令通过 |
| P3 | `treelib`、`tree_to_mermaid`、`spawn`、`session_brief`、`run_tests`、`deps_check` 迁入 `runtime/`，各配子命令；派发提示补齐试点卡点 X5 到 X7 | coder | P1 | 原有测试通过；新增测试覆盖启动提示含提交规则、启动目录、契约清单、测试命令与仓库根绝对路径 |
| P4 | `gen_adapters` 迁入 `runtime/`（提交前检查要用它，必须随项目运行），配 `devkit gen [--check]`：技能与子 Agent 名加 `devkit-` 前缀；生成 Codex 子 Agent 与用户级 hooks 片段到 `toolkit/generated/`；`devkit gen --install-user` 追加到 `~/.codex/`（只追加到末尾，带 `devkit-hook-form` 标记，写前需 `--yes`） | coder | P1 | 生成物测试；`--install-user` 在临时 HOME 下测试，重复执行幂等，不改动已有条目 |
| P5 | `devkit vendor [--check]`（ADR 0016）与最小的 `devkit init <目录> --name <名>`：模板加运行时副本、替换占位符、写 `.devkit/manifest.json` | 总包定接口，coder 实现 | P2、P3、P4 | 黄金文件测试；`init` 的结果通过 `lint`、`gen --check`、`deps_check`；本项目 `devkit vendor --check` 通过 |
| P6 | `scripts/dev-setup.sh`（`uv sync`、启用 hooks、检查与测试）与 `.github/workflows/ci.yml`（Linux 与 macOS 各跑 Python 3.12、3.14 的测试，格式检查只在 Linux） | coder | P1 | 在全新克隆里按 README 走通；CI 在推送后通过 |
| P7 | K11 与 K12：`deps_check` 增加 `uv lock --check`；`run_tests` 与会话简报在有 `uv.lock` 时检查 `uv sync --check`，漂移时给出修复命令 | coder | P3 | 「改清单不改锁」被拦截、环境缺包被提示，各有离线测试 |

## 总包在每个包上的工作

1. 写任务包（目标、允许改的文件、接口、验收测试、命令、不做什么），交 `coder`
2. 交回后用 `run_tests.py` 或 `tester` 跑测试，审改动，提交
3. 失败两次的包收回重拆；阶段结束时汇报，经确认后推送并验证 CI

## 不在 Phase 1 内

`upgrade`、`adopt`、`doctor`（Phase 2）；`release`、`rollback` 等流程命令（Phase 3）；语言模板（Phase 4）。
