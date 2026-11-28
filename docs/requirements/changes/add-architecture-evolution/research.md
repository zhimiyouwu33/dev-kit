# 专业方法与复用决定

调查时间为 2026-11-28。已登记技能沿用项目的固定版本与手动策略。此次未引入新运行依赖。下列方法由作者重新表述；直接使用外部文字、脚本或模板需按原件许可另行核查。

| 原件 | 在本轮解决的问题及取舍 |
|---|---|
| [Architecture Advice Process](https://martinfowler.com/articles/scaling-architecture-conversationally.html) | 在不可逆决定前听取专业及受影响方意见，把最终权责留在现有批准链。没有为此增设委员会或服务。 |
| [MADR 4.0.0](https://github.com/adr/madr/blob/2475fe1973f66a12aaf58a91d8fa7b42c0f5ea3d/template/adr-template.md) | Markdown，MIT 或 CC0-1.0。借鉴决定驱动、后果、确认方法，在原模板区分实现和证据，保持已有 ADR 可读。 |
| [ADR skill](https://github.com/architecture-decision-record/architecture-decision-record/tree/2f3d996c96d8de4b18f129e92f314687b693e221/skills/architecture-decision-record-skill) | 三份 Markdown，无新运行时。适用门槛和后继链接可借鉴。作者个人作品许可为 CC-BY-NC-SA-4.0 或 OGL-UK-3.0，第三方内容许可各异。未收录整包；目前没有同题实测证明其写作收益足以抵消维护成本。 |
| [Matt v1.3.2](https://github.com/mattpocock/skills/tree/d1478fcb140db0b93c0c8df17bcfd311844749d0) | 已登记七项的 22 个文件核对固定上游与本地摘要。codebase-design 核接口，code-review 核变更，domain-modeling 核对象，grilling、grill-with-docs 核假设，TDD 核真实行为。improve-codebase-architecture 查提交热点与实际摩擦再提议重开 ADR。使用原版依项目既有触发和授权。Design It Twice 是其中的参考，原法需三个以上并行设计；只借鉴改变约束来生成实质不同备选。retro、prototype 和 wayfinder 延用历史准入结论。 |
| [BMad v6.12.4](https://github.com/bmad-code-org/BMAD-METHOD/tree/bab9082c3e884e0d72c759bcd1a6d90bcc01be84) | MIT。Architecture Spine 的跨实现一致性与 Reviewer Gate 的独立视角已用于 a12；领域研究及高级需求分析在场景未知时才采用。配置与 memlog 有整包依赖，安装层 13 个直接 npm 依赖。沿用[原件与依赖核对](../add-solution-discovery/upstream.md)，没有重复安装。 |
| [Superpowers v7.0.1](https://github.com/obra/superpowers/tree/2ce8aa15d05bd57213e6f746f953aafb7ded7a8b) | MIT。借鉴施工前检查和按实测根因修订，强制多阶段宿主工作流会重复 Kit 派发与授权。 |
| [Spec Kit analyze](https://github.com/github/spec-kit/blob/f2010547121b3351e4923fe467205079e4593a32/templates/commands/analyze.md) | MIT，整包 Python ≥3.11，11 个直接依赖。借鉴需求、计划、任务与模型之间的语义对账，沿用现有 SPEC、蓝图与工单。 |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec/tree/dff0188f8bfb526cd19390331fc3dfb10381fb88/src/core/templates/workflows) | MIT，整包 Node ≥22.20.0，13 个直接依赖。借鉴 update / verify / sync / archive 的差异处理；本项目已有提案、确认、接回与归档。 |

对同类已登记工具，实际运行成本低的原生项目测试优先。没有建立跨语言分析器。Import Linter、Grimp 或 Biome 只在项目已经批准并能判定相应约束时使用。架构参谋复用现有 Codex / Claude 技能与只读 reviewer；无逐轮新增模型调用。新上游整包均未在本轮同条件执行，调查无法证明其在所有项目缺乏独有收益。更新来源时需复核许可、依赖、触发、实际产物及退出成本。

## 本轮实际使用范围

连续试验调用 Kit 既有 reviewer、项目绑定的 Codex、设计验证、原生 pytest/JUnit 和正式工单。独审产生了两个可复现的反例，包括同号同物回放到错误柜台，以及 Node 用例筛选掩盖失败。可见收益归于这两次独立检查。Matt 原件的完整性和已采用项目的选择行为有验证，本轮没有将七项技能逐项作为独立处理组运行。上列其他成熟方法用于修订现有咨询、验证和回接步骤。没有增加需逐轮支付的宿主调用或新收录的上游技能。完整上游若要取得正式采用资格，仍可按相同输入检验其独有收益。

## 骨架、实验与质量场景

- Walking Skeleton 最小贯通关键连接；Tracer Bullet 用可演进实现取得端到端反馈；技术 spike 以单个未知与停止条件为界。界面原型适合校准用户流程，其模拟状态不能证明持久化。案例用跨进程数据库观察区分这些证据。[Cockburn](https://www.alistaircockburn.com/Bio)、[Hunt 与 Thomas](https://media.pragprog.com/articles/other-published-articles/ArtInProgramming.pdf)、[Agile Alliance](https://agilealliance.org/glossary/xp/)
- QAW 从利益相关者恢复并排列质量场景，ADD 用驱动因素选择设计，ATAM 用已有方案分析权衡与风险。分别用于发现、形成与评估，普通小修跳过。借鉴方法，不要求举行完整研讨，也没有引入软件依赖。[SEI QAW](https://www.sei.cmu.edu/library/quality-attribute-workshops-qaws-third-edition/)、[ADD](https://www.sei.cmu.edu/library/attribute-driven-design-add-version-20/)、[ATAM](https://www.sei.cmu.edu/library/atam-method-for-architecture-evaluation/)
- Evolutionary Architecture 以增量变化和可复查的目标约束评估设计。Fitness Function 用项目已有检查衡量一个明确目标。项目写者维护检查与例外，顾问负责验证反例和适用条件。[作者站](https://evolutionaryarchitecture.com/)、[Fitness Function Katas](https://evolutionaryarchitecture.com/ffkatas/)
