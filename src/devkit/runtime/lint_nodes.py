"""节点结构、需求、研究资料检查（Linter 的 mixin）。"""

from __future__ import annotations

import re
from pathlib import Path

try:
    from .lint_rules import CHANGE_VERBS, NODE_REQUIRED
except ImportError:
    from lint_rules import CHANGE_VERBS, NODE_REQUIRED


class NodeChecks:
    def check_nodes(self, nodes: list[Path]):
        for n in nodes:
            for req in NODE_REQUIRED:
                if not (n / req).exists():
                    self.add("E", "T005", n, f"节点缺少必需文件 {req}")
            self.check_changes(n)
            self.check_research(n)
            self.check_state(n)
            self.check_structure(n)

    def check_changes(self, node: Path):
        ch = node / "changes"
        if not ch.is_dir():
            return
        dirs = []
        for d in sorted(ch.iterdir()):
            if not d.is_dir() or d.name.startswith("_"):
                continue
            if d.name == "archive":
                dirs += [x for x in sorted(d.iterdir()) if x.is_dir() and not x.name.startswith("_")]
            else:
                dirs.append(d)
        for d in dirs:
            verb = d.name.split("-")[0]
            if verb not in CHANGE_VERBS:
                self.add("E", "N003", d, f"需求目录名必须以 {sorted(CHANGE_VERBS)} 之一开头，形如 add-export-csv")
            if not (d / "proposal.md").exists():
                self.add("E", "T001", d, "需求目录缺少 proposal.md")
            if not (d / "tasks.md").exists():
                self.add("W", "T001", d, "需求目录缺少 tasks.md")

    def check_research(self, node: Path):
        ex = node / "research" / "extracted"
        if not ex.is_dir():
            return
        for d in sorted(ex.iterdir()):
            if not d.is_dir() or d.name.startswith("_"):
                continue
            if not (d / "SOURCE.md").exists():
                self.add("E", "T002", d, "解压资料目录缺少 SOURCE.md（来源、校验、目录概览）")
            note = node / "research" / "notes" / f"{d.name}.md"
            if not note.exists():
                self.add("W", "T003", d, f"没有对应摘要 research/notes/{d.name}.md，Agent 将无法按需读取这份资料")

    def check_state(self, node: Path):
        st = node / "memory" / "STATE.md"
        if st.exists() and not re.search(r"^- 更新：", self.read(st), re.M):
            self.add("E", "S005", st, "STATE.md 必须有「- 更新：」字段")

    def template_headings(self, rel: str) -> list[str]:
        """节点模板里某个文件的全部二级标题；模板不存在返回空。"""
        text = self.read(self.root / "modules" / "_node-template" / rel)
        return [m.group(1).strip() for m in re.finditer(r"^## (.+)$", text, re.M)]

    def check_structure(self, node: Path):
        """T006：CHANGELOG 至少一个版本标题；HANDOFF 与 STATE 保留模板的全部二级标题。"""
        log = node / "CHANGELOG.md"
        if log.exists() and not re.search(r"^## \[\d+\.\d+\.\d+\]", self.read(log), re.M):
            self.add("E", "T006", log, "CHANGELOG.md 缺少版本标题 ## [X.Y.Z]（devkit release 靠它读版本）")
        for rel in ("HANDOFF.md", "memory/STATE.md"):
            path = node / rel
            if not path.exists():
                continue
            have = {m.group(1).strip() for m in re.finditer(r"^## (.+)$", self.read(path), re.M)}
            for h in self.template_headings(rel):
                if h not in have:
                    self.add("E", "T006", path, f"{rel} 缺少模板标题 ## {h}")
