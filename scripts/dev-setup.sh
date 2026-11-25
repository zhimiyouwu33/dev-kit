#!/usr/bin/env bash
# 一条命令建立开发环境，可重复运行。
# 用法：bash scripts/dev-setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v git >/dev/null 2>&1; then
  echo "缺少 git。请先安装：https://git-scm.com/downloads" >&2
  exit 1
fi
if ! command -v uv >/dev/null 2>&1; then
  echo "缺少 uv。请先安装：curl -LsSf https://astral.sh/uv/install.sh | sh （或见 https://docs.astral.sh/uv/）" >&2
  exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
  echo "需要 python3 3.12 或更高：git 钩子与检查脚本直接调用 python3（当前：$(python3 --version 2>&1)）" >&2
  exit 1
fi

echo "== 安装依赖（uv sync --frozen）"
uv sync --frozen

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "== 启用提交前钩子（core.hooksPath=githooks）"
  git config core.hooksPath githooks
fi

echo "== 自检（scripts/check.sh）"
bash scripts/check.sh

echo "== 测试（toolkit/scripts/run_tests.py）"
python3 toolkit/scripts/run_tests.py

echo "开发环境就绪：依赖已同步，钩子已启用，自检与测试全部通过。"
