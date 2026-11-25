#!/bin/sh
# 接手包自检：本项目自己的文档、种子的文档、两边的适配文件是否最新。
# 用法：bash scripts/check.sh [--mermaid]
set -e
cd "$(dirname "$0")/.."
EXTRA="$1"

echo "== 1. 本项目文档检查"
python3 toolkit/scripts/docs_lint.py --strict $EXTRA

echo "== 2. 本项目适配文件是否最新"
python3 toolkit/scripts/gen_adapters.py --check

echo "== 2b. 本项目依赖是否都已登记台账"
python3 toolkit/scripts/deps_check.py

echo "== 2c. 本项目运行时副本是否最新"
uv run --frozen devkit vendor --check

echo "== 2d. 命令参考是否最新"
uv run --frozen devkit docs --check
uv run --frozen devkit docs --root src/devkit/templates/project --check  # 模板里的命令参考也不能过期

echo "== 2d. 代码风格（与 CI 的 lint 任务一致）"
uv run --frozen ruff check src tests
uv run --frozen ruff format --check src tests

echo "== 3. 种子文档检查"
python3 seed/toolkit-template/toolkit/scripts/docs_lint.py --root seed/toolkit-template --strict $EXTRA

echo "== 4. 种子适配文件是否最新"
python3 seed/toolkit-template/toolkit/scripts/gen_adapters.py --check

echo "全部通过"
