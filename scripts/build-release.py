"""构建 devkit 的轮子、源码包、单文件程序与 SHA256SUMS。"""

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipapp
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(out: Path) -> None:
    if out.resolve().is_relative_to(ROOT / "src"):
        raise ValueError("制品目录不能位于 src/ 下")
    if out.is_symlink() or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        raise ValueError(f"输出目录必须不存在或为空：{out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".devkit-build-") as scratch:
        work = Path(scratch)
        packages = work / "packages"
        subprocess.run(["uv", "build", "--out-dir", str(packages), str(ROOT)], check=True)
        (wheel,) = packages.glob("*.whl")
        (sdist,) = packages.glob("*.tar.gz")

        app = work / "app"
        with zipfile.ZipFile(wheel) as z:
            z.extractall(app, members=[name for name in z.namelist() if name.startswith("devkit/")])
        shutil.copyfile(app / "devkit/__main__.py", app / "__main__.py")

        release = work / "release"
        release.mkdir()
        pyz = release / "devkit.pyz"
        zipapp.create_archive(app, pyz, interpreter="/usr/bin/env python3", compressed=True)
        wheel.rename(release / wheel.name)
        sdist.rename(release / sdist.name)
        lines = []
        for artifact in sorted(release.iterdir()):
            with artifact.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            lines.append(f"{digest}  {artifact.name}\n")
        (release / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")
        release.rename(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist", help="制品目录，默认仓库的 dist/")
    out = parser.parse_args().out_dir.absolute()
    try:
        build(out)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"构建失败：{exc}", file=sys.stderr)
        return 1
    print(f"制品与校验和已写入 {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
