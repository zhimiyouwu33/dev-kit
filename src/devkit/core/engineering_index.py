"""向已安装项目的文档索引登记工程规范。"""

from pathlib import Path

from devkit.runtime.lint_index import IndexChecks


# 已退役的 v0.2.0a3 工程调度入口，只对已登记且未修改的原件执行清理。
A3_ENGINEERING = "414f31f5075b522b7c91fb56ad46338c0e462971060822ca47295b61877f97d3"


def registered_index(index: bytes, template: bytes) -> bytes:
    """首次新增规范时仅登记该行，保留项目自有索引的其他内容。"""
    rule = "docs/engineering.md"
    rows = IndexChecks.parse_index(index.decode("utf-8"))
    if any(Path(row[0].strip("`")) in (Path(rule), Path("docs"), Path(".")) for row in rows):
        return index
    lines = template.splitlines()
    header = next((line for line in lines if line.startswith("| 路径 |".encode())), None)
    row = next((line for line in lines if line.startswith(b"| docs/engineering.md |")), None)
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
