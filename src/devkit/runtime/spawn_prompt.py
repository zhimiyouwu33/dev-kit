"""将固定节点、写域和宿主配置转换为派发指令。"""

import shlex
import tomllib
from pathlib import Path

try:
    from .gen_adapters_build import CODEX_EFFORTS
except ImportError:
    from gen_adapters_build import CODEX_EFFORTS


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
6. 测试命令（在仓库根运行）：python3 toolkit/scripts/run_tests.py -- {shlex.join(tests)}
7. 完成后写 modules/{nid}/HANDOFF.md，更新 modules/{nid}/CHANGELOG.md，运行 python3 toolkit/scripts/docs_lint.py
8. 不要 git commit，完成后停止，由总包评审后提交；不要自行合并
9. 项目内的施工范围和接回流程以本项目规则为准；指令冲突时交给总包确认"""


def codex_launch(config_text: str, directory: Path) -> str:
    config = tomllib.loads(config_text)
    tier = config.get("dispatch", {}).get("node_tier", "standard")
    tiers = config.get("tiers", {})
    settings = tiers[tier] if "dispatch" in config else tiers.get(tier, {})
    settings = settings.get("codex", {})
    model = settings.get("model", "")
    effort = settings.get("effort", "")
    if not isinstance(model, str) or not isinstance(effort, str) or (effort and effort not in CODEX_EFFORTS):
        raise ValueError(f"档位 {tier} 的 Codex 模型或深度无效")
    command = ["codex", "-C", str(directory)]
    if model:
        command.extend(["-m", model])
    if effort:
        command.extend(["-c", f"model_reasoning_effort={effort}"])
    return f"Codex 施工档位 {tier}，启动命令：{shlex.join(command)}"
