# 0012. 选型：依赖锁定与漂移检查

- 状态：已采纳
- 日期：2026-11-24
- 调研日期：2026-11-24（检索与实测由 `researcher` 完成，总包审定）
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-24 确认
- 影响节点：本项目根；Python 语言模板（Phase 4）

## 结论

选 `uv`（成品工具）：`uv.lock` 作锁文件，`uv lock --check` 拦截锁文件过期（K11），`uv sync --check` 检查环境漂移（K12），开发环境用 `uv sync` 建立。

## 候选对比

| 维度 | uv | pip-tools | pip（pylock.toml） | PDM | Poetry |
|---|---|---|---|---|---|
| 最新发布 | 0.13.10，2026-11-24 | 7.7.0，2026-11-16 | 26.3，2026-11-02 | 2.29.7，2026-11-06 | 2.5.2，2026-11-21 |
| 许可证 | MIT 或 Apache-2.0 | BSD-3-Clause | MIT | MIT | MIT |
| 锁文件过期检查 | `uv lock --check`，过期退出码 1（实测，`--offline` 可用） | 无原生检查 | 无 | `pdm lock --check` | `poetry check --lock` |
| 环境漂移检查 | `uv sync --check`，漂移退出码 1（实测） | 只能同步，不能只检查 | 无 | 只有 `--dry-run` | 无 |
| 来源 | https://docs.astral.sh/uv/concepts/projects/sync/ | https://pypi.org/pypi/pip-tools/json | https://pip.pypa.io/en/stable/cli/pip_lock/ | https://pdm-project.org/latest/reference/cli/ | https://python-poetry.org/docs/cli/ |

## 为什么不选其他

| 候选 | 否决理由 |
|---|---|
| pip-tools | 没有「只检查不改动」的命令 |
| pip 锁定 | 官方标为实验性，且没有过期检查 |
| PDM、Poetry | 检查能力不如 uv 完整；本机未安装 |

## 隔离与替换

锁定与检查只经过 `deps_check`（或 Phase 1 后的 `devkit` 命令）里的一个函数调用 `uv`；换工具只改这一处。Node 模板对应 `npm ci` 与 `pnpm install --frozen-lockfile`。

## 风险

- 开发者和 CI 都需要先装 `uv`，`doctor` 要检查
- 本机 uv 是 0.11.13，最新 0.13.10 上的 `--check` 行为未实测；CI 固定 uv 版本
- `uv.lock` 不是 PEP 751 标准格式；若以后要求标准格式，改为导出 `pylock.toml` 后比对
