"""Export a verified private receipt, retaining its source identity in project workspaces."""

import os
import shutil
import tempfile
from pathlib import Path

try:
    from . import intake_context, intake_paths
    from .intake_records import scope_path
    from .intake_snapshot import path_ignored
except ImportError:
    import intake_context
    import intake_paths
    from intake_records import scope_path
    from intake_snapshot import path_ignored


def copy_private(source, destination):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    with source.open("rb") as original, os.fdopen(os.open(destination, flags, 0o600), "wb") as exported:
        shutil.copyfileobj(original, exported)


def export(ctx, row, ident, output):
    output = intake_context.absolute(output)
    project = output.is_relative_to(ctx.root)
    if project:
        ctx.authority(None)
        parent = ctx.root / intake_paths.EXTRACTED
        if ctx.node or ctx.pointer or output != parent / ident:
            raise ValueError("项目展开目录须为当前总包的 docs/research/extracted/<完整来源号>")
        if any(
            output.is_relative_to(tree) for tree in ctx.worktrees if tree != ctx.root and tree.is_relative_to(ctx.root)
        ):
            raise ValueError("项目展开目录位于其他工作树")
        intake_paths.protected_directory(ctx.root, parent)
    else:
        intake_context.source_scope(ctx, output)
        if any(output.is_relative_to(path) for path in (*ctx.worktrees, ctx.state_root)):
            raise ValueError("请导出到当前工作树和私有状态以外的新位置")
    if row["raw"] and not project:
        blob = scope_path(ctx, "blobs", row["raw"]["sha256"])
        with tempfile.TemporaryDirectory(prefix=".devkit-intake-export-", dir=output.parent) as temp:
            draft = Path(temp) / "export"
            copy_private(blob, draft)
            os.link(draft, output)
        return
    entries = []
    for member in row["members"]:
        rel = Path(member["path"] or row["original_name"])
        if not rel.parts or rel.is_absolute() or ".." in rel.parts:
            raise ValueError("原件清单包含外部路径")
        if project and any(part.casefold() == ".git" for part in rel.parts):
            raise ValueError("项目展开件不能包含嵌套 Git 目录，可核验后导出至仓外")
        entries.append((rel, member))
    if project:
        path_ignored(ctx, output, ["", *(r for r, _ in entries)])
    output.mkdir(mode=0o700)
    try:
        for rel, member in entries:
            dest = output / rel
            if member["kind"] == "directory":
                dest.mkdir(mode=0o700)
            else:
                copy_private(scope_path(ctx, "blobs", member["sha256"]), dest)
    except BaseException:
        shutil.rmtree(output)
        raise
