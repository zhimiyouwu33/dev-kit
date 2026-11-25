# Phase 3 全流程验收记录

- 状态：有效
- 更新：2026-11-25
- 示例项目：`~/devkit-pilot-p3/`（待办命令行工具，4 个节点），devkit 从轮子安装到独立环境后使用
- 施工：`domains/todo` 由 Claude Code（sonnet）无头施工，`shells/cli` 由 codex-cli 0.171.0 无头施工；两者只拿到 `devkit spawn` 打印的启动提示，没有额外说明

## 结论

路线图 Phase 3 的退出流程全部用 devkit 的命令走通：`init`、`node add`、契约、骨架检查、派发前写验收测试、`spawn`、两家施工、`handoff`、评审、`git checkpoint`、`devkit upgrade` 加 `git sync` 传播工具链、`git integrate`、验收、`release` 0.1.0 与 0.2.0、`rollback`、`git push-plan`、`git tidy`。回退后模块与契约和 `release/v0.1.0` 逐字节一致。验收中发现 13 处问题，5 处已在主线修复并加测试，其余列为收尾项。

## 数据

| 项 | 数据 |
|---|---|
| Claude 节点 | 第一次从节点目录启动被拒访问仓库根（16 轮，0.20 美元，按规则停下）；修正后从仓库根重跑：42 轮，0.38 美元，29 项测试 |
| Codex 节点 | 34 条命令，输入 142 万 token（137 万缓存），输出 4.8k，8 项测试 |
| 评审 | 每个节点约 2.2 万 token，均通过，并指出产品层面的遗漏（Y8、Y11） |
| 回退 | 单独回退提供方被拒并给出闭包；连带回退后与目标发布无差异，新版本 0.2.1 记录 `rollback_of` 与 `restored_from` |

## 第一次试点卡点的处理情况

| 编号 | 状态 | 说明 |
|---|---|---|
| X1 | 部分解决 | `init` 替换项目名与日期；`AGENTS.md` 的目标与命令、节点入口命令仍需手填（Y8） |
| X2、X3 | 未解决 | 节点间导入与测试同名冲突由 Phase 4 的语言模板解决；本次沿用试点的 `pyproject.toml` |
| X4 | 已解决 | `devkit skeleton check` 加 `spawn` 门禁 |
| X5、X6 | 已解决 | 启动提示补齐；启动目录按工具分开（Y4） |
| X7 | 部分解决 | 提示写明项目规则优先；本次节点会话没有再调用 OMEGA |
| X8、X9 | 已解决 | Codex hook 匹配 `apply_patch|Bash`；点开头目录不再误报 |
| X10 | 未解决 | Codex 再次改动模板结构，删掉变更记录的版本小节（Y11） |
| X11 | 部分解决 | `doctor` 提示缺少 `mmdc` |
| X12 | 已解决 | `devkit upgrade` 更新工具链，`devkit git sync` 传播到节点分支 |
| X13、X14 | 已解决 | 审查后由 git 助手提交；发布 tag 与回退分支有格式 |
| X15、X16 | 已解决 | SPEC 依赖行与契约检查；回退闭包与按 tag 恢复 |

## 本次发现

| 编号 | 现象 | 状态 |
|---|---|---|
| Y1 | 模板拆分树预置了空的 `kernel` 行，`node add kernel` 又追加一行 | 已修复 |
| Y2 | 新项目的 `githooks/commit-msg` 没有可执行权限，git 跳过了提交信息检查 | 已修复 |
| Y3 | `node add --uses` 重复给出时只保留最后一个 | 已修复 |
| Y4 | Claude 从节点目录启动，无头模式下读不了契约、跑不了测试；Codex 又必须从节点目录启动 | 已修复：`spawn` 按工具打印启动目录 |
| Y5 | 派发前写好的验收测试在全部节点合入前必然失败，全量测试的合并门禁挡住了逐个集成 | 已修复：门禁按合并层级选测试范围 |
| Y6 | `devkit handoff` 只在包里，节点会话里没有安装 devkit 时用不了 | 收尾项：改为复制进项目的运行时脚本 |
| Y7 | `devkit handoff modules/<节点>` 带前缀的写法不被接受 | 收尾项 |
| Y8 | `node add` 不替换节点入口文件的命令占位符，SPEC 的状态与对外接口仍是模板原文 | 收尾项 |
| Y9 | `devkit git` 的 `--root` 只能写在动作前面 | 收尾项 |
| Y10 | 回退写入的 `verified_by` 指向回退前的提交 | 收尾项：恢复与写清单分两次提交 |
| Y11 | 节点改动模板结构（删掉变更记录的版本小节），`release` 读不到节点版本 | 收尾项：检查变更记录与交接文档的必需结构 |
| Y12 | 消费方要在提供方集成后先 `git sync` 才能通过门禁 | 收尾项：写进 `devkit-integrate` 技能 |
| Y13 | 生成物在并行合并时冲突，重新生成即可解决 | 待定：可由 `git integrate` 内置 |
