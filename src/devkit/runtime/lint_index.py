"""索引检查（Linter 的 mixin）。"""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:
    from .lint_rules import INDEX_EXEMPT_DIRS, INDEX_EXEMPT_NAMES, STATUS_VALUES
except ImportError:
    from lint_rules import INDEX_EXEMPT_DIRS, INDEX_EXEMPT_NAMES, STATUS_VALUES


class IndexChecks:
    @staticmethod
    def parse_index(text: str):
        rows = []
        for ln in text.splitlines():
            if not ln.strip().startswith("|"):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) < 5 or set("".join(cells)) <= set("-: "):
                continue
            if cells[0] in {"路径"}:
                continue
            rows.append(cells)
        return rows

    def check_index(
        self,
        index_path: Path,
        base: Path,
        covered_roots: list[Path],
        child_nodes: list[Path] | None = None,
        *,
        confined: bool = False,
    ):
        """index_path 的条目相对 base 解析；covered_roots 下的所有受管文件必须被覆盖。"""
        if not index_path.exists():
            return
        rows = self.parse_index(self.read(index_path))
        listed: list[Path] = []
        delegated: list[Path] = []
        for cells in rows:
            raw = cells[0].strip("`")
            if "{{" in raw:
                continue
            target = base / raw
            if cells[3] not in STATUS_VALUES:
                self.add("E", "I003", index_path, f"条目「{raw}」的状态「{cells[3]}」不在 {sorted(STATUS_VALUES)} 内")
            location = target.resolve()
            if confined and (Path(raw).is_absolute() or not location.is_relative_to(base)):
                self.add("E", "I005", index_path, f"条目越出收件专题：{raw}")
            elif not target.exists():
                self.add("E", "I001", index_path, f"索引指向的路径不存在：{raw}")
            else:
                listed.append(location)
                if (
                    target.name == "INDEX.md"
                    and target.parent.parent.name == "notes"
                    and target.parent.parent.parent.name == "research"
                    and "## 资料收件" in self.read(target)
                ):
                    delegated.append(location.parent)
        child_nodes = [c.resolve() for c in (child_nodes or [])]
        for c in child_nodes:
            ci = (c / "INDEX.md").resolve()
            if not any(ci == lp or (lp.is_dir() and lp in ci.parents) for lp in listed):
                self.add("E", "I004", index_path, f"子节点 {self.rel(c)} 的 INDEX.md 没有登记到本索引")
        for root in covered_roots:
            if not root.is_dir():
                continue
            for p, is_dir, in_tpl in self._walk_under(root):
                if is_dir or in_tpl:
                    continue
                if self.index_exempt(p, root):
                    continue
                if any(c in p.resolve().parents for c in child_nodes):
                    continue  # 子节点的文件由子节点自己的 INDEX 负责
                rp = p.resolve()
                if any(rp.is_relative_to(topic) for topic in delegated):
                    continue
                if not any(rp == lp or (lp.is_dir() and lp in rp.parents) for lp in listed):
                    self.add("E", "I002", p, f"文档没有登记到 {self.rel(index_path)}（新增文档必须同步更新索引）")

    def _walk_under(self, root: Path):
        base_in_tpl = any(part.startswith("_") for part in root.relative_to(self.root).parts)
        yield from self._walk(root, base_in_tpl)

    def index_exempt(self, p: Path, root: Path) -> bool:
        if p.name in INDEX_EXEMPT_NAMES or p.name.startswith((".", "_")):
            return True
        rel_parts = p.relative_to(root).parts
        return any(part in INDEX_EXEMPT_DIRS for part in rel_parts[:-1])

    def check_indexes(self, nodes: list[Path]):
        self.check_index(self.root / "docs" / "INDEX.md", self.root, [self.root / "docs", self.root / "contracts"])
        if (self.root / "docs").is_dir() and not (self.root / "docs" / "INDEX.md").exists():
            self.add("E", "T005", "docs", "缺少 docs/INDEX.md")
        for n in nodes:
            children = [
                c
                for c in nodes
                if c != n and n in c.parents and not any(m != n and m in c.parents and n in m.parents for m in nodes)
            ]
            self.check_index(n / "INDEX.md", n, [n], children)
        self.check_intake_topics(self.root / "docs/research/notes", self.root / "docs/INDEX.md", self.root)
        for node in nodes:
            self.check_intake_topics(node / "research/notes", node / "INDEX.md", node)

    def check_intake_topics(self, notes, upper, base):
        rows = self.parse_index(self.read(upper))
        registered = {cell[0].strip("`") for cell in rows}
        for topic in notes.iterdir() if notes.is_dir() else ():
            if not topic.is_dir():
                continue
            published = [p for p in topic.glob("intake-*") if re.fullmatch(r"intake-[a-f0-9]{64}", p.name)]
            index = topic / "INDEX.md"
            if not published and "## 资料收件" not in self.read(index):
                continue
            if not index.is_file():
                self.add("E", "I005", topic, "收件专题缺少 INDEX.md")
            elif index.relative_to(base).as_posix() not in registered:
                self.add("E", "I005", index, "收件专题未登记到上级 INDEX.md")
            self.check_index(index, topic, [topic], confined=True)
            for member in published:
                source, summary = member / "SOURCE.md", member / "summary.md"
                ident = member.name.removeprefix("intake-")
                source_loc = re.search(r"^- 来源号：`([a-f0-9]{64})`$", self.read(source), flags=re.M)
                if not source_loc or source_loc.group(1) != ident:
                    self.add("E", "I005", source, "来源号与专题成员位置不符")
                for path, reverse in ((source, summary), (summary, source)):
                    if not path.is_file() or not self.check_intake_links(path, topic, reverse):
                        self.add("E", "I005", path, f"收件成员缺少有效的反向链接：{reverse.name}")

    def check_intake_links(self, path, topic, reverse):
        text = re.sub(r"^\s*(```|~~~).*?^\s*\1[^\n]*$", "", self.read(path), flags=re.M | re.S)
        linked = set()
        for match in re.finditer(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))", text):
            try:
                url = urlsplit(match.group(1) or match.group(2))
            except ValueError:
                self.add("E", "I005", path, "收件摘要含无效链接")
                continue
            if url.scheme or url.netloc or not url.path:
                continue
            rel = Path(unquote(url.path))
            dest = (path.parent / rel).resolve()
            if rel.is_absolute() or not dest.is_relative_to(self.root) or not dest.exists():
                self.add("E", "I005", path, f"收件摘要的相对链接失效：{rel}")
            elif dest.is_relative_to(topic):
                linked.add(dest)
        return reverse in linked
