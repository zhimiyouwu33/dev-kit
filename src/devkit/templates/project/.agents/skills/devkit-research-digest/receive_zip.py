"""兼容入口。实现由 Kit 的运行时提供。"""

import sys
from pathlib import Path

for parent in Path(__file__).resolve().parents:
    runtime = parent / "toolkit/scripts"
    if (runtime / "receive_zip.py").is_file():
        sys.path.insert(0, str(runtime))
        break

from receive_zip import main, receive, unpack  # noqa: E402, F401

if __name__ == "__main__":
    sys.exit(main())
