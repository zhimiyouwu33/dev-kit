"""遍历与命名检查（Linter 的 mixin）。"""

from __future__ import annotations

from pathlib import Path

try:
    from .lint_rules import BANNED_WORDS, FIXED_NAMES, NAME_RE, NODE_MARKERS, PRUNE_DIRS, SCOPE_TOP, Issue
except ImportError:
    from lint_rules import BANNED_WORDS, FIXED_NAMES, NAME_RE, NODE_MARKERS, PRUNE_DIRS, SCOPE_TOP, Issue


class WalkMixin:
    # ---------- 工具 ----------
    def rel(self, p: Path) -> str:
        return p.relative_to(self.root).as_posix()

    def add(self, level: str, code: str, p: Path | str, msg: str) -> None:
        path = p if isinstance(p, str) else self.rel(p)
        self.issues.append(Issue(level, code, path, msg))

    @staticmethod
    def read(p: Path) -> str:
        try:
            return p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            return ""

    # ---------- 遍历 ----------
    def iter_scope(self):
        """产出 (路径, 是否目录, 是否在模板目录内)。模板目录指任一层以下划线开头的目录。"""
        for top in SCOPE_TOP:
            base = self.root / top
            if not base.is_dir():
                continue
            yield from self._walk(base, in_template=False)

    def _walk(self, d: Path, in_template: bool):
        try:
            entries = sorted(d.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        rel_parts = d.relative_to(self.root).parts
        for e in entries:
            name = e.name
            if name in PRUNE_DIRS:
                continue
            if name.startswith(".") and e.is_dir():
                continue  # 点开头的目录是工具缓存（如 .code-review-graph/），不是文档
            is_tpl = in_template or name.startswith("_")
            if e.is_dir():
                yield e, True, is_tpl
                if e in self.private_directories:
                    continue
                # research/raw 不下钻；research/extracted/<资料>/ 内部不下钻
                if name == "raw" and rel_parts and rel_parts[-1] == "research":
                    continue
                if (
                    len(rel_parts) >= 1
                    and rel_parts[-1] == "extracted"
                    and len(rel_parts) >= 2
                    and rel_parts[-2] == "research"
                ):
                    src = e / "SOURCE.md"
                    if src.exists():
                        yield src, False, is_tpl
                    continue
                yield from self._walk(e, is_tpl)
            else:
                yield e, False, is_tpl

    # ---------- 命名 ----------
    def check_names(self):
        for p, _is_dir, in_tpl in self.iter_scope():
            name = p.name
            if name.startswith(".") or name.startswith("_") or in_tpl:
                continue
            if name in FIXED_NAMES:
                continue
            if not NAME_RE.match(name):
                self.add(
                    "E",
                    "N001",
                    p,
                    "名称必须是小写英文、数字、短横线（docs/NAMING.md）。路径里不放中文、空格、下划线、大写",
                )
                continue
            stem = name.split(".")[0]
            hit = set(stem.split("-")) & BANNED_WORDS
            if hit:
                self.add("E", "N002", p, f"名称含禁用词 {sorted(hit)}。版本用 git tag，状态写在文档头部，不要写进名字")

    # ---------- 节点与结构 ----------
    def find_nodes(self) -> list[Path]:
        nodes = []
        base = self.root / "modules"
        if not base.is_dir():
            return nodes
        for p, is_dir, _ in self.iter_scope():
            if not is_dir or not self.rel(p).startswith("modules/"):
                continue
            if any((p / m).is_dir() for m in NODE_MARKERS):
                nodes.append(p)
        return nodes
