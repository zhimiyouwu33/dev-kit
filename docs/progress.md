# 进度

- 状态：有效
- 更新：2026-11-24
- 维护：接手 Agent 每次会话结束前覆盖更新，保持在 60 行以内；历史细节写进 git 提交信息

## 当前阶段

Phase 1 可安装的命令行骨架：规划中。Phase 0 已完成（用户 2026-11-24 确认）；Phase 1 计划与协作方式待用户确认。

## 阶段状态

| 阶段 | 状态 |
|---|---|
| Phase 0 接手与验证 | 已完成 |
| Phase 1 可安装的命令行骨架 | 规划中 |
| Phase 2 至 Phase 6 | 未开始 |

## 下一步（Phase 0 任务清单，用户 2026-11-24 确认）

1. 已完成：测试框架选型，采纳 `pytest`（ADR 0008）
2. 已完成：6 组沙箱步骤写成 `tests/`，Python 3.12 与 3.14 上通过
3. 已完成：`run_tests.py` 与 `tester` 子 Agent。实测：全部通过时 tester 回传 5 行，自身耗 9.8k token（低档），直接跑脚本更省；排查失败时才值得派 tester
4. 已完成：未验证清单 8 项与 Codex 子 Agent、重名、用户级 hooks 均已实测（见 `compatibility.md`）。已写入用户级 `~/.codex/hooks.json`（备份 `hooks.json.20261124-devkit-probe.bak`）与 `~/.codex/agents/devkit-tester.toml`。只差会话简报 hook 信任后复测
5. 已完成：B2 现状标注、`githooks/pre-commit` 去掉 `|| true`、文档日期
6. 已完成：核心流程试点走完全流程，16 个卡点与 token 对比见 `docs/design/pilot-findings.md`；回退语义 ADR 0010（提议）
7. 已完成：升级引擎选型，采纳自研编排加 `git merge-file`（ADR 0009）；Phase 2 需加「禁止提交冲突标记」检查
8. 已完成：依赖台账检查 `deps_check.py`（K10），已接入提交前检查与 `scripts/check.sh`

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
| C1 | 协作约定：Opus 设计审查并负责提交合并，Sonnet 按任务包施工，Phase 1 只用 Claude；远程是 GitHub 私有仓库 `zhimiyouwu33/workflow-kit`（已有 `archive/v1` 分支，推送方式待定） |

## 阻塞与待裁决

- Phase 1 计划与协作方式（Opus 设计审核、Sonnet 施工）待用户确认
- Q13（`adopt` 与已有入口文件冲突）Phase 2 前答复
