# 更新已安装的 Kit

- 状态：有效
- 更新：2026-11-27

本地后续候选提供 `devkit update`；已发布的 a4 使用 `devkit upgrade` 更新项目模板。先核对实际执行的 `command -v devkit` 与 `devkit --version`。统一更新面向 uv 管理的安装。本机程序、项目模板、宿主配置及区域分别显示更新结果。

## 首次使用

旧 CLI 没有 update 入口时，可以将经过校验的候选 wheel 装到单独的控制环境。保留原 PATH 和 uv 的工具目录，使控制程序能找到真正要更新的旧安装。示例中的 wheel、仓库及完整提交取自本次交付。

```sh
control_dir=$(mktemp -d)
uv venv --python 3.12 "$control_dir/venv"
uv pip install --python "$control_dir/venv/bin/python" /绝对路径/候选.whl
"$control_dir/venv/bin/devkit" update --channel fixed --git-url file:///绝对路径/Kit仓库 --commit <完整提交>
```

默认只预览。从项目外调用针对本机，在已接入项目的子目录或区域工作树内调用时再核总包与各区。审阅后，在同一命令加 `--apply` 进行一次确认。对已获准执行的非交互环境可使用 `--yes`。安装后从新进程再运行 `command -v devkit` 和 `devkit --version`。

首次选择 `stable`、`experimental` 或 `fixed`。稳定线路通过已登录的 GitHub CLI 读取官方最新正式 Release，再把发布标签解析为完整提交，实验线路默认跟随 `feat/wk-design-01`，也可用 `--channel experimental --experimental-ref refs/heads/分支名` 明确选择并保存官方分支，固定来源绑定完整 Git 提交或经校验的 wheel。以后直接运行 `devkit update` 查看已选线路。切换来源需明确确认。固定 wheel 应同时提供 `--wheel`、`--sha256`、`--git-url` 和 `--commit`。执行前逐文件比对源码与包，只有摘要时可预览。

## 在途保护与恢复

未拆分项目直接复用三方合并。已拆分项目先核对当前总包、已派票、工作树和引用，仅推进已确认空闲且可从获准公共基线快进的区域。保留未提交、未合并与状态未知的工作。工单仍用获派时的程序、SPEC、契约和验证依据。旧程序已绑定到独立安装时可按计划提供 `--old-cli <绝对路径>`。否则共享阶段按实际影响延期。

人工合并、验证失败或用户定制需要处理时，按中文诊断查看阶段日志。修复后运行 `devkit update --resume <日志> --apply`，按日志内同一个目标重试。需还原时分别预览 `devkit update --restore-template <日志>` 与 `devkit update --restore-cli <日志>`，核准后加 `--apply` 或 `--yes`。已经形成提交的模板变更按 Git 历史审阅。启动器损坏时用独立 Python 运行同一日志目录下的 `python3 recover.py --apply`。产品功能回退沿用项目原有流程。

共享角色与 hook 的变化会影响新会话。保留当前任务现场，完成接回后再按需要启动新会话核实规范、技能、模型与权限。区域接手和双票步骤见[协作指南](continuity.md)。

Codex 0.172.0 的隔离实测中，首次安装的两个 hook 先显示待审阅。进入当前宿主的 hook 审阅页，核对命令和路径，再信任选定项。重新启动会话后，开头可见“项目简报，由 hook 自动注入”。信任由宿主和用户管理。
