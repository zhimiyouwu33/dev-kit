# 进度

- 状态：有效
- 更新：2026-11-25
- 维护：接手 Agent 每次会话结束前覆盖更新，保持在 60 行以内；历史细节写进 git 提交信息

## 当前阶段

Phase 0 到 3 已完成。Phase 4 的四个任务包已在本地完成，Python 和 Node 试点都已交接并集成。结果见[语言模板验收记录](design/phase4-plan.md#本地验收结果)。远端 `main` 最近通过 CI 的提交为 Phase 3 的 `a138aa3`，Phase 4 待用户确认推送。

## 阶段状态

| 阶段 | 状态 |
|---|---|
| Phase 0 接手与验证 | 已完成（`docs/design/pilot-findings.md`） |
| Phase 1 可安装的命令行骨架 | 已完成 |
| Phase 2 清单与升级 | 已完成 |
| Phase 3 git 助手与全流程命令 | 已完成，含收尾包（`docs/design/flow-acceptance.md`） |
| Phase 4 语言模板 | 本地验收通过，待推送并核对 CI |
| Phase 5 至 Phase 6 | 未开始 |

## 恢复工作时

1. 读 `AGENTS.md` 与本文件，核对当前分支、待推送提交和远端 `main`。新环境用 `bash scripts/dev-setup.sh` 建立并验证。
2. 用户确认推送后，核对同一提交的 lint 与四个测试任务。进入 Phase 5 前另行确认。
3. 试点保留在 `~/devkit-pilot/`、`~/devkit-pilot-p3/`、`~/devkit-pilot-p4-py/` 与 `~/devkit-pilot-p4-node/`。

## 主要决定（详细记录见 git 历史与各 ADR）

| 编号 | 决定 |
|---|---|
| Q2 | 可部署制品只指 devkit 自身（轮子、源码包、`devkit.pyz`）；目标项目由 devkit 管到 `release.lock`、tag、变更记录与人工确认，构建部署交给语言模板的 CI |
| Q3、Q4 | 支持 Linux 与 macOS，Windows 以后做；最低 Python 3.12 |
| Q5、Q6、Q7 | 本地构建安装或 GitHub 私有仓库发布，不上 PyPI；许可证公开前再定 |
| R3 | ADR 0005 收窄：目标项目内的脚本与 hook 零依赖；`devkit` 命令可以有依赖；Phase 1 前对升级引擎选型 |
| R4 | 回退语义在试点后出 ADR 草案；定案前不做 `release`、`rollback` 命令 |
| T1 | 独立测试 Agent `tester`（F5）：摘要脚本、轻量档子 Agent、规则三层；只读只报告；Phase 0 先做 Claude 端 |
| H1 | Codex hooks 与子 Agent 装在用户级，信任一次（E7，已实测） |
| P0 | ADR 0010 采纳；子 Agent 与技能统一加 `devkit-` 前缀（Q14）；试点目录保留 |
| S1 | Phase 1 选型采纳：hatchling 与 zipapp、uv、ruff、argparse、GitHub Actions（ADR 0011 到 0015）；推送在阶段结束时批量进行，推前询问 |
| N1 | 新需求设计（用户 2026-11-24 确认）：git 助手三层（脚本、低档模型只写提交信息、对外操作人工批准），节点不提交、审查后由助手提交，放 Phase 3 第一项；说明书分用户手册与 Agent 说明书，参考自动生成，`devkit-manual` 为 standard 档、自动加手动；只许手动的技能为 split、spawn、devkit-git 与 Phase 3 流程技能；项目技能不带前缀，devkit 自带技能只能停用 |
| Q13 | `adopt` 不修改已有的 `CLAUDE.md`、`AGENTS.md`：建议版本写到 `.devkit/` 下并报告，用户合并前检查对这两个文件只给警告 |
| C1 | 协作约定：Opus 设计审查并负责提交合并，Sonnet 按任务包施工，Phase 1 只用 Claude；远程是 GitHub 私有仓库 `zhimiyouwu33/workflow-kit`，本地历史推到新分支 `main`，`archive/v1` 不动 |
| L4 | Phase 4 选型（用户 2026-11-25 确认，ADR 0019 到 0021）：Python 用单根项目加 hatchling 包列表；Node 用 npm workspaces、`node:test`、TypeScript（类型剥离加 `tsc`）、Biome，Node 24 及以上；语言叠加层覆盖底座，清单记录 `lang` 与 `slug`；同时施工的子 Agent 一次 1 个 |

## 阻塞与待裁决

- 待用户确认将 Phase 4 推送到远端 `main`。
