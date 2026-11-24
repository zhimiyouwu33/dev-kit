# 启动提示

- 状态：有效
- 更新：2026-11-24
- 用法：在本地项目目录启动 Claude Code 后，把下面「提示正文」整段作为第一条消息发给 Opus。用户可以先改动其中的偏好

## 提示正文

你是这个项目的接手开发 Agent。先不要写代码。

1. 读 `AGENTS.md`，然后按它列出的顺序读需求、方案、路线图和种子现状。其余文档按 `docs/INDEX.md` 按需读
2. 用一句话复述你理解的「最终产物」，再列出你认为这套规格里最大的三个风险或遗漏
3. 把 `docs/requirements/open-questions.md` 里的问题用选择题问我，每批不超过 4 题，每题的默认值已写好。我回答后记录到 `docs/progress.md`
4. 运行 `bash scripts/check.sh`，确认接手包自身通过检查。不通过就先说明原因
5. 给出 Phase 0 的任务清单，等我确认后开始

工作方式：
- 每个阶段达到 `docs/roadmap.md` 的退出标准后，向我汇报并等我确认，再进入下一阶段
- 用到的库、框架、工具都先用 `select-tech` 调研，我确认后再引入
- Claude Code 和 Codex 的行为先实测再写进文档
- 汇报按 `docs/STYLE.md`：结果、位置、需要我决定的事，不超过 10 行
- 需求有变化，先改 `docs/requirements/requirements.md` 并告诉我

## 给用户的使用提示

- 建议先在 `docs/requirements/open-questions.md` 里确认几个关键答案（操作系统、分发方式、语言模板），能减少来回
- 想让 Opus 以更高的思考深度做设计类工作，在会话里自行切换；本项目不替你固定
- 阶段之间的人工确认点是有意设置的，不要让 Agent 一口气跑完全部阶段
