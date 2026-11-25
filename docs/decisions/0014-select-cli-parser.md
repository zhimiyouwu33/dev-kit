# 0014. 选型：命令行解析

- 状态：已采纳
- 日期：2026-11-24
- 调研日期：2026-11-24（检索与实测由 `researcher` 完成，总包审定）
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-24 确认
- 影响节点：本项目根

## 结论

选标准库 `argparse`，保持 `devkit` 运行时零依赖；shell 补全暂不做，需要时自写或评估第三方 `argcomplete`。

## 候选对比

| 维度 | argparse | click | typer |
|---|---|---|---|
| 最新发布 | 随 Python | 8.5.1，2026-11-06 | 0.29.2，2026-11-18 |
| 许可证 | PSF | BSD-3-Clause | MIT |
| 运行时依赖 | 无 | 无（自身是依赖） | pydantic、rich 等 |
| 子命令 | `add_subparsers` | 原生 | 原生 |
| 补全 | 标准库无 | 官方支持 bash、zsh、fish | 未验证 |
| 来源 | https://docs.python.org/3/library/argparse.html | https://click.palletsprojects.com/en/stable/shell-completion/ | PyPI |

## 为什么不选其他

click 与 typer 会给 `devkit` 带来运行时依赖，与 ADR 0009 保持零依赖的取舍冲突；命令只有十几个，argparse 够用。

## 隔离与替换

解析只在 `cli.py`；各命令是普通函数，换解析库只改 `cli.py`。

## 风险

嵌套子命令的帮助排版较粗，类型校验要手写；命令增多后重新评估。
