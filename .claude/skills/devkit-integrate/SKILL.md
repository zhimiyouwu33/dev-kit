---
name: devkit-integrate
description: "节点评审通过后，提交并自下而上合并到区域集成分支，必要时再并入 main。仅在用户或总包明确要求集成时使用，不要自动触发。"
model: sonnet
effort: medium
disable-model-invocation: true
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 集成节点

自下而上：节点并入 `integ/<区域>`，区域集成测试通过后再并入 main。

## 前置检查

- `devkit-reviewer` 对该节点的结论为通过或有条件通过
- `devkit handoff <节点路径>` 输出「可评审」
- 工作区除该节点目录外无改动

## 步骤

1. 用 `devkit-git` 的 checkpoint 提交：`devkit git checkpoint <节点路径> -m "<信息>"`
2. 节点依赖的契约提供方刚集成过时，先 `devkit git sync <节点路径>` 再集成（门禁报「假实现缺少新方法」这类错误就是这个原因）
3. 运行 `devkit git integrate <节点路径>` 并入区域集成分支；区域验证通过后再加 `--to-main` 并入 main
4. 核对集成门禁的实际测试范围和摘要。按工程规范的「定向验证与诊断」补查受影响的真实消费者与共同旅程；固定候选的既有门禁继续执行。只有受测输入一致才复用已有证据。
5. 区域内节点都集成完后，交给 `devkit-accept` 做集成后验收

## 冲突

脚本已中止合并并列出冲突文件。只把冲突文件清单报告给用户并停下，不要自行解决。唯一例外：生成物（`.claude/`、`.agents/`、`toolkit/generated/`、`docs/agents/` 下的生成文件）冲突，可运行 `devkit gen` 与 `devkit docs` 重新生成后再继续。

## 不要做

- 未评审通过就集成
- 强制推送，或绕过脚本守卫的原生 git 命令
- 手工合并源码冲突

## 汇报

按 `docs/STYLE.md` 三段：结果、位置、需要你决定的事。不超过 10 行。

审批后的布局使用 devkit brownfield candidate 合并指定的固定区域提交，新旧路线共用已批准的运行旅程。候选结构及测试失败时保留失败回执。
