"""Observe a project manifest and distinguish a verified launcher from a control slot."""

import json
import os
import sys
from pathlib import Path

from devkit.core import update_regions as regions
from devkit.core.manifest import MANIFEST, project_path
from devkit.core.release_candidates import observation
from devkit.core.upgrade_plan import effective_version


def project(start, launcher=None):
    directory = start.resolve(strict=True)
    root = next((p for p in (directory, *directory.parents) if project_path(p, MANIFEST).is_file()), None)
    if root is None:
        return {"status": "unmanaged", "directory": str(directory)}
    item = json.loads(project_path(root, MANIFEST).read_text())
    bind = regions.checkout_identity(root).get("dispatch")
    binding = None
    if bind:
        payload = json.loads(regions.git(root, "cat-file", "blob", bind))
        binding = {"receipt": bind, "program": payload.get("program"), "ticket": payload.get("ticket")}
    codex_dir = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    receipt = codex_dir / "devkit-install.json"
    claims = json.loads(receipt.read_text()) if receipt.is_file() else {}
    version = observation(lambda: effective_version(item))
    return {
        "status": "managed",
        "root": str(root),
        "template_version": version.get("value"),
        "template_version_evidence": version,
        "template_source": item.get("update_source"),
        "pending_adoption": item.get("pending", []),
        "binding": binding,
        "launcher_binding": launcher or {"status": "unknown", "reason": "本次查询未经过项目固定启动器"},
        "tracking_policy": {"status": "unknown", "reason": "项目清单未登记自动跟踪线路"},
        "codex_receipt": str(receipt) if claims else None,
        "codex_claims": sorted(
            key for key, value in claims.items() if isinstance(value, list) and value and value[0] == str(root)
        ),
    }


def discover_bound(verified_root=None):
    """Enter discovery in the verified slot, after the pinned launcher has entered its root."""
    from devkit.cli import build_parser

    _, entry, binding, *argv = sys.argv
    sys.argv = [entry, *argv]
    args = build_parser().parse_args(argv)
    if (
        verified_root is None
        or observation(lambda: project(args.root or Path.cwd()).get("root")).get("value") == verified_root
    ):
        args.launcher_binding = json.loads(binding)
    raise SystemExit(args.func(args))


if __name__ == "__main__":
    # Run in the target wheel, including a16, using the attested worktree from the daily entry.
    discover_bound(sys.argv.pop(1))
