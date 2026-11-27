# 施工与核验

派发引用由 spawn 写入并由 brief 读取。公共设计和局部版本沿用原工程规范、审核文件及变更单。契约语法归 contracts_check。复用联合候选，不新增服务和依赖。补充回归位于 tests，手册记录获准工作流；固定同一最终提交后重跑四项并独立复核。

在候选仓库执行 `bash scripts/check-delivery.sh`（需要 Git、uv 和锁定的 Python 环境）。入口输出实际导入路径、提交、JUnit、逐条命令及原始输出，可设置 WK_EVIDENCE_PARENT 选择已存在的证据父目录。所有区域、负责人决定和回执业务均为独立合成夹具。
