# 进度

- 状态：有效
- 更新：2026-11-24
- 维护：接手 Agent 每次会话结束前覆盖更新，保持在 60 行以内；历史细节写进 git 提交信息

## 当前阶段

Phase 2 清单与升级：规划中。Phase 1 已完成（用户 2026-11-24 确认）。

## 阶段状态

| 阶段 | 状态 |
|---|---|
| Phase 0 接手与验证 | 已完成 |
| Phase 1 可安装的命令行骨架 | 已完成 |
| Phase 2 清单与升级 | 规划中 |
| Phase 3 至 Phase 6 | 未开始 |

## 下一步（Phase 1，计划见 `docs/design/phase1-plan.md`）

1. 已完成：P1 包骨架；P2 文档检查迁移；P3 其余运行时脚本迁移与派发提示补齐；P4 适配生成器迁移、`devkit-` 前缀与 Codex 用户级安装。施工 Sonnet，审查提交 Opus；审查修正 4 处（其中 Codex `hooks.json` 嵌套层级为严重缺陷）
2. 已完成：P5 `vendor` 与最小 `init`、P6 开发环境脚本与 CI、P7 锁文件与环境漂移检查；审查又修正 3 处（节点模板占位符、未实测的提示、python3 版本检查）
3. 已验证：干净环境装轮子后 `init` 的项目通过全部检查且提交前钩子生效；全新克隆两次运行 `dev-setup.sh` 通过（88 项测试）
4. 已验证：推送 `fbfd1d8` 后 CI 运行 45562996340 全部成功，Linux 与 macOS × Python 3.12、3.14 各 87 项通过；1 项离线 uv 测试因 CI 缓存为空按设计跳过

Phase 0 的 8 项任务已全部完成，细节见 git 历史与 `docs/design/pilot-findings.md`。

## 已确认的决定（2026-11-24 用户答复）

| 编号 | 决定 |
|---|---|
| Q1 | 工作名 `devkit`；包名集中一处定义，Phase 5 前核实重名后再定正式名 |
| Q2 | 可部署制品只指 devkit 自身（轮子、源码包、`devkit.pyz`）；目标项目由 devkit 管到 `release.lock`、tag、变更记录与人工确认，构建部署交给语言模板的 CI |
| Q3、Q4 | 支持 Linux 与 macOS，Windows 以后做；最低 Python 3.12 |
| Q5、Q6、Q7 | 本地构建安装或 GitHub 私有仓库发布，不上 PyPI；许可证公开前再定 |
| Q8、Q9、Q10 | 语言模板 Python 与 Node；本项目先单节点；Codex 用 CLI |
| Q11 | 不做其他工具的具体适配，适配生成器预留扩展点（E6） |
| Q12 | 目标项目在验收后、发布前各设一个人工确认点 |
| R1 | 接手包上移到仓库根；原包 zip 不入库，sha256 `49eed510854b23ab65ec3f2cd253caffa3344a166a0a01a4e991e2e146fc24b4` |
| R2 | Phase 0 增加核心流程的手动试点 |
| R3 | ADR 0005 收窄：目标项目内的脚本与 hook 零依赖；`devkit` 命令可以有依赖；Phase 1 前对升级引擎选型 |
| R4 | 回退语义在试点后出 ADR 草案；定案前不做 `release`、`rollback` 命令 |
| T1 | 独立测试 Agent `tester`（F5）：摘要脚本、轻量档子 Agent、规则三层；只读只报告；Phase 0 先做 Claude 端 |
| T2 | 子 Agent 两家都生成（F6），Codex 端在 Phase 1 实测后做 |
| T3 | 交回模型的输出默认不超过 40 行，超出写文件（非功能需求） |
| T4 | `doctor` 报告与用户全局配置的重名（K4）；是否加前缀见 Q14 |
| T5 | 节点施工 Agent 默认 standard 档，总包 deep（F7） |
| T6 | `accept` 在派发前生成验收测试草案，Phase 3 做（F4） |
| D1 | 依赖维护靠检查不靠记忆：台账登记（K10，Phase 0）、锁文件一致（K11）与环境漂移（K12）放 Phase 1；复检到期与安全扫描暂不做 |
| H1 | Codex hooks 与子 Agent 装在用户级，信任一次（E7，已实测） |
| P0 | ADR 0010 采纳；子 Agent 与技能统一加 `devkit-` 前缀（Q14）；试点目录保留 |
| S1 | Phase 1 选型采纳：hatchling 与 zipapp、uv、ruff、argparse、GitHub Actions（ADR 0011 到 0015）；推送在阶段结束时批量进行，推前询问 |
| N1 | 新需求设计（用户 2026-11-24 确认）：git 助手三层（脚本、低档模型只写提交信息、对外操作人工批准），节点不提交、审查后由助手提交，放 Phase 3 第一项；说明书分用户手册与 Agent 说明书，参考自动生成，`devkit-manual` 为 standard 档、自动加手动；只许手动的技能为 split、spawn、devkit-git 与 Phase 3 流程技能；项目技能不带前缀，devkit 自带技能只能停用 |
| Q13 | `adopt` 不修改已有的 `CLAUDE.md`、`AGENTS.md`：建议版本写到 `.devkit/` 下并报告，用户合并前检查对这两个文件只给警告 |
| C1 | 协作约定：Opus 设计审查并负责提交合并，Sonnet 按任务包施工，Phase 1 只用 Claude；远程是 GitHub 私有仓库 `zhimiyouwu33/workflow-kit`，本地历史推到新分支 `main`，`archive/v1` 不动 |

## 阻塞与待裁决

- Phase 2 计划（`docs/design/phase2-plan.md`）与 ADR 0017 待用户确认
