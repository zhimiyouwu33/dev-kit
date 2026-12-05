"""Read immutable project asset revisions. Only a receiver-approved package may add a directory."""

import os
import shutil
import tempfile
from pathlib import Path

from devkit.core import asset_package as package
from devkit.core.asset_index import validate_indexes
from devkit.runtime import intake_paths, intake_records, receive_zip


def store(ctx):
    intake_records.scope_path(ctx, "sources")
    return intake_paths.absolute(intake_paths.state_location(ctx.common)[1] / "assets")


def selected(ctx, ident):
    if not package.IDENT.fullmatch(ident):
        raise ValueError("资产标识无效")
    return intake_paths.absolute(store(ctx) / ident)


def revisions(folder):
    items = {}
    if folder.exists():
        for path in sorted(folder.iterdir()):
            if not package.SHA.fullmatch(path.name):
                raise ValueError("资产目录存在未知项目")
            spec = package.load(intake_paths.absolute(path / "asset.json"))
            package.validate(spec)
            if spec["id"] != folder.name or package.revision(spec) != path.name:
                raise ValueError("已接入修订与原指纹不符")
            items[path.name] = spec
    return items


def tips(items):
    return sorted(set(items).difference(p for spec in items.values() for p in spec["parents"]))


def summary(spec, folder):
    return {k: v for k, v in spec.items() if k != "files"} | {
        "revision": package.revision(spec),
        "members": len(spec["files"]),
        "directory": str(folder / package.revision(spec)),
    }


def show(ctx, ident=None, rev=None):
    if ident is None:
        root = store(ctx)
        return {"assets": sorted(p.name for p in root.iterdir()) if root.exists() else []}
    folder = selected(ctx, ident)
    items = revisions(folder)
    if rev is not None:
        spec = items[rev]
        verify(folder / rev, spec)
        return summary(spec, folder) | {"files": spec["files"]}
    return {"id": ident, "tips": tips(items), "revisions": [summary(s, folder) for s in items.values()]}


def verify(folder, spec):
    seen = {}
    if {p.name for p in folder.iterdir()} - {"files", "asset.json", "transfer.txt"}:
        raise ValueError("已有修订目录出现未登记成员")
    for path in (folder / "files").rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError("已有资产出现链接或特殊文件")
        if path.is_file():
            seen[path.relative_to(folder / "files").as_posix()] = receive_zip.digest(path)
    if (folder / "files").is_symlink() or seen != spec["files"]:
        raise ValueError("已有修订的内容发生变化")


def relation(folder, spec):
    items = revisions(folder)
    rev = package.revision(spec)
    for old in items.values():
        if old["upstream"] != spec["upstream"] or any(
            spec["versions"][v] != old["versions"][v] for v in spec["versions"].keys() & old["versions"].keys()
        ):
            raise ValueError("同一身份的来源或已知版本指纹发生冲突")
    if rev in items:
        verify(folder / rev, spec)
        return "present"
    parents = set(spec["parents"])
    if parents - items.keys() or (items and not parents):
        raise ValueError("缺少父修订或资产根身份冲突，请先接入原包")
    if not items:
        return "first"
    for parent in parents:
        verify(folder / parent, items[parent])
    if parents == set(tips(items)):
        return "advance"
    return "fork"


def receive(ctx, archive, expected, *, apply=False, keep_fork=False, transfer=None):
    archive = intake_paths.absolute(archive)
    if not package.SHA.fullmatch(expected):
        raise ValueError("需要独立核对的完整包 SHA-256")
    # Create our private stage under the physical system temp root (e.g. macOS /var).
    with tempfile.TemporaryDirectory(dir=Path(tempfile.gettempdir()).resolve(strict=True)) as temp:
        stage = Path(temp) / "checked"
        snapshot = Path(temp) / "input.zip"
        if not archive.is_file() or archive.stat().st_size > package.MAX_BYTES:
            raise ValueError("输入必须是范围内的普通文件")
        shutil.copyfile(archive, snapshot)
        if receive_zip.digest(snapshot) != expected:
            raise ValueError("包与预期 SHA-256 不符")
        spec = package.inspect(snapshot, stage)
        validate_indexes(stage / "files", spec)
        folder = selected(ctx, spec["id"])
        status = relation(folder, spec)
        known = revisions(folder)
        maintainers = {known[p]["maintainer"] for p in spec["parents"] if p in known}
        change_owner = bool(maintainers - {spec["maintainer"]})
        if apply:
            if ctx.node or ctx.pointer:
                raise ValueError("共享资产接入由项目总包写者接回")
            with intake_records.lock_context(ctx, None):
                status = relation(folder, spec)
                if status == "fork" and not keep_fork:
                    raise ValueError("检测到分叉；保留原包，显式 --keep-fork 可并存")
                if status != "present" and change_owner and (not transfer or not transfer.strip()):
                    raise ValueError("维护人变化，需要总包核对交接依据并提供 --transfer 记录")
                if status != "present":
                    # Stage outside the discoverable asset namespace, on the same filesystem.
                    folder.parent.mkdir(mode=0o700, exist_ok=True)
                    with tempfile.TemporaryDirectory(dir=folder.parent.parent) as work:
                        draft_id = Path(work) / "asset"
                        draft_revision = draft_id / package.revision(spec)
                        shutil.copytree(stage, draft_revision)
                        if change_owner:
                            # Receiver-local authorization never enters the portable package.
                            (draft_revision / "transfer.txt").write_text(transfer.strip() + "\n", encoding="utf-8")
                        if status == "first":
                            os.rename(draft_id, folder)
                        else:
                            os.rename(draft_revision, folder / draft_revision.name)
        return summary(spec, folder) | {
            "relation": status,
            "applied": apply,
            "sha256": expected,
            "maintainer_changed": change_owner,
            "files": spec["files"],
        }


def compare(ctx, ident, before, after):
    a = show(ctx, ident, before)
    b = show(ctx, ident, after)
    old, new = a["files"], b["files"]
    return {
        "id": ident,
        "before": before,
        "after": after,
        "version_pins_before": a["versions"],
        "version_pins_after": b["versions"],
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
    }
