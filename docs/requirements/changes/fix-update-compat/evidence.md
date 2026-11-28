# NLY 原件与隔离复现

- 状态：有效，a9 调查证据
- 更新：2026-11-27
- 负责：Kit 总包

三组本机私有证据分别位于 `~/.local/state/devkit/reviews/nly-discussion.PwlRCXzR`（现场）、`update-compat.VKjobJ3x`（副本和基线回归）及同级 `update-compat-host.lW68VV5m`（宿主）。下文的日志名按对应目录查找。副本的命令、退出码及各自用时在 `commands.json`、`follow-commands.json`，复现脚本为 `probe.py`、`follow.py`。没有远端操作或 a10 制品。

## 现场与安装身份

- 现场是 `discussion/intake@8641f29dab1deb2678fe9f44d3eec5d6682f0ccf`，Git 登记五个工作树，其中两个可清理，无已检出的 main。保留原状。README 仍写 a2；项目 quickstart 已写专用 venv 和桌面绝对入口。AGENTS 与手册中的裸命令依赖调用环境。README 和旧 quickstart 等项目自有内容的合入归项目写者。
- `project-preview.log` 和 `project-apply.log` 均列 199 项，124 新建、74 覆盖、1 合并。现场 `verification.json` 记录 11 个原文件未变、索引增加 3 项；`final-lint.log` 为零错误零警告，`gen-after.log` 为 141 件一致，`final-preview.log` 为零动作。`unified-preview.exit` 为 1。`shared-preview.log` 为 a2 回退预览，退出 0。现场未执行回退。
- 专用入口 `~/.local/share/devkit/tools/nly-discussion-a9/bin/devkit` 属于普通 venv；共享 `~/.local/bin/devkit` 解析到 `~/.local/share/uv/tools/devkit/bin/devkit`，为 a2。专用槽的 direct_url 指向下载的 a9 wheel，`archive_info` 本身未含哈希。本轮用原 wheel、安装包全体 devkit 文件和源码树核对通过，SHA-256 为 `aff37d8c1f7e7e4acd521d27ca11a722b72b82a2c4117050d8d40b0927f71cc9`，与固定产品对应。项目清单的两个版本字段均为 a9，未记录 update_source。程序来源可核，项目的历史来源另行报告。
- 现场 Doctor 为 10 通过、2 警告、1 失败。五个共享角色中三个文件与 a2 相同且与 a9 不同，另两个跨版本同字节。`host-role-preview.log` 只有命令帮助，不能证明执行过安装预览或实际加载。mmdc 提示与维修无关。

收尾按快照比较真实 NLY 文件字节及模式。业务文件、Kit 文件和 manifest 相同，26 个缓存路径有差异（2 个 .code-review-graph、24 个 Python 字节码）。该目录在本地时间 18:29:21 另有 codex-tui 会话启动，缓存写入与技能发现实验的时间重叠。主取证使用只读挂载；另一次 skills/list 镜像用户环境但以真实项目为 cwd，未对该 cwd 强制只读。无法据此逐文件归因。保留现场；对照明细见 nly-final-compare.json。

## 产品入口

| 隔离实验 | 结果、归因及限制 |
|---|---|
| 原始 a2 对当前 NLY 完整文件副本执行 upgrade --dry-run | 退出 0，输出与现场逐行相同，74 覆盖、25 删除、1 保留。预览前后文件内容和模式一致。旧 Doctor 在该较新清单上仍输出「通过 项目清单」。 |
| a9 控制器对 a9 项目，固定目标为 a2 wheel | 独立受管 uv 槽、单工作树，update --dry-run 返回 0，计划含 189 项工具与 3 项项目变更。共享 CLI 阶段延期仍放行模板预览。该试验只用制品摘要，未调用 apply。文件与引用未变。见 unified-old-target.log。 |
| 无 main，多工作树，兄弟在途文件 | 用现场 before 快照重建两工作树。a9 update --root 指定工作区仍退出 1，先在 update_regions.project() 失败。相同根用 a9 upgrade 预览与执行均为 199 项、退出 0；兄弟全体文件哈希/模式及全仓 Git 引用不变。当前 a9 现场副本重复预览为 0 项。 |
| 单检出、区域 refs 仍存在，未证实总包 | 独审提出反例，本轮建立仅检出 discussion/intake 的干净隔离仓，另有 integ/kernel 和 integ/shells。固定 a9 的统一 update --yes 报两区域状态未知，仍退出 0 并在 discussion/intake 建立基础设施提交，原区域 refs 未移动。区域快进保护没有阻止更早的模板和提交写入。见 topology.py、unknown-apply.log 和 unknown-refs-{before,after}.log。 |
| 单树、专用 venv 在 PATH 首位 | 消除拓扑因素，使用本地固定来源后，update_install.installed() 因入口不同于 uv 管理槽退出 1。它保护安装所有权。若单独从 venv 启动控制器但 PATH 指向共享槽，统一更新选择的是 PATH 中经 uv 确认的程序，不能当作局部更新。 |
| 旧 CLI 的其他覆盖入口 | 同一 a9 内容各取独立副本。a2 vendor 返回 0，改变 16 个脚本；a2 skill disable devkit-accept 返回 1，已改 toolkit/agents.toml；a2 gen 返回 1，文件差异为零。清单见 vendor-diff.json、skill-diff.json、gen-diff.json。 |
| 已登记来源的清单向前升级 | 在 a2 现场快照上补入已对过源码的真实 a2 wheel 身份，执行 a9 局部 upgrade，退出 0。两个版本已写 a9，update_source 仍指向 a2 wheel 和提交；见 stale-result.log。这是受控输入复现，NLY 现清单本身没有该字段。 |
| 现有显式模板恢复 | 用受管 a9 槽在独立无 Git 的 a2 内容上执行 update 到已核 a9 wheel，产生 Receipt。按该日志预览、执行 --restore-template，均退出 0，恢复 222 项。除有意留存的 .devkit/backup 内容外，原文件及模式一致。它验证了现有恢复机制；无 main 的多树局部日志恢复留给候选。 |

源码锚点为 `core/upgrade_plan.py:plan_upgrade`、`migrations:_ver`、`core/update_preview.py:Package.plan`、`core/update.py:execute/restore`、`core/update_install.py:installed`、`core/update_regions.py:project/inventory`、`core/update_project.py:apply_project`、`core/doctor.py:check_manifest`。现有迁移排序对未识别后缀按正式版处理，Doctor 另用截取数字的比较；空迁移集合也不会校验版本。两者都不能照搬成拒绝写入的判据。

## 宿主、权限与全局技能

Codex CLI 0.172.0 的两个隔离 Git 项目共用一个隔离用户角色目录，每项目放固定 a2 或 a9 角色原件。真实新 codex exec 通过本地确定性 Responses 服务触发子线程并截取出站请求；请求中的模型、深度及整份 developer_instructions 作身份判据。无在线推理或账户消耗证明。两版本三个角色在 6/6 次分别命中项目内容，测试与文档为 gpt-6-luna/high，审核为 gpt-6.2-astra/high。两个版本的模型设置相同，须比对完整规则。早期匹配把 a9 文档角色的共同前缀识别为 a2；完整规则复验见 `role-matrix.log` 与 `check.json`（13/13）。另一轮显式不信任的 a9 项目使用了带用户标记的 a2 规则，CLI 却是 a9。共享角色字节未变。三个角色的策略身份已经核实，在线模型执行效果与 Claude 新会话没有评估。

`terminal.log` 记录新 Bash 默认 a2、明确专用槽 a9。`login.log` 和 `profile-login.log` 证明 PATH 前置在普通启动配置可用，登录配置重排时默认工具 shell 会选回 a2；同一夹具使用 `-c allow_login_shell=false` 后，Codex 工具实际回显 a9 绝对路径、版本与 wheel 来源（`profile-nonlogin.log`）。宿主原生角色位置及低层字段继承见 [OpenAI 子 Agent 文档](https://developers.openai.com/codex/subagents/)和[同版本加载器](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/agent-roles/src/loader.rs#L26-L113)。

七个项目适配和 `~/.agents/skills` 的真实链接目标按路径逐文件比对。项目源清单 `toolkit/upstream/mattpocock/SOURCE.md` 登记 v1.3.2、提交 `d1478fcb140db0b93c0c8df17bcfd311844749d0` 和 MIT 许可。用户副本位于 `~/.local/share/neuly/skill-maintenance/20261121-v1.3.2/codex-skills/`。七个正文及共有参考资料相同，项目各多 LICENSE 和 .devkit-upstream.json；六组其余共有文件完全相同。唯一策略差异是项目 code-review 明确禁用隐式调用，用户副本未声明该限制。详见 `bundles.json`。

用只读挂载的真实 NLY 路径、真实用户配置与技能目录、隔离可写宿主状态和禁用网络的 app-server 调用原生 skills/list。14 个结果为七个 repo disabled、七个 user enabled，见 `discovery.json`。纯只读宿主状态启动失败，改用私有运行目录后成功。独立宿主夹具另以现有 skill codex-config 生成单次选择，再读宿主验证启停反转。发现和策略差异不证明发生过错误调用；七个全局技能均可保留。
