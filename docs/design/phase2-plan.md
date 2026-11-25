# Phase 2 计划：清单、升级、接入与自检

- 状态：有效（用户 2026-11-24 确认；6 个任务包已完成）
- 更新：2026-11-24
- 负责：总包；任务包按 `AGENTS.md` 协作约定交给 `coder` 施工

## 结论

实现 `upgrade`、`adopt`、`doctor`，并把用户新增的两项放进本阶段：技能管理（F10）与说明书框架（F9）。git 助手（F8）是 Phase 3 集成、发布、回退的基础，放在 Phase 3 第一项。文件分类与升级规则见 ADR 0017。共 6 个任务包：P1、P4、P5 先并行，P2、P3、P6 在其后。

## 任务包

| 包 | 内容 | 依赖 | 验收 |
|---|---|---|---|
| P1 | 清单定案：按 ADR 0017 的分类；`init` 为 merge 类文件保存 `.devkit/base/`；清单记录模板版本与选项；`.devkit/backup/` 加入模板 `.gitignore` | 无 | 分类逐条有测试；`init` 后基线文件与模板一致 |
| P2 | `devkit upgrade [--dry-run]`：按 ADR 0017 的表处理，备份、更新清单、复制运行时、生成适配、运行检查；迁移脚本按版本执行；提交前检查拦截 `.new`、`.merge` 与冲突标记 | P1 | 「用户未改」「用户已改」「双方都改（无冲突与有冲突）」「结构迁移」「新版增删文件」各有测试；`--dry-run` 不写任何文件 |
| P3 | `devkit adopt <目录>`：只新建、不改已有文件；冲突文件的建议版本写到 `.devkit/proposed/`；`docs_lint` 对待合并的入口文件只给警告；`devkit adopt --done <路径>` | P1 | 在一个已有仓库里运行后，所有已有文件的哈希不变；待合并期间检查不报 C001 错误，`--done` 后恢复 |
| P4 | `devkit doctor`：检查系统 `python3` 版本（hook 直接调用它）、git、uv、`core.hooksPath`、Claude 项目 hooks、Codex 用户级 hooks 是否安装与已登记信任、运行时副本与适配是否最新、清单版本与已装 devkit 是否一致、环境漂移、devkit 子 Agent 与技能和用户全局配置是否重名（K4）、可选的 `mmdc`；每项给出修复命令；顺带把会话简报里环境检查的超时降到 hook 超时以内 | 无 | 每项检查有正反例测试；输出每行一项，失败项带修复命令 |
| P5 | 技能管理（F10）：`agents.toml` 增加 `source`（devkit 或 project）与 `enabled`；只给 devkit 来源加前缀；只许手动的技能为 Codex 生成 `agents/openai.yaml`（`allow_implicit_invocation: false`）；`devkit skill list/new/enable/disable/remove`，devkit 来源只能停用；生成 `docs/agents/skills.md`（技能目录：名字、触发方式、档位、Claude `/名`、Codex `$名`） | 无 | 生成物测试；`remove` 拒绝 devkit 来源；两家各实测一次手动调用并记入 `compatibility.md` |
| P6 | 说明书框架（F9）：本项目与模板都加 `docs/manual/`（快速开始、操作指南、命令参考、原理说明）与 `docs/agents/`（Agent 说明书）；`devkit docs [--check]` 从命令解析器生成命令参考；新增 `devkit-manual` 技能（standard 档，自动加手动）；CI 检查命令参考与技能目录是否过期 | P5 | 命令或技能变化后不重新生成，检查失败；手册文件都登记在索引里 |

## 退出标准

见 `docs/roadmap.md` 的 Phase 2 一行，另加：两家手动调用技能各实测一次；命令参考与技能目录的过期检查进入 CI。

## 不在 Phase 2 内

git 助手与集成、验收、发布、回退（Phase 3）；用户手册的完整内容（Phase 6）。
