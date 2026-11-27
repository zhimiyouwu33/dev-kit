# 节点：{{节点名}}

职责：{{一句话，与 spec/SPEC.md 保持一致}}

## 先读什么（按需）
1. `INDEX.md`：本节点文档索引
2. `memory/STATE.md`：当前进度与下一步（接手时必读）
3. `spec/SPEC.md`：职责、接口、验收标准（动手前必读）

## 你可以改
- 本节点目录下的所有内容

## 你不能改
- `contracts/`：需要变更时写 `PROPOSAL.md`，等总包裁决
- 其他节点目录
- `spec/SPEC.md` 里的「验收标准」

## 命令
- 测试：`{{填写}}`
- 契约测试：`{{填写}}`
- 构建：`{{填写}}`
- 文档检查：`python3 toolkit/scripts/docs_lint.py`

## 工作流程
- 新建目录或文件前查 `docs/NAMING.md`，写文档和汇报前看 `docs/STYLE.md`
- 新需求（改变行为）：在 `changes/<动词-对象>/` 复制 `_template` 建 proposal，告知用户后再改代码；完成后整个目录移到 `changes/archive/`
- 需要引入新库或框架：先查 `docs/tech-stack.md`，没有再用 `select-tech` 技能；节点内的选型写 `decisions/NNNN-select-<能力>.md`，并在全局台账登记一行
- 做了架构层面的选择：写 `decisions/NNNN-<动词短语>.md`
- 收到外部资料时，从本节点按 research-digest 盘点已登记的投递，使用已安装的 `devkit intake` 保全私有原件；获准共享的专题摘要从本节点 `INDEX.md` 导航。旧资料按原 `SOURCE.md` 查阅。
- 新增、移动、删除文档：同步更新 `INDEX.md`
- 普通资料收件以获准的本区回执、摘要和索引结束。施工任务结束时在写域内更新 `memory/STATE.md` 和当天的 `memory/journal/`
- 节点完成：写 `HANDOFF.md`、更新 `CHANGELOG.md`，然后停止，不要自行合并
