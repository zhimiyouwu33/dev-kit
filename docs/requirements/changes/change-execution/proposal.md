# 任务执行方式与精准测试

- 状态：有效
- 更新：2026-11-27
- 负责：Kit 总包

WK-EXECUTION-QUALITY-01 让总包和任意区域在拆票后说清楚谁来做、哪些工作适合连续处理、在哪个结果上交接，以及怎样验证。用户可按原授权开始工作。涉及新增权限、预算、施工并发或重大取舍时再作决定。手册影响为用户手册和 Agent 说明书。

## 接手与写域

GitHub 的 upstream/feat/wk-design-01 与原 checkout 的 HEAD 均为 `5640e43aa86a25d0d7f3134c7cb68d3cee703270`。非浅历史共 181 个可达提交，根为 a650086。a6 产品 e936a00 → a3cb9e5 → 6a1bb94 → 547d148 → 8bfcf59 → f541776 → 3afe02b → c239c57 → a7 产品 `8c519885bd9480ee0599ad478f389cd217ced9ae` → 5640e43。最后一步只改说明、进度、验收和交接。可用 `git rev-list --parents 5640e43` 核全链。

原树 wk-a5-closeout 在 change/toolkit/add-curation，含未跟踪项的 git status 为空。origin 是本机副本，upstream 才是 GitHub。Orca 的原路径登记一个 working 的 a7 收口终端，未取得移交。原范围保留给发布维护者。本包由总包在同一 Git 公共目录下的 wk-execution-quality、change/toolkit/change-execution 独立接回。正式接回前重新核 upstream 后继及写者。只在隔离环境使用本包 CLI。

## 继承与缺口

| 入口 | 现有事实 | 本轮差额 |
|---|---|---|
| split、节点树模板 | 已有按变化原因、接口和契约划界；自检仍要求一页，细拆判据仍以页数、关注点、会话容量任一项触发 | 去掉冲突的判据，保留真正可维护、可独立交付的边界 |
| change-intake、spawn、brief、handoff | 已能用纵切父子票、前置结果、固定基点、允许路径和接回人；spawn 仍建议每个节点启动独立会话 | 在既有 tasks 写执行建议，投影至当前会话的派发/接手入口；小修走短路径 |
| 双票、accept、integrate、release、rollback | 停工移交、资源互斥、指定用例、区域/主线接回与发布清单已有实现及历史旅程 | 核普通定向路径与原强制门禁的各自调用方，最终候选验证旧票接回、发布和前进回退 |
| 工程规范、tester、run_tests、devkit test | a7 已支持程序直接出摘要；角色提示仍写无范围跑全量，角色描述还要求主会话不得直接跑。范围为空与明确选择后未命中的退出状态也会混同 | 改各生产入口与宿主投影，对实际影响选范围，保留无参全量与空项目兼容 |
| agents.toml、role、专业技能 | 已能按固定宿主查身份、同档替代与预算，TDD、code-review 已登记。a6 的 suite 已证实由 Luna/high 启动 | 记录推荐和实际派发、子轮执行身份；按需比较诊断方法，复用角色，按原指标衡量成本 |

上轮的 a6 全量 541 项 2122.0 秒，发布专项 12 项 471.9 秒。a7 产品的定向 23 项 92.2 秒；三件制品本轮按原 SHA256SUMS 回读通过。角色核对见原包 roles/report.md。25 次成功冷会话为 7,859,687 输入、其中缓存 6,845,440、输出 50,417；总包、超时及此前对照未计入。历史结论各自保留原需求、环境和受测对象。[上轮验收](../add-curation/acceptance.md) [候选交接](../../../handoff/curation.md)

GitHub 的 a7 CI run 46045553290 结论为 failure，原 annotation 表示账户付款或额度导致 job 未启动。远端矩阵与正式发布分开记录。Q1–Q14 已决。方案 e7838bb 已通过[独立复核](review.md)，所有者已批准本地施工、验证、独审和提交。[远端运行](https://github.com/zhimiyouwu33/workflow-kit/actions/runs/46045553290)

变更按项目现有约定放在 docs/requirements/changes，与其他工作包共享总索引。设计、需求增量与验收各回同一变更单，当前只新增此需求目录；公开接口、安装依赖和软件区域在本阶段均沿用 a7。[需求增量](delta.md) [实施与验收](tasks.md) [方法选型](../../../decisions/0030-select-execution.md)
