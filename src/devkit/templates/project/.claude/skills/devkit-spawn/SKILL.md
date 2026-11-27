---
name: devkit-spawn
description: "按拆分树为节点创建独立分支和 worktree，并生成该节点 Agent 的启动提示。仅在拆分树已确认、骨架已跑通之后，由用户明确要求「开始施工」「派发节点」时使用，不要自动触发。"
model: haiku
effort: low
disable-model-invocation: true
---
<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->
# 派发节点

为每个节点建独立分支和独立工作目录，使每个 Agent 只在自己的目录和上下文里施工。

## 前置检查（缺一不可，否则停下来告诉用户）

- `docs/architecture/tree.md` 状态是「已确认」
- 核对骨架检查对应的提交与实际派发版本；技能流程约定契约派发前升到 1.0，版本由总包审查
- 工作区干净：`git status` 无未提交改动
- `python3 toolkit/scripts/docs_lint.py` 通过

## 步骤

1. 运行 `python3 toolkit/scripts/spawn.py --list`，核对要派发的节点
2. 对要派发的节点运行 `python3 toolkit/scripts/spawn.py <节点路径>`，如 `domains/billing`。脚本会：
   - 需要时从 main 建 `integ/<区域>`
   - 从它建 `feat/<节点路径，斜杠改为短横线>`
   - 在仓库旁边建 worktree 目录 `<仓库名>-wt/<节点路径用短横线连接>`
   - 打印该节点 Agent 的启动提示
3. 把启动提示和 worktree 路径交给用户。每个节点在自己的 worktree 里开一个独立会话（`claude` 或 `codex` 均可）
4. **不要自己代替节点 Agent 去施工**

## 合并顺序

节点完成并写好 HANDOFF.md 后，由总包验收：自下而上，先合并到 `integ/<区域>`，区域集成测试通过后再合并到 main，最后更新 `release.lock`。

## 不要做

- 在拆分树未确认时派发
- 把多个节点放在同一个 worktree
- 在 main 上直接施工节点代码

正式派发需要当前设计审批及通过的运行基线。先按打印的固定提交读取规范和项目技能，常规修复只加载受影响的 SPEC、合同和测试。

接手时先分辨根目录、区域与实际 worktree。通过 brief 与 Git 核对获派票、职责、允许路径、固定规范、依赖和在途影响。第二会话默认只读，当前写者的明确停工回执是接替前提。先用本宿主的角色配置核所需能力、可接受替代及预算。
