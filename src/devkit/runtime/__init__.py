"""会被复制进目标项目 toolkit/scripts/ 的检查脚本（ADR 0016）。

约定：
- 只用标准库；每个文件不超过 250 行；文件名与目标项目里的脚本名一致
- 每个模块既能作为脚本运行（python3 toolkit/scripts/x.py），也能被包导入
- 模块之间导入写成：try: from . import x / except ImportError: import x
- 脚本的 main(argv=None) -> int 接受参数列表；包内命令显式传 --root，不依赖 __file__ 推断根目录
- 本文件不会被复制
"""
