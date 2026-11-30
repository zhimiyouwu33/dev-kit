---
name: devkit-release
description: "发布：确认验收已通过，运行 devkit release 看计划，得到用户明确同意后才正式发布，并准备推送。仅在用户明确要求发布时使用，不要自动触发。"
model: sonnet
effort: medium
disable-model-invocation: true
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 发布

业务项目发布按本项目节点与 release.lock 执行。维护 Workflow Kit 自身 Python 包时，从 Kit 仓库 docs/manual/release.md 核对固定源码、签收制品、主线接回、发布授权与回读，安装入口按版本登记维护。

发布会更新 `release.lock`、给节点打 tag。这是第二个人工确认点，没有用户明确同意不得执行。

## 前置检查

- `devkit-accept` 的集成后验收已通过，且用户已确认
- 要发布的节点已并入 main，`devkit contracts check` 通过
- 工作区干净，共同验收用例位于 `modules/integration/tests/`，候选提交上有实际执行并通过的用例

## 步骤

1. 与用户确认版本号和要发布的节点；节点版本不同于整体版本时用 `--nodes 节点=版本,...`
2. 运行 `devkit release <版本> [--nodes 节点=版本,...]`，不带 `--yes`，只看计划
3. 向用户说明计划：哪些节点打什么 tag、`release.lock` 如何变化。请用户明确同意
4. 得到同意后，重新运行同一命令并加 `--yes`
5. 运行 `devkit git push-plan` 列出将推送的分支与 tag，交给用户。推送需要用户另行批准，批准后才运行 `devkit git push --yes`

## 不要做

- 验收未通过或用户未确认就加 `--yes`
- 把「继续」「好的」之类的泛泛回复当作发布同意；不确定就再问一次
- 自行推送

## 汇报

按 `docs/STYLE.md` 汇报实际结果、验证和适用的下一步。
