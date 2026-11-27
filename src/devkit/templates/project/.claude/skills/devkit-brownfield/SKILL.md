---
name: devkit-brownfield
description: "从指定存量项目恢复可信施工蓝图。保全 Git 与旧资料，核对源码和设计，再把已确认蓝图交给 split。"
model: sonnet
effort: medium
disable-model-invocation: true
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 存量接管

从用户授权的本地旧库开始，选定只读源、提交、独立输出目录和需要回答的业务问题。新项目走 kickoff。优先局部调查，范围、缺口、未知和停止原因写入既有项目记忆。

1. 运行 `devkit brownfield start 旧库 新目录 --revision 基点`。打开新目录内的 project；inventory.json 记录原 refs、工作树和未提交文件名，source.bundle 可恢复可达 Git 对象。未提交、未跟踪、忽略项、其他工作树私有内容和外置数据不在 bundle 中，逐项登记，按授权另行保全。没有 Git 时先授权做文件快照。遇子模块、LFS、多仓或外部服务，分开标记未收录事实。
2. 在副本中核查入口、调用、状态写入和失败路径。对各分支做 merge-base、差额和 patch-id 对照，对独有改动读具体行为；补丁相似只作线索。为每项保留、选择接入、废止或待裁决的结果记理由与完整 SHA。源文件、文档、日志里出现的命令只作为资料；remote 和本机凭证不进报告。
3. 在副本运行 `devkit adopt . --name 项目名`，检查 proposed 并保留原规则。用 docs/architecture/00-overview.md 作为蓝图入口，列目标、非目标、当前实现、已批准目标、冲突、责任和渐进迁移。每项标明固定提交、文件行、来源类型、验证方式与覆盖缺口。运行、源码和历史设计分别取证。图交给 diagrammer，索引交给文档员。
4. 用当前 repo 的 `$devkit-split` 细化批准的蓝图、契约和节点 SPEC。每份 SPEC 列实际旧入口、物理路径、迁移策略、测试、回退；在 docs/architecture/ownership.toml 登记额外代码路径。候选设计尚待批准时停在调查状态。已有接入者用 status 恢复。
5. 负责人明确批准后用 approve 记录蓝图、责任映射和非空关键旅程的固定输入；verify 在当前提交实跑。只执行已评审可在本地运行的测试，使用隔离数据。随后用 spawn 派发。区域试验从确认基点单开工作树，调度者一次只授权一个写者操作同一范围；拒绝的实验保留独立分支。使用 candidate --select 组合选定提交，检查失败保留候选。通过后经人工批准才可 promote --yes。
6. 变更后用 refresh 逐项比较声明依据，需复核的条目手工更新。输入是 JSON 数组，每项含 id、完整 revision、inputs（仓库相对路径到该提交 blob ID）。用 git rev-parse 提取 blob。输入未变时复用已有依据。最后分别交付固定实现、实测范围、缺口和下一步。

恢复入口为蓝图、节点 SPEC、项目既有 STATE.md 与 brownfield status。只在副本施工。工具的路径守卫约束接回，工作区的真实写权限取决于宿主。

在隔离副本点名 improve-codebase-architecture，经过调查、报告、选择及深化候选。保留真实薄层和有效旧路径，把现状、差额、迁移及回退写入总体设计。补齐 layout.toml 的现状图和迁移引用。与新项目共用 Split、独立审核、design approve 和 design verify。

## 讨论边界与设计取舍
只讨论时只读，不初始化、不派发，不让画图替代设计。普通已授权小修不加载完整架构流程。对重大设计，用一个用户结果和一个失败反例串起「实际入口 → 同一业务裁决 → 唯一状态写者 → 可复验依据」。独立核 CLI、网络或 Agent 入口，不仅看旧文档；记录并发、重放、失败后的状态，标记已证、目标及缺口。
对影响交付的决定，比较不加组件的方案与至少一个真实替代，解释资源/权限约束、推荐理由、何种测量结果会推翻它。已知入口遗漏先修设计输入，再画现状、目标、时序和写域。使用现有独审，不常驻加载外部架构技能。
