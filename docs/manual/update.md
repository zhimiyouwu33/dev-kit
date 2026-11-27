# 更新已安装的 Kit

- 状态：有效
- 更新：2026-11-27

从 v0.2.0a5 起可用 `devkit update` 统一更新。a4 已有的 `devkit upgrade` 用于项目模板。先核对实际执行的 `command -v devkit` 与 `devkit --version`。统一更新面向 uv 管理的安装。本机程序、项目模板、宿主配置及区域分别显示更新结果。

## 多个项目共用 CLI

a5 只从当前目录定位一个项目总包并盘点该项目的票据与工作树。从项目外调用时没有项目盘点。多个项目的 `uv tool dir`、`uv tool dir --bin` 与 `command -v devkit` 指向同一安装时，一次替换会影响它们以后从 PATH 启动的进程。安装锁只串行化工具写入。

**执行限制**：先由各项目负责人核对依赖该槽位的项目、工单与真实写者。只要有其他项目仍依赖共享入口，或任何使用方状态未知，就延期共享 CLI 的安装、更新、重试及恢复。只读预览仍可用。`--root`、当前工作树干净、A 项目显示空闲、单独启动控制程序，均不能证明 B 项目安全。直接 `uv tool install --reinstall` 同样会替换共享入口。

在状态不明时保留原槽位和原工单。需使用 a5 做独立工作，可把 wheel 安装到单独虚拟环境，显式调用该环境的程序；避免从中对原槽位执行 `update --yes`、`--resume`、`--restore-cli` 或日志的 `recover.py --apply`。确需单独更新本项目模板时，先预览项目级 `devkit upgrade --dry-run`，沿用该项目已有变更与验收授权。共享宿主配置变更也须核对实际使用方。

恢复执行的条件是所有相关任务已明确接回或结束，或每一项受影响任务已经绑定、实测可独立继续使用兼容的旧环境，并在操作期间协调新派发。发现范围无法核实时继续延期。a5 由负责人执行这项跨项目阻断；程序只检查当前项目。定向运行记录见[验收交接](../handoff/verification.md)。

## 首次使用

旧 CLI 没有 update 入口，或在途任务需保留旧程序时，先把经校验的发布 wheel 安装到独立控制环境。保留现有 PATH 和 uv 工具目录。下面从私有发布页获取 a5，并预览固定版本升级。

```sh
control_dir=$(mktemp -d) &&
  gh release download v0.2.0a5 --repo github.com/zhimiyouwu33/workflow-kit --dir "$control_dir" &&
  (cd "$control_dir" && shasum -a 256 -c SHA256SUMS) &&
  uv venv --python 3.12 "$control_dir/venv" &&
  uv pip install --python "$control_dir/venv/bin/python" "$control_dir/devkit-0.2.0a5-py3-none-any.whl" &&
  repo_url=https://github.com/zhimiyouwu33/workflow-kit.git &&
  pin=$(git ls-remote --exit-code "$repo_url" 'refs/tags/v0.2.0a5^{}' | cut -f1) &&
  test -n "$pin" &&
  wheel_sha=$(awk '$2 == "devkit-0.2.0a5-py3-none-any.whl" {print $1}' "$control_dir/SHA256SUMS") &&
  "$control_dir/venv/bin/devkit" update --channel fixed --git-url "$repo_url" --commit "$pin" \
    --wheel "$control_dir/devkit-0.2.0a5-py3-none-any.whl" --sha256 "$wheel_sha"
```

默认只预览。从项目外调用针对本机，在已接入项目的子目录或区域工作树内调用时再核总包与各区。审阅后，在同一命令加 `--apply` 进行一次确认。对已获准执行的非交互环境可使用 `--yes`。安装后从新进程再运行 `command -v devkit` 和 `devkit --version`。

首次选择 `stable`、`experimental` 或 `fixed`。其中 `experimental` 跟踪官方仓库指定的开发分支头，可能包含尚未发布的提交。a5 没有自动选择“最新已发布预发布版”的线路；只装某次实验发布时，使用上面的 `fixed`，以发布标签解引用所得提交和校验过的 wheel 固定身份。稳定线路通过已登录的 GitHub CLI 读取官方最新正式 Release，再把发布标签解析为完整提交，实验线路默认跟随 `feat/wk-design-01`，也可用 `--channel experimental --experimental-ref refs/heads/分支名` 明确选择并保存官方分支，固定来源绑定完整 Git 提交或经校验的 wheel。以后直接运行 `devkit update` 查看已选线路。切换来源需明确确认。固定 wheel 应同时提供 `--wheel`、`--sha256`、`--git-url` 和 `--commit`。执行前逐文件比对源码与包，只有摘要时可预览。

## 在途保护与恢复

未拆分项目直接复用三方合并。已拆分项目先核对当前总包、已派票、工作树和引用，仅推进已确认空闲且可从获准公共基线快进的区域。保留未提交、未合并与状态未知的工作。工单仍用获派时的程序、SPEC、契约和验证依据。旧程序已绑定到独立安装时可按计划提供 `--old-cli <绝对路径>`。否则共享阶段按实际影响延期。

人工合并、验证失败或用户定制需要处理时，按中文诊断查看阶段日志。修复后运行 `devkit update --resume <日志> --apply`，按日志内同一个目标重试。需还原时分别预览 `devkit update --restore-template <日志>` 与 `devkit update --restore-cli <日志>`，核准后加 `--apply` 或 `--yes`。已经形成提交的模板变更按 Git 历史审阅。启动器损坏时用独立 Python 运行同一日志目录下的 `python3 recover.py --apply`。产品功能回退沿用项目原有流程。

共享角色与 hook 的变化会影响新会话。保留当前任务现场，完成接回后再按需要启动新会话核实规范、技能、模型与权限。区域接手和双票步骤见[协作指南](continuity.md)。

Codex 0.172.0 的隔离实测中，首次安装的两个 hook 先显示待审阅。进入当前宿主的 hook 审阅页，核对命令和路径，再信任选定项。重新启动会话后，开头可见“项目简报，由 hook 自动注入”。信任由宿主和用户管理。
