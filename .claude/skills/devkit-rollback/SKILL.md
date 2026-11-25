---
name: devkit-rollback
description: "把某个节点回退到之前发布的版本。先看回退闭包与计划，向用户说明必须一起回退的节点，得到同意后再执行。仅在用户明确要求回退时使用，不要自动触发。"
model: sonnet
effort: medium
disable-model-invocation: true
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 回退节点

回退一个节点可能牵连依赖它或被它依赖的节点，必须先看闭包。

## 步骤

1. 与用户确认要回退的节点和目标版本
2. 运行 `devkit rollback <节点> --to <版本>`，不带 `--yes`，只看闭包与计划
3. 向用户说明：必须一起回退的节点及各自的目标版本、`release.lock` 的变化。用户想只回退部分节点时，说明为什么不行
4. 得到用户明确同意后，重新运行并加 `--yes`；用户另指定一起回退的节点时加 `--with 节点,...`
5. 回退后交给 `devkit-accept` 重新验收，通过前不要再发布

## 不要做

- 未经用户同意加 `--yes`
- 隐瞒闭包里被牵连的节点
- 手工改 `release.lock` 或手工删 tag

## 汇报

按 `docs/STYLE.md` 三段：结果、位置、需要你决定的事。不超过 10 行。
