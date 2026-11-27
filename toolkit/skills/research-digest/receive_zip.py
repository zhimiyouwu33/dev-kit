"""兼容入口。实现由 Kit 的运行时提供。"""

import runpy
import sys
from pathlib import Path

for parent in Path(__file__).resolve().parents:
    runtime = parent / "toolkit/scripts/receive_zip.py"
    if runtime.is_file():
        functions = runpy.run_path(str(runtime))
        main = functions["main"]
        receive = functions["receive"]
        unpack = functions["unpack"]
        break
else:
    raise ImportError("找不到 Kit 的收件运行时 toolkit/scripts/receive_zip.py")

if __name__ == "__main__":
    sys.exit(main())
