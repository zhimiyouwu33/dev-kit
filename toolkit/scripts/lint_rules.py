"""docs_lint 的规则常量与 Issue 数据类。"""

from __future__ import annotations

import re
from dataclasses import dataclass

FIXED_NAMES = {
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
    "INDEX.md",
    "SPEC.md",
    "STATE.md",
    "HANDOFF.md",
    "CHANGELOG.md",
    "PROPOSAL.md",
    "SOURCE.md",
    "LICENSE",
    "STYLE.md",
    "NAMING.md",
}
BANNED_WORDS = {
    "final",
    "new",
    "newest",
    "latest",
    "old",
    "copy",
    "tmp",
    "temp",
    "backup",
    "untitled",
    "misc",
    "other",
    "stuff",
    "draft",
    "v2",
    "v3",
}
CHANGE_VERBS = {"add", "change", "remove", "fix", "refactor", "migrate"}
STATUS_VALUES = {"有效", "草稿", "过期"}
NODE_MARKERS = {"spec", "memory", "changes", "research"}
NODE_REQUIRED = ["AGENTS.md", "CLAUDE.md", "INDEX.md", "spec/SPEC.md", "memory/STATE.md"]
SCOPE_TOP = ["docs", "contracts", "modules"]
PRUNE_DIRS = {".git", "node_modules", "src", "tests", "__pycache__"}
INDEX_EXEMPT_NAMES = {
    "INDEX.md",
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
    "package.json",
}  # package.json：Node 节点包清单
INDEX_EXEMPT_DIRS = {"archive", "journal", "raw", "extracted", "src", "tests"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+)?$")
EMOJI_RE = re.compile("[\U0001f300-\U0001faff✅❌✨⚠⭐]")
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
