"""Determine the action for one managed, merged or project-owned template file."""

import hashlib
from dataclasses import dataclass

from devkit.core.engineering_index import A3_ENGINEERING
from devkit.core.merge import merge3
from devkit.core.skills import matches_generated_index
from devkit.runtime.gen_adapters_doc import DOC_PATH

NAVIGATION_SECTIONS = {
    "AGENTS.md": "工作入口与收尾",
    "docs/agents/guide.md": "自然语言接手与方法选择",
    "docs/manual/continuity.md": "用日常语言开始",
    "docs/manual/stage-projects.md": "五个项目共用的项目说明",
}


class UpgradeError(ValueError):
    """升级的前置条件不满足或生成失败。"""


@dataclass
class Action:
    rel: str
    kind: str  # create overwrite delete merge new conflict keep same gone
    data: bytes | None = None  # 要写入的内容（new/conflict 写到旁边的文件）
    record: str | None = None  # 要登记进清单的哈希；None 表示清单条目不变
    base: bytes | None = None  # 要保存的三方合并基线
    drop: bool = False  # 从清单移除
    navigation: str | None = None  # 项目自有文件的可选合入提示


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def navigation_hint(rel: str, template: bytes, current: bytes | None) -> str | None:
    """只比较候选的指定导航段落。文案不同或已删除的项目文件由写者判断是否采用。"""
    title = NAVIGATION_SECTIONS.get(rel)
    if not title or template == current:
        return None
    target = template.replace(b"\r\n", b"\n")
    local = (current or b"").replace(b"\r\n", b"\n")
    if rel in {"AGENTS.md", "docs/agents/guide.md"}:
        for line in target.splitlines():
            if "是不是最新".encode() in line and line not in local:
                return f"{rel}（版本发现：是不是最新）"
    if rel == "AGENTS.md":
        passages = [
            line
            for line in target.splitlines()
            if "自然语言接手".encode() in line or "按 docs/STYLE.md 收尾".encode() in line
        ]
    else:
        level = "###" if rel == "docs/manual/stage-projects.md" else "##"
        heading = f"{level} {title}\n".encode()
        _, marker, body = target.partition(heading)
        passages = [marker + body.partition(f"\n{level} ".encode())[0].rstrip()] if marker else []
    if any(passage not in local for passage in passages):
        return f"{rel}（{title}）"
    return None


def decide(
    rel: str, cls: str, new: bytes | None, cur: bytes | None, rec: str | None, base: bytes | None, *, root=None
) -> Action:
    """单个文件的动作：new 新版内容，cur 当前内容，rec 清单哈希，base 三方合并基线（仅 merge 类）。"""
    is_merge = cls == "merge"
    if new is None:
        if rel == "toolkit/skills/engineering/SKILL.md" and rec == A3_ENGINEERING and cur is not None:
            # a3 的调度入口已由七个独立技能取代；只删除有安装基线且内容未改的原件。
            if base == cur and rec == sha(cur):
                return Action(rel, "delete", drop=True)
            raise UpgradeError(f"旧版技能 {rel} 有项目修改。请保存为已登记的项目技能，或备份并还原安装原件后重试")
        if cur is None:
            return Action(rel, "gone", drop=True)
        if cls == "scaffold":
            return Action(rel, "same")
        if cls == "managed" and sha(cur) == rec:
            return Action(rel, "delete", drop=True)
        return Action(rel, "keep")
    if cls == "scaffold" and (cur is not None or rec is not None):
        return Action(rel, "same", navigation=navigation_hint(rel, new, cur))
    if cur is None:
        if rec is None or cls == "managed":
            return Action(rel, "create", new, sha(new), new if is_merge else None)
        return Action(rel, "same")  # 用户删掉了 scaffold/merge 文件，不再建回
    if cur == new:
        return Action(rel, "same", record=sha(new), base=new if is_merge else None)
    if (is_merge and base == cur) or (not is_merge and rec is not None and sha(cur) == rec):
        return Action(rel, "overwrite", new, sha(new), new if is_merge else None)
    if not is_merge:
        if sha(new) == rec:
            return Action(rel, "same")
        if root is not None and rec is not None and rel == DOC_PATH.as_posix() and matches_generated_index(root, cur):
            return Action(rel, "overwrite", new, sha(new))
        return Action(rel, "new", new)
    if base is None:
        return Action(rel, "new", new)
    if new == base:
        return Action(rel, "same")
    merged, conflicts = merge3(cur, base, new)
    if conflicts == 0:
        return Action(rel, "merge", merged, sha(new), new)
    return Action(rel, "conflict", merged)


def action_summary(count: dict) -> str:
    return (
        f"文件动作：新增 {count.get('create', 0)}，覆盖 {count.get('overwrite', 0)}，"
        f"合并 {count.get('merge', 0)}，删除 {count.get('delete', 0)}，"
        f"保留已修改的退役文件 {count.get('keep', 0)}，"
        f"需人工处理 {count.get('new', 0) + count.get('conflict', 0)}"
    )


def navigation_summary(sections: list[str]) -> list[str]:
    if not sections:
        return []
    return [
        "项目自有导航与候选片段不同，可由项目写者按需合入：" + "、".join(sections),
        "用候选槽 devkit init <仓外空目录> --name <项目名> 建参照，语言与标识沿用 .devkit/manifest.json 的 options。"
        "逐项 diff 并选择合入，随后用候选槽 devkit brief --inspect --root <项目> 核对简报和指南。",
    ]
