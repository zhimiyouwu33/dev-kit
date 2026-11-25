# 0011. 选型：构建后端与单文件分发

- 状态：已采纳
- 日期：2026-11-24
- 调研日期：2026-11-24（检索与实测由 `researcher` 完成，总包审定）
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-24 确认
- 影响节点：本项目根

## 结论

构建后端选 `hatchling`（库，构建期依赖）；单文件 `devkit.pyz` 用标准库 `zipapp`，不引入 shiv 或 pex。

## 需求与约束

| 项 | 内容 |
|---|---|
| 必须满足 | 模板作为包数据，含点文件与点目录（`.gitignore`、`.claude/`、`.agents/`），必须进入轮子与源码包；可编辑安装；版本号单一来源 |
| 不需要 | C 扩展；运行时第三方依赖 |

## 候选对比

| 维度 | hatchling | setuptools | flit-core | uv_build |
|---|---|---|---|---|
| 最新发布 | 1.33.0，2026-10-28 | 84.2.1，2026-10-20 | 4.2.0，2026-10-27 | 0.13.10，2026-11-24 |
| 许可证 | MIT | MIT | BSD-3-Clause | MIT 或 Apache-2.0 |
| 点文件与点目录进包（实测） | 零配置全部进入 | 默认都不进；配置后 `.claude/`、`.agents/` 仍缺 | 零配置全部进入（实测的是 3.x） | 零配置全部进入 |
| 动态版本 | 读 `__init__.py` | 支持 | 读 `__version__` | 未核实 |
| 来源 | https://hatch.pypa.io/latest/config/build/ | https://setuptools.pypa.io/en/latest/userguide/datafiles.html | https://flit.pypa.io/en/stable/pyproject_toml.html | https://docs.astral.sh/uv/concepts/build-backend/ |

## 为什么不选其他

| 候选 | 否决理由 |
|---|---|
| setuptools | glob 不匹配点文件，点目录配置后仍缺失 |
| flit-core | 可用，但配置能力弱，4.x 未实测 |
| uv_build | 可用，但仍是 0.x，动态版本写法未核实 |
| shiv、pex | 为打包第三方依赖而生，零依赖场景不需要 |

## 隔离与替换

只在 `pyproject.toml` 的 `[build-system]` 出现；包内用 `importlib.resources` 读模板，与后端无关。

## 风险

- hatchling 默认遵守根 `.gitignore`，被忽略的模板路径会被静默漏掉。P1 加一个测试：构建出的轮子必须包含模板目录的全部文件
- `zipapp` 里的资源不是真实文件，复制模板要走 Traversable 递归或 `as_file()`
