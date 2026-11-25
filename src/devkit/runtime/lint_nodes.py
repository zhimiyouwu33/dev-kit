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
