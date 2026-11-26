# 节点：{{节点名}}

职责：{{一句话，与 spec/SPEC.md 保持一致}}

## 先读什么（按需）
1. `INDEX.md`：本节点文档索引
2. `memory/STATE.md`：当前进度与下一步（接手时必读）
3. `spec/SPEC.md`：职责、接口、验收标准（动手前必读）

## 你可以改
- 派发单指定的本节点目录及已绑定的源码路径

## 你不能改
- `contracts/`：需要变更时写 `PROPOSAL.md`，等总包裁决
- 其他节点目录
- `spec/SPEC.md` 里的「验收标准」

设计、施工和评审以仓库根的 `docs/engineering.md` 为工程规范；详细设计参考按需读取。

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
- 收到外部资料：原包放 `research/raw/`，解压到 `research/extracted/<来源>-<主题>/` 并写 `SOURCE.md`，摘要写到 `research/notes/`；后续只读 notes
- 新增、移动、删除文档：同步更新 `INDEX.md`
- 每次结束前：更新 `memory/STATE.md`，并在 `memory/journal/` 追加当天一条
- 节点完成：写 `HANDOFF.md`、更新 `CHANGELOG.md`，然后停止，不要自行合并
