# Phase 3 计划：git 助手与全流程命令

- 状态：有效（用户 2026-11-25 确认；6 个任务包已完成）
- 更新：2026-11-25
- 负责：总包；任务包按 `AGENTS.md` 协作约定交给 `coder` 施工

## 结论

先做 git 助手（F8，ADR 0018），再补齐流程里的空白：新增节点、骨架门禁、交接、验收、发布、回退（F4、B2、B4、B6、C2 到 C5，ADR 0010）。最后在一个新的示例项目上，用 Claude 与 Codex 各施工一个节点，走完从 `init` 到回退的全流程，作为退出验证。共 6 个任务包。

## 依赖声明格式

ADR 0010 要求依赖随节点版本化。定为节点 `spec/SPEC.md` 的「依赖」一节，每行一条：

```
- 契约 todo-service ^0.2
```

`^X.Y` 表示同一大版本内不低于 X.Y。拆分树只保留节点级依赖，用于依赖图与拆分规则检查。契约文件头部的「版本」字段是提供方当前版本；破坏性变更必须升大版本，并在契约的变更记录里标「是否破坏兼容：是」（C5）。

## 任务包

| 包 | 内容 | 依赖 | 验收 |
|---|---|---|---|
| P1 | git 助手：`devkit git checkpoint/integrate/sync/tag/push-plan/push/tidy`（ADR 0018）；`githooks/commit-msg` 校验格式；`devkit-git` 技能（只许手动，light） | 无 | 每个动作有临时仓库测试：越界拒绝、提交核实、冲突中止且工作区复原、无强推、`tidy` 不删未合并分支 |
| P2 | `devkit node add <路径> --type <类型> [--deps ...]`：复制节点模板、填占位符、登记拆分树与索引、契约草案（B4）；`devkit skeleton check`：在主线跑全部节点与集成测试，通过时打 tag `skeleton/<短提交号>` 记录（不写文件，避免派发前工作区不干净），`spawn` 在骨架未通过时拒绝（B2、X4） | 无 | 新增领域不改其他节点；骨架未通过时 `spawn` 拒绝，`--force` 可越过并警告 |
| P3 | 契约与依赖检查：解析契约版本与 SPEC 依赖行；`devkit contracts check` 报告不满足的依赖与缺少标记的破坏性变更（C5）；`devkit handoff <节点>` 检查交接文档、变更记录、检查与测试，给出可评审结论 | 无 | 版本不满足、破坏性变更未升大版本各有反例测试 |
| P4 | `devkit release <版本> [--yes]` 与 `devkit rollback <节点> --to <版本> [--yes]`（ADR 0010）：发布写 `release.lock`（含契约版本）并打 tag，回退计算依赖闭包、按 tag 恢复、从目标发布恢复契约与集成测试、写新补丁版本；两者都要求验收已通过，并在执行前打印计划等人确认（Q12） | P1、P3 | 复现试点的回退场景：单独回退提供方被拒并给出闭包；连带回退后与目标发布逐字节一致 |
| P5 | 流程技能：`devkit-kickoff`（A1 四步，standard）、`devkit-add-node`（standard）、`devkit-handoff`（light）、`devkit-accept`（派发前按 SPEC 验收标准生成验收测试草案，standard，T6）、`devkit-integrate`、`devkit-release`、`devkit-rollback`（只许手动，standard）；更新说明书与技能目录 | P1 到 P4 的命令接口 | 技能文本只调用已存在的命令；`devkit gen --check`、`devkit docs --check` 通过 |
| P6 | 全流程验收：新示例项目，`init` 到回退全部用 devkit 命令与技能；`domains` 节点由 Claude、`shells` 节点由 Codex 施工；记录与 Phase 0 试点的对比 | P1 到 P5 | 走完路线图 Phase 3 的退出流程；试点卡点 X1 到 X16 逐条标注已解决或遗留 |

P1、P2、P3 并行；P4 在 P1、P3 之后；P5 在命令接口定下后；P6 最后。

## 不在 Phase 3 内

语言模板（Phase 4）；发布流水线与制品（Phase 5）；用户手册完整内容（Phase 6）。
