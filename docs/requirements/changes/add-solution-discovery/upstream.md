# 上游准入与产物去向

- 状态：有效
- 更新：2026-11-27

本轮无新增运行依赖或上游技能注册。GitHub latest 与指定稳定标签相符，完整浅克隆按提交读取。Matt v1.3.2（MIT）为 [d1478fc](https://github.com/mattpocock/skills/tree/d1478fcb140db0b93c0c8df17bcfd311844749d0)，BMad v6.12.4（MIT）为 [bab9082](https://github.com/bmad-code-org/BMAD-METHOD/tree/bab9082c3e884e0d72c759bcd1a6d90bcc01be84)。下表的 Git 对象覆盖目录内所有成员、相对路径、权限及内容；用 `git ls-tree -r <目录对象>` 复查。完整原件保留本地及固定上游；Kit 已收录项另有 [逐文件 SHA-256](../../../../toolkit/upstream/mattpocock/SOURCE.md)。

| 候选 | 直接/原生配置的成本或适用条件 | 本候选处置与产物归属 |
|---|---|---|
| ask-matt | 手动，依赖整套工程技能与 PHASE-BOUNDARIES，默认顺序涉及 .scratch、Issue、handoff、retro 及上下文切换 | 借鉴按任务选择方法。项目指南由实际登记、手动限制和当前意图共同约束。 |
| wayfinder | 手动决策地图依赖 tracker、父子 Issue、阻塞关系、研究支线和推送。可选本地 tracker，仍生成独立票据 | 借鉴决定、前置与未知范围，沿用未决表或 proposal。完整工作流暂缓。 |
| research | 原版需要后台 Agent、一级资料、仓内 Markdown；可沿用项目约定，但每次强制另起会话 | 借鉴逐项溯源。按当前调查成本和权限使用来源回执、摘要或已有方案。 |
| prototype | LOGIC/UI 及宿主元数据齐全。依题需浏览器、项目语言/任务运行器，默认留分支与 Issue 指针 | 借鉴可抛弃的单问题实验；不自动开分支、接入生产或发布。 |
| domain-modeling | 已收录原件引用 GLOSSARY-FORMAT、ADR-FORMAT，默认持久化术语和决定 | 保留原件，适配两个宿主的手动触发，生成回执覆盖正文和触发元数据。显式选原版在受限环境运行，获准结论进已有蓝图/ADR。 |
| BMad Deep Recon | 原生 customize 可选类型、预算、输出路径及零子 Agent。包含六类研究、模板、九个 references、recon_kit 与测试；运行依赖配置解析、memlog、网络资料或已有报告 | 借鉴决策驱动的问题、领域与技术分开取证。整包的报告、日志与外部交接不进入项目工作流。 |
| BMad Architecture | 可配置资料、交付和审核。包含 spine 模板、headless、reviewer gate、lint_spine 与测试；依赖 BMad 配置及 memlog，可引导外部交接与后继技能 | 借鉴独立交付部分必须共享的架构决定和互操作反例，固定于原蓝图、契约与 SPEC。 |
| BMad Advanced Elicitation | 自带方法 CSV、pick_methods、测试和 customize。默认工作在当前会话，可替换目录和方法；完整流程需要交互选择 | 暂缓整包，现有独审已能检查失败反例，未证新菜单独有收益。 |

BMad 安装器在 package.json 声明 Node ≥20.12.0 和 npm 依赖；三者共同引用 Python/uv、项目 `_bmad/scripts/resolve_customization.py`，Deep Recon、Architecture 还使用 memlog/配置等。共同脚本及包清单指纹一并固定。宿主支持并行、外部研究、报告、浏览器与连接器取决于所选模式；没有实装该工具链。Matt 的五个技能目录均含 Codex openai.yaml，上游 Markdown 技能需有文件读取的宿主；具体写入、并行与 tracker 权限另核。既有其他六个原件范围和工作方式见原台账。

[Domain Storytelling](https://domainstorytelling.org/) 帮助从具体人员、活动、对象与交接建模；[EventStorming](https://www.eventstorming.com/) 适合时序和例外；能力映射适合比较覆盖。三者由项目按问题使用，无固定行业能力表。[ADD](https://www.sei.cmu.edu/library/attribute-driven-design-method-collection/) 与 [ATAM](https://www.sei.cmu.edu/library/architecture-tradeoff-analysis-method-collection/) 提供质量属性与取舍场景，[arc42](https://arc42.org/overview/) 提供上下文、运行、部署及决定视角。仅采用任务需要的部分，未安装框架或引入完整仪式。

更新时重取标签和目录对象，比较依赖、权威产物、触发与宿主，重做同题及隔离检查。现有原件校验或触发策略漂移时先停用；生成配置改动走项目局部更新与恢复回执。实际收益和局限见本票验收。

## 完整依赖核对

Matt 的这五个固定目录均无可执行脚本或包依赖。ask-matt、wayfinder 自带两端手动限制；research、prototype、domain-modeling 未带 Codex 禁止隐式调用策略。ask-matt 列举的上游技能包含 setup、访谈、规划、tracker、实现、审查、合并交接和复盘等入口，完整入口清单可从其目录对象复核；只运行某条建议路径才会用到对应能力。wayfinder 的原生 tracker 支持更换后端，创建、关联、评论、关闭和推送等动作仍需要实际权限。

BMad 三个技能内的 recon_kit.py、lint_spine.py、pick_methods.py 声明 Python ≥3.10，导入均来自标准库；项目共享的 resolve_customization.py 与 resolve_config.py 通过 config_utils 和标准库 tomllib 要求 Python ≥3.11。仅有单个技能目录无法完成项目配置层解析或 memlog 生命周期。BMad 安装层声明 13 个直接 npm 依赖，含所有解析版本和传递依赖的 [package-lock.json](https://github.com/bmad-code-org/BMAD-METHOD/blob/bab9082c3e884e0d72c759bcd1a6d90bcc01be84/package-lock.json) 对象为 `3475e70568bdcf1c688cd9afbae5037f282a38ff`。原生配置可调团队和用户级覆盖、研究验证、输出目录、外部交接和审核镜头，各模式需要的能力以固定 customize.toml 及引用为准。整套安装及更新成本并未进入 Kit。

两份完整标签源码均用 git archive 保留在验收根 sources/，包括原件、脚本、许可证及锁文件（如上游提供）。归档 SHA-256 如下。

```text
matt-v1.3.2.tar.gz  5ddce31e4882a45dfb73d4165c98dd3b50c8381ea056d2867ff38cd560219065
bmad-v6.12.4.tar.gz  30278ec0811712a66e732cecb3add75bf05e2319a62b1c62757227ddf871792f
```

| 仓库 | 原始路径 | 完整对象 | 文件数 |
|---|---|---|---|
| matt | `skills/engineering/ask-matt` | `d6a0d9bf3cdc78cbfcbd6466ac5fd3deffb52877` | 3 |
| matt | `skills/engineering/wayfinder` | `25da74eadc3e388b2f2a2cc716f3d44b2fb9dfe0` | 2 |
| matt | `skills/engineering/research` | `2f8f36af48796faed5c687c75bb650071631a984` | 2 |
| matt | `skills/engineering/prototype` | `e41d92e171f074a2b6887d8f6faca4a15c83d1ca` | 4 |
| matt | `skills/engineering/domain-modeling` | `ea30ee454ba264543dbe40737973b1a5afb9f0e6` | 4 |
| matt | `LICENSE` | `f1dd2c09108dde1a5f56097cee8461b3ea834499` | 1 |
| matt | `package.json` | `c5b98049235efc00945e91aea1f8a971a8dc9ae5` | 1 |
| bmad | `src/core-skills/bmad-deep-recon` | `8b4af7ff02d18100e909cab85de8539fdb1458f3` | 20 |
| bmad | `src/bmm-skills/plan/bmad-architecture` | `82413aa665685fa3484b7ce36f3c6835bd8661d8` | 7 |
| bmad | `src/core-skills/bmad-advanced-elicitation` | `84ffb37ac6272549edd2bf0c8323e0e5cb75e05d` | 5 |
| bmad | `src/scripts` | `8266c72d3cdfc44f01ead8e2540a2239b9f8e13a` | 9 |
| bmad | `LICENSE` | `557212d307dbed13aa72e8f158c9e4a626a3243a` | 1 |
| bmad | `package.json` | `ea177e715a2e5e74eb3b223c70fed1ab25ca603b` | 1 |
