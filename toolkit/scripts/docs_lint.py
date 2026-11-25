#!/usr/bin/env python3
"""文档与命名检查。只用标准库。

用法：
  python3 toolkit/scripts/docs_lint.py              检查整个仓库，有错误时退出码 1
  python3 toolkit/scripts/docs_lint.py --hook       给 Claude Code / Codex 的 hook 用：有错误时写 stderr 并退出码 2
  python3 toolkit/scripts/docs_lint.py --strict     警告也算失败
  python3 toolkit/scripts/docs_lint.py --placeholders  同时报告未替换的 {{...}} 占位符
  python3 toolkit/scripts/docs_lint.py --mermaid    用 mmdc 校验 .mmd 语法（需要已安装 mmdc，较慢）

规则编号：
  N 命名  I 索引  T 结构  S 风格  C 入口文件  P 占位符  M Mermaid
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

FIXED_NAMES = {
    "AGENTS.md", "CLAUDE.md", "README.md", "INDEX.md", "SPEC.md", "STATE.md",
    "HANDOFF.md", "CHANGELOG.md", "PROPOSAL.md", "SOURCE.md", "LICENSE",
    "STYLE.md", "NAMING.md",
}
BANNED_WORDS = {
    "final", "new", "newest", "latest", "old", "copy", "tmp", "temp", "backup",
    "untitled", "misc", "other", "stuff", "draft", "v2", "v3",
}
CHANGE_VERBS = {"add", "change", "remove", "fix", "refactor", "migrate"}
STATUS_VALUES = {"有效", "草稿", "过期"}
NODE_MARKERS = {"spec", "memory", "changes", "research"}
NODE_REQUIRED = ["AGENTS.md", "CLAUDE.md", "INDEX.md", "spec/SPEC.md", "memory/STATE.md"]
SCOPE_TOP = ["docs", "contracts", "modules"]
PRUNE_DIRS = {".git", "node_modules", "src", "tests", "__pycache__"}
INDEX_EXEMPT_NAMES = {"INDEX.md", "AGENTS.md", "CLAUDE.md", "README.md"}
INDEX_EXEMPT_DIRS = {"archive", "journal", "raw", "extracted", "src", "tests"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+)?$")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF✅❌✨⚠⭐]")
CHAT_VOICE_RE = re.compile(r"^(好的|当然|没问题|下面是|以下是|我将|我已|让我|Sure|Certainly|Of course)")
ADR_RE = re.compile(r"^(\d{4})-[a-z0-9-]+\.md$")
AGENTS_MAX_LINES = 80
DOC_MAX_LINES = 300


@dataclass
class Issue:
    level: str  # E or W
    code: str
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.level} {self.code} {self.path}: {self.message}"


class Linter:
    def __init__(self, root: Path, placeholders: bool, mermaid: bool):
        self.root = root.resolve()
        self.check_placeholders = placeholders
        self.check_mermaid = mermaid
        self.issues: list[Issue] = []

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
                # research/raw 不下钻；research/extracted/<资料>/ 内部不下钻
                if name == "raw" and rel_parts and rel_parts[-1] == "research":
                    continue
                if len(rel_parts) >= 1 and rel_parts[-1] == "extracted" and len(rel_parts) >= 2 and rel_parts[-2] == "research":
                    src = e / "SOURCE.md"
                    if src.exists():
                        yield src, False, is_tpl
                    continue
                yield from self._walk(e, is_tpl)
            else:
                yield e, False, is_tpl

    # ---------- 命名 ----------
    def check_names(self):
        for p, is_dir, in_tpl in self.iter_scope():
            name = p.name
            if name.startswith(".") or name.startswith("_") or in_tpl:
                continue
            if name in FIXED_NAMES:
                continue
            if not NAME_RE.match(name):
                self.add("E", "N001", p,
                         "名称必须是小写英文、数字、短横线（docs/NAMING.md）。路径里不放中文、空格、下划线、大写")
                continue
            stem = name.split(".")[0]
            hit = set(stem.split("-")) & BANNED_WORDS
            if hit:
                self.add("E", "N002", p,
                         f"名称含禁用词 {sorted(hit)}。版本用 git tag，状态写在文档头部，不要写进名字")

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
                self.add("E", "N003", d,
                         f"需求目录名必须以 {sorted(CHANGE_VERBS)} 之一开头，形如 add-export-csv")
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

    # ---------- 全局文件内容规则 ----------
    def check_files(self):
        decision_dirs: dict[Path, dict[str, list[str]]] = {}
        files = [p for p, d, _ in self.iter_scope() if not d]
        for extra in ["AGENTS.md", "CLAUDE.md"]:
            if (self.root / extra).exists():
                files.append(self.root / extra)
        for p in files:
            name = p.name
            rel = self.rel(p)
            if name.startswith("."):
                continue
            if name == "AGENTS.md":
                n = len(self.read(p).splitlines())
                if n > AGENTS_MAX_LINES:
                    self.add("E", "S001", p, f"AGENTS.md 有 {n} 行，上限 {AGENTS_MAX_LINES}。细节放进文档，由 INDEX 指路")
                claude = p.parent / "CLAUDE.md"
                if not claude.exists():
                    self.add("E", "C001", p.parent, "缺少 CLAUDE.md（内容应只有 @AGENTS.md）")
            if name == "CLAUDE.md":
                if self.read(p).strip() != "@AGENTS.md":
                    self.add("E", "C001", p, "CLAUDE.md 内容必须只有一行 @AGENTS.md，规则只维护一份")
                continue
            if not name.endswith((".md", ".mmd")):
                continue
            text = self.read(p)
            lines = text.splitlines()
            if name.endswith(".md"):
                if EMOJI_RE.search(text):
                    self.add("W", "S003", p, "文档里有 emoji，按 STYLE.md 去掉")
                head = [ln for ln in lines if ln.strip()][:5]
                if any(CHAT_VOICE_RE.match(ln.strip()) for ln in head) or re.search(r"^(我将|我已经)", text, re.M):
                    self.add("W", "S004", p, "出现对话腔，文档只写事实和决定（STYLE.md）")
                exempt_len = (
                    name in {"INDEX.md", "CHANGELOG.md"}
                    or "journal" in p.parts or "archive" in p.parts
                )
                if not exempt_len and len(lines) > DOC_MAX_LINES:
                    self.add("W", "S002", p, f"文档 {len(lines)} 行，超过 {DOC_MAX_LINES}，建议拆分并更新索引")
                if self.check_placeholders and "{{" in text:
                    self.add("W", "P001", p, "仍有未替换的 {{...}} 占位符")
                # ADR
                parent = p.parent.name
                if parent == "decisions" and not name.startswith("_"):
                    m = ADR_RE.match(name)
                    if m:
                        decision_dirs.setdefault(p.parent, {}).setdefault(m.group(1), []).append(name)
                        if not re.search(r"^- 状态：", text, re.M):
                            self.add("E", "S005", p, "ADR 必须有「- 状态：」字段")
                    elif name != "README.md":
                        self.add("E", "N004", p, "ADR 文件名格式必须是 NNNN-<短语>.md，如 0007-use-postgres.md")
                if name == "proposal.md" and p.parent.parent.name in {"changes", "archive"} and not p.parent.name.startswith("_"):
                    if not re.search(r"^- 状态：", text, re.M):
                        self.add("E", "S005", p, "proposal.md 必须有「- 状态：」字段")
            if name.endswith(".mmd") and self.check_mermaid:
                self.run_mermaid(p)
        for d, nums in decision_dirs.items():
            for num, names in nums.items():
                if len(names) > 1:
                    self.add("E", "T004", d, f"ADR 编号 {num} 重复：{', '.join(sorted(names))}")

    def run_mermaid(self, p: Path):
        if not shutil.which("mmdc"):
            self.add("W", "M001", p, "未安装 mmdc，跳过 Mermaid 语法检查")
            return
        text = self.read(p)
        if "{{" in text:
            return
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "o.svg"
            try:
                r = subprocess.run(["mmdc", "-i", str(p), "-o", str(out)], capture_output=True, text=True, timeout=60)
            except subprocess.TimeoutExpired:
                self.add("W", "M001", p, "mmdc 超时，跳过")
                return
            if r.returncode != 0:
                self.add("E", "M001", p, "Mermaid 语法错误：" + (r.stderr.strip().splitlines() or ["未知"])[-1])

    # ---------- 索引 ----------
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

    def check_index(self, index_path: Path, base: Path, covered_roots: list[Path],
                    child_nodes: list[Path] | None = None):
        """index_path 的条目相对 base 解析；covered_roots 下的所有受管文件必须被覆盖。"""
        if not index_path.exists():
            return
        rows = self.parse_index(self.read(index_path))
        listed: list[Path] = []
        for cells in rows:
            raw = cells[0].strip("`")
            if "{{" in raw:
                continue
            target = base / raw
            if cells[3] not in STATUS_VALUES:
                self.add("E", "I003", index_path, f"条目「{raw}」的状态「{cells[3]}」不在 {sorted(STATUS_VALUES)} 内")
            if not target.exists():
                self.add("E", "I001", index_path, f"索引指向的路径不存在：{raw}")
            else:
                listed.append(target.resolve())
        child_nodes = [c.resolve() for c in (child_nodes or [])]
        for c in child_nodes:
            ci = (c / "INDEX.md").resolve()
            if not any(ci == l or (l.is_dir() and l in ci.parents) for l in listed):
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
                if not any(rp == l or (l.is_dir() and l in rp.parents) for l in listed):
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
        self.check_index(self.root / "docs" / "INDEX.md", self.root,
                         [self.root / "docs", self.root / "contracts"])
        if (self.root / "docs").is_dir() and not (self.root / "docs" / "INDEX.md").exists():
            self.add("E", "T005", "docs", "缺少 docs/INDEX.md")
        for n in nodes:
            children = [c for c in nodes if c != n and n in c.parents
                        and not any(m != n and m in c.parents and n in m.parents for m in nodes)]
            self.check_index(n / "INDEX.md", n, [n], children)

    # ---------- 入口 ----------
    def run(self) -> list[Issue]:
        nodes = self.find_nodes()
        self.check_names()
        self.check_nodes(nodes)
        self.check_files()
        self.check_indexes(nodes)
        order = {"E": 0, "W": 1}
        self.issues.sort(key=lambda i: (order[i.level], i.code, i.path))
        return self.issues


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--hook", action="store_true", help="hook 模式：只在有错误时输出到 stderr 并退出 2")
    ap.add_argument("--strict", action="store_true", help="警告也算失败")
    ap.add_argument("--placeholders", action="store_true", help="报告未替换的 {{...}} 占位符")
    ap.add_argument("--mermaid", action="store_true", help="用 mmdc 校验 .mmd")
    a = ap.parse_args()

    issues = Linter(Path(a.root), a.placeholders, a.mermaid).run()
    errors = [i for i in issues if i.level == "E"]
    warns = [i for i in issues if i.level == "W"]

    if a.hook:
        if errors:
            print("文档检查未通过，请先修复再继续（规范见 docs/NAMING.md、docs/STYLE.md）：", file=sys.stderr)
            for i in errors[:20]:
                print(f"  {i}", file=sys.stderr)
            if len(errors) > 20:
                print(f"  ……还有 {len(errors) - 20} 条", file=sys.stderr)
            return 2
        return 0

    for i in issues:
        print(i)
    print(f"\n错误 {len(errors)}，警告 {len(warns)}")
    if errors or (a.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
