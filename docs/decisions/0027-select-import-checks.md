# 0027. 项目级源码边界检查

- 状态：已采纳
- 日期：2026-11-26

负责人批准在 Python 验收项目中锁定 Import Linter 2.17。试点用其依赖 Grimp 3.20 核对历史导入的具体位置数。JS/TS 试点复用项目已有的 Biome 2.6.9。项目自行维护工具环境、锁和适用规则。Kit 的安装保持标准库运行时。

项目将运行这些工具的真实测试列入 `layout.toml` 的 `boundary_tests`，将规则、锁与历史例外列入 `inputs`。逐边批准公开接口的依据见 [ADR 0026](0026-approve-public-edges.md)。范围有变化时，既有设计审核和批准会过期。

仅用 Import Linter 忽略一条精确旧边，会放过同一调用模块的第二处违规导入。试点为此固定原提交、调用方、提供方和次数，并记录责任人、期限和整改路径。无关修改和已批准的公开导入通过。新私有边、同边恶化、非法环和到期例外被拒。Biome 实证范围为选定的静态导入路径，动态拼接和跨语言图仍需另行取证。

来源核对于 2026-11-26。[Import Linter 2.17 与许可证](https://pypi.org/project/import-linter/2.17/)；[Grimp 3.20](https://pypi.org/project/grimp/3.20/)；[Biome 导入规则](https://biomejs.dev/linter/rules/no-restricted-imports/javascript/)。
