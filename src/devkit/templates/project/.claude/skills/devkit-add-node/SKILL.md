---
name: devkit-add-node
description: "项目已有拆分树后新增一个节点（领域、外壳、横切等）：运行 devkit node add，补 SPEC 与契约草案，把拆分树状态改回待确认并请用户确认。用户说「加一个节点」「新增领域」时使用。"
model: sonnet
effort: medium
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 新增节点

新增节点会改变拆分树，所以确认后才能派发。

## 步骤

1. 向用户确认：节点路径、类型（内核、领域、外壳、横切、集成）、依赖的节点、一句话职责。路径遵循 `docs/NAMING.md`
2. 运行 `devkit node add <路径> --type <类型> [--deps ...] [--desc ...] [--uses 契约^X.Y]`。命令会建节点骨架并登记到拆分树
3. 补全 `modules/<路径>/SPEC.md`：职责、非目标、验收标准。验收标准要具体到可写成测试
4. 需要新契约或升级契约时，在 `contracts/` 起草契约草案；不要改已发布契约的版本，改动走变更提案
5. 运行 `devkit contracts check` 与 `devkit lint`，错误清零
6. 把 `docs/architecture/tree.md` 的状态改回「待确认」，请用户确认。确认后才可交给 `devkit-spawn`

## 不要做

- 手工建节点目录，绕过 `devkit node add`
- 在拆分树未重新确认时派发新节点
- 为新节点自行改动其他节点的 SPEC

## 汇报

按 `docs/STYLE.md` 三段：结果、位置、需要你决定的事。不超过 10 行。
