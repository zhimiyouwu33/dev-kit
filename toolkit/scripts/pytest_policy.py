"""默认 pytest 子进程的选择策略，按 pytest 解析后的参数判断。"""

from __future__ import annotations

import shutil
import sys
from importlib.resources import files as resources
from pathlib import Path

# 私有子进程状态。调用方将合法的空项目或排除结果映射为成功。
EMPTY_DEFAULT = 86
COLLECT_ONLY = 87


def default_cmd(root: Path) -> list[str]:
    """默认 pytest 命令：有 .venv 用它；没有但是 uv 项目就用 uv run；否则用当前解释器。"""
    policy = str(Path(__file__).with_name("pytest_policy.py").resolve())
    venv_py = root / ".venv" / "bin" / "python"
    if venv_py.exists():
        return [str(venv_py), policy]
    uv = shutil.which("uv")
    if (root / "pyproject.toml").is_file() and uv:
        return [uv, "run", "--frozen", "python", policy]
    return [sys.executable, policy]


def with_policy_file(cmd: list[str], run_dir: Path) -> list[str]:
    policy = Path(cmd[-1])
    if __package__ and not policy.is_file():
        # zipapp 中的 Python 资源没有物理路径，目标项目的解释器需要实际脚本。
        extracted = run_dir / policy.name
        extracted.write_bytes(resources(__package__).joinpath(policy.name).read_bytes())
        cmd[-1] = str(extracted)
    return cmd


def main() -> int:
    # 直接运行本文件时，保留 python -m pytest 对项目本地导入的行为。
    sys.path[0] = str(Path.cwd())
    import pytest

    require_all = sys.argv[1:2] == ["--devkit-require-all"]
    if require_all:
        del sys.argv[1]

    class SelectionPolicy:
        def pytest_deselected(self, items):
            if require_all and items:
                raise pytest.UsageError("架构检查的用例被测试筛选排除，请核对项目测试配置")

        explicit_selection = False
        collect_only = False

        @pytest.hookimpl(tryfirst=True)
        def pytest_cmdline_main(self, config):
            options = vars(config.option)
            # Use pytest's parser and collector for CLI paths and exact node IDs.
            cli_paths = config._parser.parse_known_args(sys.argv[1:]).file_or_dir
            if cli_paths:
                config.args = cli_paths
                config.option.file_or_dir = cli_paths
            paths = options.get("file_or_dir")
            self.collect_only = bool(options.get("collectonly"))
            self.explicit_selection = bool(
                paths or options.get("keyword") or options.get("markexpr") or options.get("lf")
            )
            testmon_active = any(
                options.get(key)
                for key in (
                    "testmon",
                    "testmon_noselect",
                    "testmon_nocollect",
                    "testmon_forceselect",
                    "tmnet",
                )
            )
            if not testmon_active or options.get("no-testmon"):
                return
            if paths and options.get("testmon_noselect") and not options.get("testmon_forceselect"):
                return
            raise pytest.UsageError(
                "testmon 自动选择可能漏掉模板、配置或子进程的消费者。"
                "请明确传入消费者路径，并使用 --testmon-noselect（不使用 --testmon-forceselect）"
                "或 --no-testmon。"
            )

        @pytest.hookimpl(hookwrapper=True, tryfirst=True)
        def pytest_sessionfinish(self, session, exitstatus):
            yield
            # testmon 即使关闭筛选，也可能把本次无匹配的退出码改为成功。
            if exitstatus == pytest.ExitCode.NO_TESTS_COLLECTED and not session.exitstatus:
                session.exitstatus = exitstatus

    policy = SelectionPolicy()
    code = pytest.main(sys.argv[1:], plugins=[policy])
    if code == pytest.ExitCode.OK and policy.collect_only:
        return COLLECT_ONLY
    if code == pytest.ExitCode.NO_TESTS_COLLECTED and not policy.explicit_selection and not policy.collect_only:
        return EMPTY_DEFAULT
    return code


if __name__ == "__main__":
    sys.exit(main())
