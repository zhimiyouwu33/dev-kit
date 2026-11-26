# 0025. 工程技能独立调用

- 状态：已采纳
- 日期：2026-11-26

WK-DESIGN-01 选择 Matt Pocock v1.3.2（MIT）。codebase-design、domain-modeling、grilling、grill-with-docs、improve-codebase-architecture、tdd 和 code-review 都独立注册，保留相对资源以及相互引用。源文件、上游完整提交、许可证和逐文件校验见[固定原件](../../toolkit/upstream/mattpocock/SOURCE.md)。正式版固定、项目级宿主投影和启停复用同一注册表。

a3 的部分材料路由不足以让宿主加载完整技能。这里择取其升级保护、固定规范及双轴代码审查。宿主元数据与任务权限适配在生成步骤处理；规格来源、术语及 ADR 入口由项目指定。其他工具的全局副本不能作为项目固定版本的验收。上游的接口备选是 codebase-design 内部参考。复杂接口在任务预算内使用，普通修复不自动增加会话。
