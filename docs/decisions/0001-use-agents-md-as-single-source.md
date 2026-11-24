# 0001. 以 AGENTS.md 作为唯一规则来源

- 状态：已采纳
- 日期：2026-11-24
- 决策者：用户与 Claude（Sonnet 5.5）讨论确定

## 背景与问题

Claude Code 读 CLAUDE.md，Codex 等工具读 AGENTS.md。两份文件各自维护，会漂移。

## 备选方案

1. 两份各维护一份：简单，但会漂移
2. 只写 AGENTS.md，CLAUDE.md 用导入引用它：规则只有一份
3. 用符号链接：在 Windows 上不可靠

## 决策

选 2。CLAUDE.md 内容固定为一行 `@AGENTS.md`，由检查规则 C001 强制。

## 理由

导入语法在各版本的 Claude Code 里都可用。新版虽然在没有 CLAUDE.md 时会回退读 AGENTS.md，但各版本行为不一致，所以不依赖回退。

## 后果

CLAUDE.md 里不能放任何别的内容。Claude 独有的设置放在 `.claude/` 下。
