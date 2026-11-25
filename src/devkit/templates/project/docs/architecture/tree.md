# 拆分树

- 版本：v0.1
- 状态：待确认 / 已确认
- 依据：00-overview.md（{{日期}}）

## 节点
| 节点 | 类型 | 职责（一句话） | 依赖契约 | 分支 | 负责 Agent |
|---|---|---|---|---|---|
| kernel | 内核 | | | integ/kernel | |
| domains/{{名称}} | 领域 | | kernel ^0.1 | integ/domains | |
| shells/cli | 外壳 | | kernel ^0.1 | integ/shells | |
| integration | 集成 | | 全部 | main | 总包 |

## 依赖图
见 `docs/diagrams/containers.mmd`。箭头指向被依赖者。

## 自检
- [ ] 依赖图无环
- [ ] 无领域间直接依赖
- [ ] 外壳不含业务逻辑
- [ ] 每个节点 SPEC 不超过一页
- [ ] 每个节点可独立测试

## 扩展点
新增领域：复制 `modules/_node-template`，登记到上表，契约无需改动。
