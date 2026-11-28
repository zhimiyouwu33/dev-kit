# 技术选型台账

- 状态：有效
- 更新：2026-11-27

这里是全项目所有技术选型的唯一登记处。每一行对应 `docs/decisions/` 或节点 `decisions/` 里的一份选型 ADR，详细理由在 ADR 里，这里只放结论，方便一眼看全。

## 原则：复用优先

按这个阶梯从上往下选，选到能满足需求的最上面一级为止：

1. 直接使用现成的成品或服务
2. 采用成熟的库或框架
3. 采用并在外面包一层适配，隔离替换成本
4. fork 或改造现有项目
5. 自研，且必须在下面「自研清单」里写明理由

## 已选型

| 能力 | 选择 | 类型 | 版本约束 | 许可证 | 采用节点 | 决策 | 状态 | 复检日期 |
|---|---|---|---|---|---|---|---|---|
| 可移交上游资产 | Kit 收件 ZIP 校验、Python 标准库与已有项目锁 | 最小适配 | 格式 1 | 沿用 Kit/PSF | 项目总包 | 0031-select-upstream-assets | 已采纳 | 2027-02-26 |
| 任务安排与测试选择 | Kit 工单、固定角色、Git、pytest、node:test | 复用及方法借鉴 | 项目已有版本 | 沿用原登记 | 总包与任意区域 | 0030-select-execution | 已采纳 | 2027-02-25 |
| Markdown 图离线渲染 | Mermaid CLI | 外部 CLI | 11.12.0（试点） | MIT | 可选绘图工具 | 0007、0022 | 已采纳 | 2027-02-24 |
| 离线交互图（专职角色试点） | Archify | 外部 CLI | 3.3.2 固定提交 | Apache-2.0 与第三方声明 | 可选绘图工具 | 0022-select-diagram-renderer | 已采纳 | 2027-02-24 |
| 测试框架（仅开发依赖） | `pytest` | 库 | `>=9.2,<10` | MIT（未核实） | 本项目根 | 0008-select-test-framework | 已采纳 | 2027-02-22 |
| 模板升级引擎 | 自研编排加 `git merge-file` | 自研 | git 命令行 | git 为 GPL-2.0，仅作外部命令（未核实） | 本项目根 | 0009-select-upgrade-engine | 已采纳 | 2027-02-22 |
| Python 源码边界 | Import Linter 与 Grimp | 项目开发工具 | 2.17、3.20 | BSD-2-Clause | 获准的 Python 试点 | 0027-select-import-checks | 已采纳 | 2027-02-26 |
| TS 导入边界 | 项目已有 Biome | 项目开发工具 | 2.6.9（试点） | MIT 或 Apache-2.0 | 获准的 JS/TS 试点 | 0027-select-import-checks | 已采纳 | 2027-02-26 |
| 资料收件与历史恢复 | Kit research-digest、Brownfield 及定向追溯参考 | 既有工具和方法借鉴 | 固定原件见 ADR 0029 | DiUS MIT，采用方法 | Kit 与接入区 | 0029-select-curation | 已采纳 | 2027-02-25 |
| 专业工程技能 | Matt Pocock skills | 成品 | v1.3.2 | MIT | Kit 和项目宿主 | 0025-select-engineering-skills | 已采纳 | 2027-02-26 |
| 构建后端（构建期） | `hatchling` | 库 | `>=1.33,<2` | MIT | 本项目根 | 0011-select-build-backend | 已采纳 | 2027-02-22 |
| 单文件分发 | 标准库 `zipapp` | 库 | 随 Python | PSF | 本项目根 | 0011-select-build-backend | 已采纳 | 2027-02-22 |
| 依赖锁定与漂移检查 | `uv` | 成品 | CI 固定版本 | MIT 或 Apache-2.0 | 本项目根；Python 模板 | 0012-select-lock-tool | 已采纳 | 2027-02-22 |
| 格式化与静态检查（开发依赖） | `ruff` | 库 | `>=0.17,<0.18` | MIT | 本项目根 | 0013-select-lint-format | 已采纳 | 2027-02-22 |
| 命令行解析 | 标准库 `argparse` | 库 | 随 Python | PSF | 本项目根 | 0014-select-cli-parser | 已采纳 | 2027-02-22 |
| 反馈提交 | GitHub Issues 与可选 gh CLI | 成品 | 使用已有认证 | 服务条款／MIT | 已批准反馈的发送器 | 0024-select-feedback | 已采纳 | 2027-02-24 |
| 持续集成 | GitHub Actions 加 `astral-sh/setup-uv` | 成品 | 动作按 commit SHA 固定 | 服务条款 | 本项目根 | 0015-select-ci | 已采纳 | 2027-02-22 |
| Python 模板节点布局 | 单根项目，`hatchling` 包列表可编辑安装 | 库 | 跟随 0011 | MIT | Python 模板 | 0019-select-python-template | 已采纳 | 2027-02-23 |
| Python 模板测试与检查 | `pytest`（importlib 模式）、`ruff`、`uv`、`setup-uv` | 库、成品 | 跟随 0008、0012、0013、0015 | 见各 ADR | Python 模板 | 0019-select-python-template | 已采纳 | 2027-02-23 |
| Node 模板包管理 | `npm` workspaces | 成品 | 随 Node 24 及以上 | Artistic-2.0（未核实） | Node 模板 | 0020-select-node-template | 已采纳 | 2027-02-23 |
| Node 模板测试 | 内置 `node:test`（JUnit 报告器） | 成品 | 随 Node 24 及以上 | MIT（未核实） | Node 模板 | 0020-select-node-template | 已采纳 | 2027-02-23 |
| Node 模板类型检查（开发依赖） | `typescript` | 库 | `^7` | Apache-2.0（未核实） | Node 模板 | 0020-select-node-template | 已采纳 | 2027-02-23 |
| Node 模板类型声明（开发依赖） | `@types/node` | 库 | `^24` | MIT（未核实） | Node 模板 | 0020-select-node-template | 已采纳 | 2027-02-23 |
| Node 模板格式化与静态检查（开发依赖） | `@biomejs/biome` | 库 | `^2.6` | MIT 或 Apache-2.0（未核实） | Node 模板 | 0020-select-node-template | 已采纳 | 2027-02-23 |
| Node 模板 CI | `actions/setup-node` | 成品 | 按 commit SHA 固定（v7.1.0） | MIT（未核实） | Node 模板 | 0020-select-node-template | 已采纳 | 2027-02-23 |

类型取：成品、库、框架、脚手架、自研。

## 自研清单

只有在没有合格候选、或集成成本高于自研时，才允许自研，并写明理由和日后替换的条件。

| 能力 | 理由 | 日后替换的条件 | 决策 |
|---|---|---|---|
| 模板升级编排 | 三类文件与「不静默覆盖」规则现成工具只能近似表达；模板是包数据、离线可用；合并算法复用 git | 模板需要交互式问卷或大量条件渲染，或改为独立打 tag 的 git 模板仓库时重新评估 Copier | 0009-select-upgrade-engine |

## 已否决的候选

记录否决理由，避免以后重复调研。

| 能力 | 候选 | 否决理由 | 日期 |
|---|---|---|---|
| 测试影响分析 | pytest-testmon 作为唯一选测依据，或为此引入 Nx | 模板反例真实漏选，Kit 无 Nx 图。保留项目现有工具作辅助，诊断技能待有独立增益再登记，见 ADR 0030 | 2026-11-27 |
| 测试框架 | 标准库 `unittest` | 无机器可读结果，要自研结果格式 | 2026-11-24 |
| 测试框架 | `nose2` | 能力是 `pytest` 的子集，还需额外配置 | 2026-11-24 |
| 模板升级引擎 | Copier | 最佳更新路径要求打 tag 的模板 git 仓库，与包数据、离线冲突；依赖链进入 `.pyz` | 2026-11-24 |
| 模板升级引擎 | cruft | 2024-12-25 后无发布；冲突只出 `.rej`；绑定 Cookiecutter | 2026-11-24 |
| 构建后端 | setuptools | glob 不匹配点文件，点目录配置后仍缺失（实测） | 2026-11-24 |
| 构建后端 | flit-core、uv_build | 可用，但配置能力弱或仍是 0.x | 2026-11-24 |
| 单文件分发 | shiv、pex | 为打包第三方依赖而生，零依赖场景不需要 | 2026-11-24 |
| 依赖锁定 | pip-tools、pip 锁定、PDM、Poetry | 缺少「只检查不改动」的过期或漂移检查，或仍是实验性 | 2026-11-24 |
| 格式化与静态检查 | black 加 flake8 加 isort | 与 ruff 能力重叠，配置多三倍 | 2026-11-24 |
| 命令行解析 | click、typer | 引入运行时依赖 | 2026-11-24 |
| Python 模板节点布局 | uv workspace | 子节点放在父成员目录内时无法锁定（实测）；普通 `uv sync` 会卸掉成员包 | 2026-11-25 |
| Python 模板节点布局 | 只用 pytest `pythonpath` | 节点代码离开 pytest 无法导入，外壳节点不能运行 | 2026-11-25 |
| Node 模板包管理 | pnpm、yarn | Node 25 起不再随发行版提供 corepack，需另外安装 | 2026-11-25 |
| Node 模板测试 | vitest、jest | 多一个依赖；`node:test` 已满足需要（未做功能对比） | 2026-11-25 |
| Node 模板语言 | JavaScript 加 JSDoc | 契约接口没有类型检查 | 2026-11-25 |
| Node 模板格式化与静态检查 | Prettier 加 ESLint、oxlint 加 oxfmt | 前者两个工具两套配置；后者 oxfmt 仍在 beta（2026-02） | 2026-11-25 |

## 复检规则

- 每条选型有复检日期，默认 90 天，或所选项目发布大版本时
- 复检时重新核对：是否仍在维护、许可证是否变化、是否出现严重漏洞、是否有更合适的替代
