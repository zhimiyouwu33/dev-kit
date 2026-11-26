# 施工与验收

- [x] 配置模型、生成角色及派发提示，验证旧项目、指定基点与角色档位。
- [x] 核对安装计划，验证实际 Codex 会话，更新操作指南、接手状态与进度。
- [x] 在本机已有 Codex 指令中追加收尾规范，检查三种交付情形。

## 2026-11-26 本机验收

项目基点为 `732d5f4`。临时项目先建立节点并提交配置，再经公开 `devkit spawn` 预览和实际建立工作树，两个出口选择相同的启动参数。使用该命令的目录、模型和深度启动 Codex CLI 测试会话，实测见[兼容性记录](../../../../design/compatibility.md)。

三个具名角色通过原生派发逐个调用，按角色线程的运行元数据核对模型及思考深度。单独从命令行请求父会话代派的尝试未取得角色回执，已结束。用户级安装预览仅列出三个受管角色需要更新；安装后复核用户主配置、独立测试角色与 hooks 的文件摘要。

证据目录为 `/tmp/devkit-f7-4f6wh4pl/`。其中 `runtime.json` 记录角色和节点会话的模型与深度，`dispatch-final.log` 记录派发，`complete.jsonl`、`local.jsonl`、`blocked.jsonl` 记录三个收尾示例。

定向测试命令为 `python3 toolkit/scripts/run_tests.py -- tests/test_spawn.py tests/test_spawn_prompt.py tests/test_cmd_runtime.py tests/test_adapters_and_hooks.py tests/test_codex_user.py tests/test_vendor.py tests/test_file_size.py tests/test_init.py tests/test_skills.py`。最终 67 通过、0 失败、0 错误、0 跳过，退出 0，日志未报告警告。完整日志在 `/tmp/devkit-tests/codex-phase6/20261126-032727-eai5fk68/output.log`。
