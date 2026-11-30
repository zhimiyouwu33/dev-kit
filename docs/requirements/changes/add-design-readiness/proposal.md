# 方案准备与阶段审核

- 状态：有效
- 更新：2026-11-30
- 负责：Kit 总包

WK-DESIGN-READINESS-01 解决一次真实反馈中相连的三个问题。大方案收到后无法说明读到哪里；有的领域已经详尽、有的只写了一句话，助手却连续拆分；新会话也无法说清下一步由谁决定。首版目标是让用户用自然语言完成五步设计准备，并可在任一步引入独立意见或暂停。

## 设计裁决

以主线 `838c16b5113460e701937bccf37a58030df02312` 的 intake、kickoff、split、reviewer、brief 和设计派发门禁为基础。大来源保留在原归属域，按成员和字节范围续读。总包整理候选全局包和需求归属，各区引用公共契约独立细化。单区域是有效方案。S5 以后接既有施工与交付流程。

程序验证来源、输入版本、覆盖范围、依赖与批准顺序。独审回读原件、核实语义及跨区反例，负责人决定是否进入明确的下一步。旧已派发票沿固定程序；普通咨询和同区小修沿原入口。用户授权本专项的实施、独审和有条件放行。a18 已有升级简化规划，本票候选使用 a19。

| 复核过的原件 | 本票采用的方法 |
|---|---|
| [Spec Kit checklist](https://github.com/github/spec-kit/blob/f2010547121b3351e4923fe467205079e4593a32/templates/commands/checklist.md)、[analyze](https://github.com/github/spec-kit/blob/f2010547121b3351e4923fe467205079e4593a32/templates/commands/analyze.md) | 审需求本身能否被验证，从来源、方案、任务之间找矛盾；出题、验证与业务批准分工。 |
| [BMAD 步骤文件](https://github.com/bmad-code-org/BMAD-METHOD/blob/6f79ae327c59d65be3ee502c0fd0fd625caa7978/skills/method/bmad-build/workflow.md) | 按需加载当前步，遇到决定停下，回到同一检查点继续。 |
| [Kit 随附的 Matt 技能](../../../../toolkit/upstream/mattpocock/SOURCE.md) | 使用已登记的领域建模、术语澄清与模块设计。to-spec 和 to-tickets 的外部工单写入另需授权。 |
| [OpenSpec 规格依赖](https://github.com/Fission-AI/OpenSpec/blob/bf31e0b5d18a225809daff8c65d2f081d5178c97/schemas/spec-driven/schema.yaml) | 区分有前置依赖与可独立细化的领域。文件存在只证明已交件，质量还要独审。 |

## 放行标准

1. 安装制品并创建代表项目。大型目录或 ZIP 按成员和游标续读，能找回中段冲突、尾段例外与缺失附件，回执说明未读影响。
2. 对粗细混合资料，需求能回到来源并只有一个主责区域。共享契约标明提供与消费方。保留单区路线、局部未决及可独立先行区域。
3. 在 S0 至 S4 分别跑有效产物、缺证、独审不通过、通过未批和明确单步批准；旧签名、自审、跨步、阶段输入变动不能授予后继权限。
4. 从真实新会话恢复上次停点，给出当前证据、下一步和决策人。正式派发还须通过原有设计、骨架与写域检查。普通旧项目和固定旧票回归。
5. 从固定产品运行回归、构建、独立安装和适用宿主验收。正式发布按现有[发行手册](../../../manual/release.md)执行，记录跑过的矩阵和实际制品。

具体操作见[方案准备手册](../../../manual/design-readiness.md)。验收时将程序行为、真实会话、已签收和已发布分别记账。


## 领域颗粒度与独立语义验收

用户现场提出的疑点是：写得很细的某个功能可能被提到与其上级领域并列。现有结构检查只能要求填写主责与合同。候选需从业务活动、能力、规则或用语有效边界判断是否拆开；具体功能、实现任务、模块目录、部署与施工工作区分别说明，可合并、可多对多映射。区域内部遇到公共语义冲突，提交上级及相关方裁决。

方法对照包括 [Evans 的限界上下文和上下文图](https://www.domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf)、[BIZBOK v15 能力与分解](https://cdn.ymaws.com/www.businessarchitectureguild.org/resource/resmgr/bizbok15/BIZBOKv15_glossary.pdf)、[NASA 对功能分解和接口的定义](https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf)、[PMI 渐进式细化](https://www.pmi.org/-/media/pmi/documents/registered/pdf/pmbok-standards/pmi-lexicon-pm-terms.pdf) 和 [Matt 的 wayfinder](https://github.com/mattpocock/skills/blob/255351f0a1d3a3a1b6fcf87200c1110f5e8c5777/skills/engineering/wayfinder/SKILL.md)。仅按需采用支持当前决定的方法。wayfinder 用于澄清决定和依赖，工单图不能充当业务领域图。

验收采用匿名真实答卷及共同原题。用粒度不均的多域资料、只交换顺序、只扩写局部细节、单区域案例、公共责任冲突与局部越权、低档模型新会话和普通自然语言入口分别核对。严重遗漏、重复决定公共规则、无据升格或越级施工要分别退修，禁止用平均分抵消。程序回归、语义判断和尚待复验的业务现场各自给出结论。

现有 select-tech 支持固定成熟方案对照和隔离原型，design verify 与 skeleton check 能执行项目的真实测试、文档及树检查。骨架是否穿过特定业务接口和失败恢复仍取决于该项目所选用例。真实项目参考架构推荐及最小业务骨架的质量评测登记为独立后续，不占用本专项。

## 待测的性能观察

从程序读到，S5 汇总多个区域时会按区域再次核对固定的全局阶段，私有投递可能因此重复校验原件。当前未测包体大小、区域数和耗时的关系。若试点中出现等待，再在同一固定提交上比较不同区域数时的原件校验次数和总耗时。
