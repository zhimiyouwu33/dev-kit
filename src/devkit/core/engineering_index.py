"""向已安装项目的文档索引登记工程规范。"""

from pathlib import Path

from devkit.runtime.lint_index import IndexChecks

# 已退役的 v0.2.0a3 工程调度入口，只对已登记且未修改的原件执行清理。
A3_ENGINEERING = "414f31f5075b522b7c91fb56ad46338c0e462971060822ca47295b61877f97d3"


UPGRADE_DOCS = (
    "docs/manual/update.md",
    "docs/manual/continuity.md",
    "docs/manual/design-readiness.md",
    "docs/manual/requirements-handoff.md",
    "docs/manual/stage-projects.md",
    "docs/manual/upstream.md",
    "docs/research/README.md",
)


def registered_index(index: bytes, template: bytes, rule: str = "docs/engineering.md") -> bytes:
    """首次新增规范时仅登记该行，保留项目自有索引的其他内容。"""
    rows = IndexChecks.parse_index(index.decode("utf-8"))
    if any(Path(row[0].strip("`")) in (Path(rule), *Path(rule).parents) for row in rows):
        return index
    lines = template.splitlines()
    header = next((line for line in lines if line.startswith("| 路径 |".encode())), None)
    row = next((line for line in lines if line.startswith(f"| {rule} |".encode())), None)
    if not header or not row:
        return index
    newline = b"\r\n" if b"\r\n" in index else b"\n"
    existing = index.splitlines(keepends=True)
    for pos, line in enumerate(existing[:-1]):
        if line.strip() == header and existing[pos + 1].lstrip().startswith(b"|---"):
            end = sum(map(len, existing[: pos + 2]))
            prefix = b"" if index[:end].endswith(b"\n") else newline
            return index[:end] + prefix + row + newline + index[end:]
    table = newline.join((b"", b"", header, b"|---|---|---|---|---|", row, b""))
    return index + table


def register_inbox_readme(current: bytes, template: bytes) -> bytes:
    """Append only the shared entry point, retaining every byte of a local README."""
    current.decode("utf-8")
    section = template.partition("## 外部资料".encode())[1:]
    if not section[0] or b"docs/research/README.md" in current:
        return current
    newline = b"\r\n" if b"\r\n" in current else b"\n"
    return current + newline * 2 + b"".join(section).replace(b"\n", newline)
