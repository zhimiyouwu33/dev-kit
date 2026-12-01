"""Record which directories a template update created so receipt recovery can prune them."""

import errno
from pathlib import Path

from devkit.core.manifest import project_path


def remember_missing(root, path, seen, item):
    missing = []
    for parent in path.parents:
        if parent in seen:
            break
        seen.add(parent)
        if not parent.exists():
            missing.append(parent.relative_to(root).as_posix())
    if missing:
        item["new_directories"] = dict.fromkeys(missing)


def record_created(root, item):
    for name in item.get("new_directories", {}):
        parent = project_path(root, name)
        if parent.is_dir():
            st = parent.stat()
            item["new_directories"][name] = [st.st_dev, st.st_ino]


def collect_created(root, path, history, created):
    for _, record in history:
        for name, identity in record.get("new_directories", {}).items():
            if identity and project_path(root, name) in path.parents:
                created[name] = identity


def prune_empty(root, created):
    for name in sorted(created, key=lambda n: len(Path(n).parts), reverse=True):
        parent = project_path(root, name)
        if not parent.is_dir():
            continue
        st = parent.stat()
        if [st.st_dev, st.st_ino] != created[name]:
            continue
        try:
            parent.rmdir()
        except OSError as exc:
            if exc.errno not in (errno.ENOTEMPTY, errno.EEXIST):
                raise
