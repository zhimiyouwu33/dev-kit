#!/usr/bin/env bash
# 在独立环境中验收 wheel、指定提交的 Git 安装和单文件程序。
set -euo pipefail
if [[ $# != 3 ]]; then
    echo "用法：$0 <制品目录> <git+URL@完整提交> <预期版本>" >&2
    exit 2
fi
dist=$(cd "$1" && pwd -P)
source_url=$2
version=$3
if [[ ! "$source_url" =~ ^git\+(file:///|https://|ssh://)[^[:space:]]+@[0-9a-f]{40}$ ]]; then
    echo "Git 来源需为含完整提交号的绝对 URL" >&2
    exit 2
fi
unset VIRTUAL_ENV PYTHONPATH PYTHONHOME
export PYTHONNOUSERSITE=1
python3 -I - "$dist" "$version" <<'PY'
import hashlib
import sys
from pathlib import Path

dist = Path(sys.argv[1])
version = sys.argv[2]
files = [f"devkit-{version}-py3-none-any.whl", f"devkit-{version}.tar.gz", "devkit.pyz"]
if {p.name for p in dist.iterdir()} != {*files, "SHA256SUMS"}:
    sys.exit("制品目录与预期的四个文件不符")
expected = []
for name in files:
    with (dist / name).open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    expected.append(f"{digest}  {name}")
if sorted(expected) != sorted((dist / "SHA256SUMS").read_text(encoding="utf-8").splitlines()):
    sys.exit("制品校验和不符")
PY

scratch=$(mktemp -d "${TMPDIR:-/tmp}/devkit-release.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"

check_install() {
    local method=$1 lang=$2
    shift 2
    local actual
    actual=$("$@" --version)
    if [[ "$actual" != "devkit $version" ]]; then
        echo "$method 安装版本不符：$actual" >&2
        return 1
    fi
    "$@" init "$method" --name "验收项目" --lang "$lang"
    "$@" lint --root "$method" --strict
    "$@" gen --root "$method" --check
    echo "$method 安装验收通过"
}

install_tool() {
    local method=$1 lang=$2 source=$3
    export UV_TOOL_DIR="$scratch/$method-tools" UV_TOOL_BIN_DIR="$scratch/$method-bin" UV_CACHE_DIR="$scratch/$method-cache"
    uv tool install --no-config --python python3 "$source"
    check_install "$method" "$lang" "$UV_TOOL_BIN_DIR/devkit"
}

install_tool wheel python "$dist/devkit-$version-py3-none-any.whl"
install_tool git node "$source_url"
check_install zipapp python python3 -I -S "$dist/devkit.pyz"
