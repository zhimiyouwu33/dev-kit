"""全局文件内容规则与 Mermaid 检查（Linter 的 mixin）。"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

try:
    from .lint_rules import ADR_RE, AGENTS_MAX_LINES, CHAT_VOICE_RE, DOC_MAX_LINES, EMOJI_RE
except ImportError:
    from lint_rules import ADR_RE, AGENTS_MAX_LINES, CHAT_VOICE_RE, DOC_MAX_LINES, EMOJI_RE


class FileChecks:
    def check_files(self):
        decision_dirs: dict[Path, dict[str, list[str]]] = {}
        files = [p for p, d, _ in self.iter_scope() if not d]
        for extra in ["AGENTS.md", "CLAUDE.md"]:
            if (self.root / extra).exists():
                files.append(self.root / extra)
        for p in files:
            name = p.name
            if name.startswith("."):
                continue
            if name == "AGENTS.md":
                n = len(self.read(p).splitlines())
                if n > AGENTS_MAX_LINES:
                    self.add(
                        "E", "S001", p, f"AGENTS.md 有 {n} 行，上限 {AGENTS_MAX_LINES}。细节放进文档，由 INDEX 指路"
                    )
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
                exempt_len = name in {"INDEX.md", "CHANGELOG.md"} or "journal" in p.parts or "archive" in p.parts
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
                if (
                    name == "proposal.md"
                    and p.parent.parent.name in {"changes", "archive"}
                    and not p.parent.name.startswith("_")
                ):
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
