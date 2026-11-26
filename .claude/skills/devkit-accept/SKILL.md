---
name: devkit-accept
description: "验收。两个时机：派发前按各节点 SPEC 的验收标准起草验收测试并请用户确认；集成后运行验收并请用户确认（第一个人工确认点）。仅在用户明确要求验收时使用，不要自动触发。"
model: sonnet
effort: medium
disable-model-invocation: true
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 验收

验收测试是节点的完成标准，先于施工写好，施工时不得为通过而修改。

## 时机一：派发前起草

1. 读各节点 `SPEC.md` 的验收标准和相关契约
2. 为每条验收标准起草测试：跨节点的放 `modules/integration/tests/`，只涉及单个节点的放该节点的 `tests/`
3. 缺少可验证标准的节点，回到 `SPEC.md` 补标准，不要凭空写测试
4. 向用户列出每个节点的验收测试与对应标准，请用户确认。确认前不派发

## 时机二：集成后验收

1. 确认相关节点已由 `devkit-integrate` 并入集成分支
2. 运行 `python3 toolkit/scripts/run_tests.py`，只看摘要；失败时只读失败位置并分类为代码、测试、环境或偶发
3. 跨区任务由接回人按共同变更单，在同一提交上显式运行 `devkit test -- modules/integration/tests`。核对约定用例实际执行且通过，记录提交、计数与日志。
4. 全部通过后向用户汇报验收结果，请用户确认。这是第一个人工确认点，用户确认后才可发布

## 不要做

- 施工开始后为让测试通过而放宽验收测试
- 用户未确认就宣布验收通过
- 把完整测试日志读进对话

## 汇报

按 `docs/STYLE.md` 三段：结果、位置、需要你决定的事。不超过 10 行。

在联合候选运行 devkit design reconcile，核对最终物理路径与已批准布局。结合源码边界测试、公开入口行为、权威状态及独立审查给结论。
