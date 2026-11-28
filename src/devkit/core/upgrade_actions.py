"""Determine the action for one managed, merged or project-owned template file."""

import hashlib
from dataclasses import dataclass

from devkit.core.engineering_index import A3_ENGINEERING
from devkit.core.merge import merge3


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


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decide(rel: str, cls: str, new: bytes | None, cur: bytes | None, rec: str | None, base: bytes | None) -> Action:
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
    if cur is None:
        if rec is None or cls == "managed":
            return Action(rel, "create", new, sha(new), new if is_merge else None)
        return Action(rel, "same")  # 用户删掉了 scaffold/merge 文件，不再建回
    if cls == "scaffold":
        return Action(rel, "same")
    if cur == new:
        return Action(rel, "same", record=sha(new), base=new if is_merge else None)
    if (is_merge and base == cur) or (not is_merge and rec is not None and sha(cur) == rec):
        return Action(rel, "overwrite", new, sha(new), new if is_merge else None)
    if not is_merge:
        return Action(rel, "same") if sha(new) == rec else Action(rel, "new", new)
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
