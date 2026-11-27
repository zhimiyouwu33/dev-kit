"""将固定节点、写域和宿主配置转换为派发指令。"""

import shlex
from pathlib import Path

try:
    from . import role_policy
except ImportError:
    import role_policy


def build_prompt(
    wt: Path,
    node,
    feat: str,
    revision: str,
    provided: list[str],
    consumed: list[str],
    parents: list[str],
    tests: list[str],
    allowed: list[str] | None = None,
) -> str:
    nid = node.id
    fmt = lambda xs: "、".join(f"contracts/{x}" for x in xs) or "无"  # noqa: E731
    parent_specs = "、".join(f"modules/{p}/spec/SPEC.md" for p in parents)
    parent_hint = f"。父节点约束见 {parent_specs}" if parents else ""
    scope = "、".join(allowed or [f"modules/{nid}/"])
    return f"""你是节点 {nid} 的施工 Agent，分支是 {feat}，施工基点 {revision}。
1. 工作区：仓库根（worktree）是 {wt}，本节点目录是 {wt}/modules/{nid}。文档和命令里的相对路径都相对仓库根，\
运行命令前先进入仓库根
2. 先读 modules/{nid}/AGENTS.md、modules/{nid}/memory/STATE.md、modules/{nid}/spec/SPEC.md；\
其余文档按 modules/{nid}/INDEX.md 的「何时读」按需打开，不要通读{parent_hint}
3. 相关契约（只读，不得修改）：本节点提供：{fmt(provided)}；本节点消费：{fmt(consumed)}
4. 只修改 {scope} 范围内的内容；不得修改 contracts/，需要变更就写 PROPOSAL.md
5. 新建目录或文件前查 docs/NAMING.md；汇报按 docs/STYLE.md 的三段格式，不超过 10 行
6. 在仓库根按本票影响选最小验证范围。区域验证参考：python3 toolkit/scripts/run_tests.py -- {shlex.join(tests)}
同时查受影响的消费者、夹具和契约，记录实际执行；验收和原有门禁按项目约定运行。
7. 完成后写 modules/{nid}/HANDOFF.md，更新 modules/{nid}/CHANGELOG.md，运行 python3 toolkit/scripts/docs_lint.py
8. 不要 git commit，完成后停止，由总包评审后提交。阶段换人先固定成果与验证记录；具名票按项目规则登记停工后再移交。
9. 项目内的施工范围和接回流程以本项目规则为准；指令冲突时交给总包确认"""


def host_launch(config_text, host, directory, unavailable=()):
    tier, model, effort = role_policy.select(config_text, host, unavailable=unavailable)
    if host == "claude":
        command = ["claude"]
        if model:
            command.extend(["--model", model])
        if effort:
            command.extend(["--effort", effort])
        return f"Claude 施工档位 {tier}，启动命令：cd {shlex.quote(str(directory))} && {shlex.join(command)}"
    command = ["codex", "-C", str(directory)]
    if model:
        command.extend(["-m", model])
    if effort:
        command.extend(["-c", f"model_reasoning_effort={effort}"])
    return f"Codex 施工档位 {tier}，启动命令：{shlex.join(command)}"


def print_launch(a, node, source, revision, feat, wt, codex_root, launch, prompt, engineering):
    if engineering:
        prompt += f"""
10. 工程规范：git show {revision}:docs/engineering.md。按其中「执行建议」「定向验证与诊断」工作。
SPEC、契约和适用 ADR 也使用该基点；有派发票时从该基点读取原工单。
用 git ls-tree -r --name-only {revision} -- toolkit/upstream/mattpocock/ 核对项目固定技能。
按本次任务点名独立技能；用 git show {revision}:<参考文件路径> 查原件。"""
    state = "派发预览" if a.dry_run else ("工作树已复用" if a.reuse else "工作树已创建")
    bar = "-" * 60
    print(f"""
节点 {node}：{state}。
  派发基线：{source} @ {revision}
  分支：{feat}
  目录：{wt}

按所用工具在对应目录开一个独立会话，把下面这段作为第一条消息（两家加载节点规则的方式不同，见 compatibility.md）：
  Claude Code：在仓库根 {wt} 启动；读到节点文件时会加载节点规则，且能读写仓库根的契约与运行测试
  Codex：在 {codex_root} 启动；按提示读取节点 AGENTS.md
  {launch}
{bar}
{prompt}
{bar}""")
