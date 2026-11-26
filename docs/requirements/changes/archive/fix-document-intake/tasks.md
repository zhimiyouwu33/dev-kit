# 施工与验收

用旧版检查器复现。验证读回与受控修复、违规提交拦截、原包内容与重复收件，再同步并检查安装后的角色。

2026-11-26：旧版 Shell hook 在临时项目返回 2。修复后，收件、重复输入、内容冲突、Shell 诊断、严格提交与修复后复检均通过。含现有回归 22 项通过，0 失败、跳过，退出 0。日志 `/tmp/devkit-tests/codex-phase6/20261126-050112-uf1e3q3g/output.log`。

2026-11-26 已核对 Codex 文档角色为 Luna/high。变更已收入根更新说明。原始失败、修复后的 Shell 状态及提交前严格检查均由 `tests/test_document_intake.py` 覆盖；收件的哈希、冲突保留与路径拒绝在独立临时目录中核对。证据副本位于 `~/.local/state/devkit/reviews/wk-bf01-isinl8if/intake-tests.log`。
