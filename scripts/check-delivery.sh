#!/bin/sh
# From a local clone with Git and uv. All business data and approvals are synthetic.
set -eu
cd "$(dirname "$0")/.."
root=$(pwd -P)
umask 077
out=$(mktemp -d "${WK_EVIDENCE_PARENT:-${TMPDIR:-/tmp}}/wk-delivery-XXXXXXXX")
echo "验收证据 $out"
mkdir "$out/tmp"
export TMPDIR="$out/tmp" WK_DELIVERY_EVIDENCE="$out"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null PYTHONDONTWRITEBYTECODE=1
uv sync --frozen
export PATH="$root/.venv/bin:$PATH"
export PYTHONPATH="$root/tests"
python - "$root" <<'PY' > "$out/identity.txt"
import importlib, pathlib, shutil, subprocess, sys
root = pathlib.Path(sys.argv[1])
for args in (["rev-parse", "HEAD"], ["status", "--porcelain"]):
    print("git", *args, subprocess.check_output(["git", *args], text=True).strip())
print("python", sys.executable, sys.version)
print("entry", shutil.which("devkit"))
for name in ("devkit", "devkit.cli", "devkit.runtime.spawn", "devkit.runtime.local_reviews"):
    path = pathlib.Path(importlib.import_module(name).__file__).resolve()
    assert path.is_relative_to(root / "src"), path
    blob = subprocess.check_output(["git", "hash-object", str(path)], text=True).strip()
    tracked = subprocess.check_output(["git", "rev-parse", f"HEAD:{path.relative_to(root)}"], text=True).strip()
    assert blob == tracked, path
    print(name, path, blob)
PY
cat "$out/identity.txt"
status=0
python toolkit/scripts/run_tests.py -- -p delivery_trace -v -s \
    tests/test_delivery_dispatch.py tests/test_delivery_dependencies.py \
    tests/test_r2_public_oracle.py \
    tests/test_r2_private_revisions.py tests/test_delivery_joint.py > "$out/summary.txt" 2>&1 || status=$?
cat "$out/summary.txt"
echo "原始命令、输出与退出码 $out/raw"
exit "$status"
