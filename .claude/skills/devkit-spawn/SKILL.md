---
name: devkit-spawn
description: "按拆分树为节点创建独立分支和 worktree，并生成该节点 Agent 的启动提示。仅在拆分树已确认、骨架已跑通之后，由用户明确要求「开始施工」「派发节点」时使用，不要自动触发。"
model: haiku
effort: low
disable-model-invocation: true
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 派发节点

正式派发创建或复用获准区域的施工工作树。先读 `docs/engineering.md` 的「执行建议」。已授权的局部任务优先沿用现有写者和工作。

## 前置检查（缺一不可，否则停下来告诉用户）

- `docs/architecture/tree.md` 状态是「已确认」
- 核对骨架检查对应的提交与实际派发版本；技能流程约定契约派发前升到 1.0，版本由总包审查
- 工作区干净：`git status` 无未提交改动
- `python3 toolkit/scripts/docs_lint.py` 通过

## 步骤

1. 核对原工单、当前写者和实际前置。在派发前向用户说明推荐与理由。小修一句话即可；复杂任务从原工单给分组、顺序、写者、审核人、交接点、验证范围、备选及预算。
2. 用 `devkit spawn --list` 和 `devkit spawn <节点路径> --dry-run` 核对区域和基点。具名票预览带 `--ticket <票号>`。用 `devkit role <角色> --host <宿主> --base <提交>` 查能力、档位与同宿主替代。
3. 获准后运行 `devkit spawn <节点路径>`。具名票带 `--ticket <票号> --writer <施工会话> --receiver <接回会话>`，同一写者可以接续下一票。固定前票成果后，接回人按 `docs/manual/continuity.md` 核对停工回执和干净工作树，再按 `--reuse` 续派。双票仅按既有授权和互斥检查使用。
4. 需要启动会话时使用实际启动命令和固定提示，核对实际执行子轮的身份、档位与深度。超预算或未获准的偏差交总包。

## 合并顺序

节点完成并写好 HANDOFF.md 后，由总包验收：自下而上，先合并到 `integ/<区域>`，区域集成测试通过后再合并到 main，最后更新 `release.lock`。

## 不要做

- 在拆分树未确认时派发
- 把多个节点放在同一个 worktree
- 在 main 上直接施工节点代码

正式派发需要当前设计审批及通过的运行基线。先按打印的固定提交读取规范和项目技能，常规修复只加载受影响的 SPEC、合同和测试。

接手时在实际工作树运行 `devkit brief --inspect --root .`，用 Git 核对票、基点、规范、前置成果、写域和验证记录。任一项不匹配时留在只读核查。原写者明确停工并完成移交后，新写者用 `devkit spawn --check-writer --root .` 核权。
