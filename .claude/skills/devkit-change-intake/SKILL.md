---
name: devkit-change-intake
description: "把新需求落成文档。当对话中出现会改变行为的新需求或需求变更（新增功能、修改行为、删除功能、调整接口）时，在写任何代码之前使用。建立 changes/<需求>/ 的 proposal、delta、tasks，告知用户并等待确认。typo、不改行为的重构、纯文档修正不需要。"
model: sonnet
effort: medium
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 需求落档

需求只存在于聊天里，就会丢。先落成文档，再写代码。

## 判断要不要建

- 要建：用户可感知的行为变化，或对外接口变化
- 不建：typo、不改行为的重构、纯文档修正、查资料

拿不准时，按要建处理，并在汇报里说明。

## 步骤

1. **确定归属节点**：读 `docs/architecture/tree.md`，找出需求属于哪个节点。涉及多个节点时，先选一个接回节点，在它的变更单记共同目标、验收用例和接回人。各节点的工作项引用该单，注明允许修改的范围和接口依赖
2. **查重**：读该节点 `spec/SPEC.md` 和 `changes/` 目录，确认不是已有需求或已完成的需求
3. **命名**：`<动词>-<对象>`，动词取 `add`、`change`、`remove`、`fix`、`refactor`、`migrate`，对象用英文短横线，如 `add-export-csv`
4. **建目录**：复制 `changes/_template/` 为 `changes/<需求名>/`
5. **填 proposal.md**：为什么、范围（包含与不包含）、影响、手册影响、验收。验收必须是可测试的描述；手册影响填「无」「用户手册」或「Agent 说明书」
6. **填 delta.md**：只写相对 SPEC 的新增、修改、删除
7. **填 tasks.md**：任务按顺序，每项能在一次会话内做完，并写明完成标准和相关测试
8. **涉及契约**：在节点的 `PROPOSAL.md` 写契约变更提案，交总包裁决，不要自己改 `contracts/`
9. **选型**：需要引入新库或框架时，先用 `devkit-select-tech`，不要直接写进 tasks
10. **登记**：更新节点 `INDEX.md`，运行 `python3 toolkit/scripts/docs_lint.py`

## 汇报

按 STYLE.md 的三段格式告诉用户：建了哪个需求目录、范围一句话、需要用户确认的点。proposal 状态保持「草稿」，**用户确认后才改为「已确认」并开始施工**。

## 澄清问题

信息不足时最多问 3 个问题，每个问题只问会改变范围或验收的事。不要问可以从代码和文档里查到的事。

## 完成时

跨区任务由接回人在同一基点验证共同用例，记下提交、命令、计数与原始证据位置。全部任务完成并验收后：把 delta 合并进 `spec/SPEC.md`，整个需求目录移到 `changes/archive/`，更新 `CHANGELOG.md` 和 `INDEX.md`。proposal 的手册影响不为「无」时，完成后用 `devkit-manual` 更新说明书。
