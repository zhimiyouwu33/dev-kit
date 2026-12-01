# 节点：{{节点名}}

职责：{{一句话，与 spec/SPEC.md 保持一致}}

## 工作入口

已知路径直接查目标与适用约束。查找资料时用本节点 `INDEX.md`。接手时核对 `memory/STATE.md` 和固定派发记录。涉及行为时查 `spec/SPEC.md` 的相关职责、接口和验收。

设计、施工中途收到需求片段或纠偏时，可先用 devkit-requirements-triage 核原意与受影响验收，再按原派发返回当前步骤。需要新决定的部分交节点主责接回。

## 你可以改
- 派发允许的路径。存量项目按 `ownership.toml` 和固定派发记录核对实际写域

## 你不能改
- `contracts/`：需要变更时写 `PROPOSAL.md`，等总包裁决
- 其他节点目录
- `spec/SPEC.md` 里的「验收标准」

## 命令
- 测试：`{{填写}}`
- 契约测试：`{{填写}}`
- 构建：`{{填写}}`
- 文档检查：`python3 toolkit/scripts/docs_lint.py --strict`

## 工作流程
- 新建目录或文件前查仓库根 `docs/NAMING.md`。起草文档或调整结构、风格时参照 `docs/STYLE.md`
- 已授权、同一写域且由现有契约覆盖的小修沿用当前工作或原票，记录改动和定向验证。新需求或边界变化按本节点 `changes/README.md` 处理
- 领取新票、移交或验证范围不明确时，查固定派发基点的 `docs/engineering.md` 适用条目。移交须等原写者明确停工
- 需要引入新库或框架：先查 `docs/tech-stack.md`，没有再用 `select-tech` 技能；节点内的选型写 `decisions/NNNN-select-<能力>.md`，并在全局台账登记一行
- 做了架构层面的选择：写 `decisions/NNNN-<动词短语>.md`
- 收到外部资料时，从本节点按 research-digest 盘点已登记的投递，使用已安装的 `devkit intake` 保全私有原件；获准共享的专题摘要从本节点 `INDEX.md` 导航。旧资料按原 `SOURCE.md` 查阅。
- 新增、移动、删除文档：同步更新 `INDEX.md`
- 普通资料收件以获准的本区回执、摘要和索引结束。施工任务结束时在写域内更新 `memory/STATE.md` 和当天的 `memory/journal/`
- 节点完成：写 `HANDOFF.md`、更新 `CHANGELOG.md`，然后停止，不要自行合并
