"""Persist a recoverable update receipt outside the project, before each mutation."""

import json
import os
import shutil
import tempfile
from importlib.resources import as_file, files
from pathlib import Path

from devkit.core import update_directories
from devkit.core.brownfield import git
from devkit.core.manifest import project_path
from devkit.core.update_source import digest
from devkit.runtime import brownfield_gate, intake_paths
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.brownfield_gate import save


def state_dir():
    return Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local/state"))) / "devkit/update"


def configuration():
    return Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "devkit/update.json"


def infra_record(root, revision):
    return brownfield_gate.store(root).parent / "update" / (revision + ".json")


def change_objects(root, before, after):
    rows = git(
        root,
        "diff-tree",
        "--no-commit-id",
        "--no-renames",
        "--raw",
        f"--abbrev={len(after)}",
        "-r",
        "-z",
        before,
        after,
    )
    pairs = iter(rows.rstrip("\0").split("\0")) if rows else iter(())
    return {path: header for header, path in zip(pairs, pairs, strict=True)}


def record_infrastructure(root, before, revision, paths, target):
    objects = change_objects(root, before, revision)
    if set(objects) != set(paths) or git(root, "rev-parse", revision + "^") != before:
        raise ValueError("新提交包含未经模板计划确认的路径，停止区域同步")
    brownfield_gate.save(
        infra_record(root, revision), {"before": before, "revision": revision, "objects": objects, "source": target}
    )


def proves_infrastructure(root, previous, base):
    cursor = base
    while cursor != previous:
        path = infra_record(root, cursor)
        if not path.exists():
            return False
        record = json.loads(path.read_text())
        parent = git(root, "rev-parse", cursor + "^")
        source = json.loads(git(root, "show", cursor + ":.devkit/manifest.json")).get("update_source")
        if (
            (record.get("before"), record.get("revision"), record.get("objects"), record.get("source"))
            != (parent, cursor, change_objects(root, parent, cursor), source)
            or not source
            or not lib.is_ancestor(previous, parent, root)
        ):
            return False
        cursor = parent
    return True


def protect_inbox_restore(root, actions):
    changes = dict(actions)
    for rel in (intake_paths.RAW, intake_paths.EXTRACTED):
        directory = root / rel
        marker = directory / ".gitignore"
        if marker not in changes or not directory.is_dir():
            continue
        if not any(entry != marker for entry in directory.iterdir()):
            continue
        before = changes[marker]
        if before is not None and before.read_bytes() == intake_paths.MARKER:
            continue
        # A pre-existing rule ignoring the whole directory survives removal of its marker.
        parents = (root / ".gitignore", *(p / ".gitignore" for p in directory.parents if p.is_relative_to(root)))
        if (
            not any(p in changes for p in parents)
            and not intake_paths.git(
                root, "check-ignore", "--no-index", "-q", "--", str(rel), required=False
            ).returncode
        ):
            continue
        raise ValueError(f"恢复可能使 {rel} 内的资料失去 Git 忽略保护。请先保全并移至仓外，再重试恢复")


class Receipt:
    def __init__(self, path, data):
        self.path, self.data = path, data

    @classmethod
    def create(cls, **data):
        state = state_dir()
        state.mkdir(parents=True, exist_ok=True, mode=0o700)
        folder = Path(tempfile.mkdtemp(prefix="run-", dir=state))
        receipt = cls(folder / "update.json", {**data, "stages": []})
        receipt.stage("开始")
        print(f"更新日志 {receipt.path}", flush=True)
        return receipt

    @classmethod
    def load(cls, file):
        path = Path(file).resolve(strict=True)
        if (
            path.name != "update.json"
            or path.parent.parent != state_dir().resolve()
            or path.stat().st_uid != os.getuid()
        ):
            raise ValueError("仅接受本用户更新日志目录下的原始回执")
        return cls(path, json.loads(path.read_text()))

    def stage(self, name, **data):
        self.data["stages"].append({"stage": name, **data})
        save(self.path, self.data)

    def preserve_controller(self):
        control = self.path.parent / "controller"
        if not control.exists():
            with as_file(files("devkit")) as package, tempfile.TemporaryDirectory(dir=self.path.parent) as tmp:
                staged = Path(tmp) / "controller"
                shutil.copytree(package, staged / "devkit", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                os.replace(staged, control)
        recovery = self.path.parent / "recover.py"
        if not recovery.exists():
            recovery.write_text(
                "import sys\nfrom pathlib import Path\nroot = Path(__file__).resolve().parent\n"
                "sys.path.insert(0, str(root / 'controller'))\nfrom devkit.cli import main\n"
                "raise SystemExit(main(['update','--restore-cli',str(root/'update.json'),*sys.argv[1:]]))\n"
            )
        print(f"独立 CLI 恢复：python3 -IB {recovery} --apply")
        self.stage("独立恢复入口", path=str(recovery))

    def backup(self, root, paths):
        folder = Path(tempfile.mkdtemp(prefix="template-", dir=self.path.parent))
        files = {}
        seen_parents = {root}
        for rel in sorted(set(paths)):
            path = project_path(root, rel)
            files[rel] = {"before": digest(path) if path.is_file() else None}
            update_directories.remember_missing(root, path, seen_parents, files[rel])
            if path.is_file():
                dest = folder / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, dest)
        self.stage("模板备份", directory=str(folder), files=files)
        return files

    def after(self, root, files):
        for rel, item in files.items():
            path = project_path(root, rel)
            item["after"] = digest(path) if path.is_file() else None
            update_directories.record_created(root, item)
        save(self.path, self.data)

    def require_checkout(self, root, identity, *, template=False):
        """Bind retry and either recovery to the original checkout and any proven public advance."""
        from devkit.core.update_regions import require_local_writer

        if not root:
            return  # Caller has checked the exact original scope (CLI-only).
        public = [stage for stage in self.data["stages"] if stage["stage"] == "公共提交"]
        if template and any(s["stage"] in {"公共提交", "区域已快进"} for s in self.data["stages"]):
            raise ValueError("公共提交已建立，请用 git revert 撤销指定基础设施提交，并重新验证、快进区域")
        require_local_writer(identity)
        expected = self.data.get("checkout")
        revision = self.data.get("revision")
        for stage in public:
            if stage["previous"] != revision or not proves_infrastructure(root, revision, stage["revision"]):
                raise ValueError("日志中的公共提交缺少连续的基础设施证据，请人工核对")
            revision = stage["revision"]
        if expected is not None:
            if public:
                expected = {**expected, "revision": revision}
            if identity != expected:
                raise ValueError("原工作树、分支、提交或派发身份已变，停止恢复或重试")
            return
        # Legacy receipts did not bind a branch. Accept only an unambiguous public baseline.
        if (
            revision
            and identity.get("revision") == revision
            and identity.get("branch") == "refs/heads/main"
            and identity["worktree"] == str(root)
        ):
            branches = git(
                root, "for-each-ref", "--format=%(refname)", "--points-at", revision, "refs/heads"
            ).splitlines()
            verified_main = any(
                s["stage"] == "区域已快进" and s.get("revision") == revision for s in self.data["stages"]
            )
            if branches == ["refs/heads/main"] or (public and verified_main):
                return
        raise ValueError("旧日志缺少可核实的原工作树或唯一公共分支身份。请按原日志的备份、来源与摘要人工核对。")

    def restore(self, root, yes):
        backups = [s for s in self.data["stages"] if s["stage"] == "模板备份"]
        if not backups:
            raise ValueError("日志中没有模板备份")
        if any(s["stage"] in {"公共提交", "区域已快进"} for s in self.data["stages"]):
            raise ValueError("公共提交已建立，请用 git revert 撤销指定基础设施提交，并重新验证、快进区域")
        histories = {}
        for stage in backups:
            for rel, item in stage["files"].items():
                histories.setdefault(rel, []).append((stage["directory"], item))
        actions = []
        created = {}
        for rel, history in histories.items():
            folder, item = history[0]
            latest = history[-1][1]
            path = project_path(root, rel)
            update_directories.collect_created(root, path, history, created)
            current = digest(path) if path.is_file() else None
            if current == item["before"]:
                continue
            continuous = all(
                prev.get("after") == later["before"] and "after" in prev
                for (_, prev), (_, later) in zip(history, history[1:], strict=False)
            )
            if not continuous or "after" not in latest or current != latest["after"]:
                raise ValueError(f"{rel} 状态已变，请对照 {folder} 人工恢复")
            src = Path(folder) / rel if item["before"] else None
            if src and digest(src) != item["before"]:
                raise ValueError("备份校验失败")
            actions.append((path, src))
        protect_inbox_restore(root, actions)
        print(f"恢复模板 {len(actions)} 项，首次备份 {backups[0]['directory']}")
        if created:
            print(f"核对 {len(created)} 个本次新增目录，只移除恢复后仍为空的目录")
        if yes and (actions or created):
            for path, src in actions:
                if src:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, path)
                else:
                    path.unlink()
            update_directories.prune_empty(root, created)
            self.stage("已恢复模板")
