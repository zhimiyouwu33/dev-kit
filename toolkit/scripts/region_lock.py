"""Coordinate regional Git operations across all linked worktrees (Linux and macOS)."""

import fcntl
import os
import subprocess
from contextlib import contextmanager


@contextmanager
def directory_lock(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("另一更新或派发正在执行，请稍后重试") from exc
        yield
    finally:
        os.close(fd)


def region_lock(root):
    common = subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=root, text=True
    ).strip()
    return directory_lock(common)
