# changes/ 使用说明

一个需求一个目录，目录名用短横线英文或拼音，如 `add-export-csv`。

## 流程
1. 运行 `devkit change new {{节点路径}} <需求名>`，从本节点的 `_template/` 创建三份草稿
2. 填 `proposal.md`（为什么、范围），告知用户并等待确认
3. 填 `delta.md`（对 SPEC 的增、改、删）和 `tasks.md`（任务清单）
4. 按 tasks 施工；完成一项勾一项
5. 全部完成并验收后，把 delta 合并进 `spec/SPEC.md`，整个目录移到 `changes/archive/`，更新 `CHANGELOG.md`

## 何时需要建 change
- 需要：新增、修改、删除用户可感知的行为；改变对外接口
- 不需要：typo、不改行为的重构、纯文档修正
