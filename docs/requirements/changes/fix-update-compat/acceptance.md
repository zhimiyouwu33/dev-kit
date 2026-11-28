# a10 更新与宿主兼容性验收

- 状态：有效
- 更新：2026-11-27
- 负责：Kit 总包

产品 `0.2.0a10` 固定于 `c00d907a4f8cfef81863c33dd1fe23c7f47a6974`。本机 wheel SHA-256 为 `baa0b0e872884a66f89a9acd61e5f350e561841e24d84574bcb050f0e14c7273`。下列结果来自此 wheel、同一 Git 包源码或明确标注的历史对照。独立工作区为 `wk-update-compat`，分支为 `change/toolkit/fix-update-compat`。

维修方案 `dac183530fb5e04b07c62979c5e8b53a1b9c813e` 已获负责人批准，派发为 `4d0b946b1d211cd27cf43b742bb16c968240cb25`。最终固定制品的 P1、P2 及 A01–A08 已在本机隔离验收并经独审签收。独立审核复查了首次写入、恢复身份、角色所有权和有效来源、七组技能的附属文件与触发策略，同意冻结。候选原件在本机 `/home/apollo/.local/state/devkit/reviews/update-compat-candidate.6V2c7dYy`，下文的日志名均相对此目录。

## 两张施工票

**P1** 将降级检查接入局部与联合更新、vendor、skill 写入、gen 及宿主安装。局部更新复用 upgrade 的计划、三方合并、检查、备份和显式恢复；它记录已核程序来源，核不到时清除旧来源并报告未知。联合更新使用原有总包、区域及派发核验，只同步满足条件的范围。项目短入口由固定 wheel 与专用槽生成，每次在启用 CLI 前核对文件、入口、解释器和项目身份。

**P2** 增加受信任 Codex 项目的角色采用预览和显式登记。受管角色随后走模板升级，用户手改和删除受原有保护。Doctor 从实际 CODEX_HOME、原生配置层和技能发现结果报告路径、模型、深度及差异。固定同名技能复用已有的单会话选择；用户级规则、信任和附件由各自所有者维护。[操作手册](../../../manual/update.md)

## A01–A09 实证

| 验收 | 场景及证据 |
|---|---|
| A01 历史二进制 | 原始共享 a2 对隔离 a9 内容报告 100 项回退，覆盖 74、删除 25、保留 1。另一个隔离副本上，旧 gen 改写或移除 71 条路径。历史 a2 仍能直接执行。见 `fixed-public/old-a2-regression.log`、首轮目录中的 `gen-danger-local.json` 及[维修现场](evidence.md)。 |
| A02 拒绝写入 | 在 a11 清单副本运行 a10 的普通升级预览、执行、确认，以及 vendor、gen、用户安装、skill 改写，均退出 1。a10 控制器指向真实 a2 wheel 时，三种更新模式均拒绝；真实联合回执对后续更高版本的重试也拒绝。比较项目、清单、引用、安装和配置。另用真实终端在确认提示出现后将模板改为 a11，保留外部修改，程序退出 1，未创建回执。见 `fixed-public/commands.json`、`supplement/commands.jsonl`、`fixed-confirm.log`。 |
| A03 前进与恢复 | 局部 a9→a10→a9 恢复原始清单、业务及文件；同路径替换非 Git 目录遭拒。联合公共提交后恢复模板提示按提交撤销。独立 uv 安装从 a9 升到 a10，再通过回执实际恢复到 a9。见 `fixed-public/restore-yes.log`、`supplement/same-nongit-path-new-identity.log` 和 `joint-ticket-case/explicit-cli-restore.log`。 |
| A04 无 main | 两个工作树均不叫 main。指定工作区完成模板更新、零动作重复及恢复。兄弟树、其业务改动与所有 Git 引用逐项保持。见 `unconfirmed-public-fixed.log`、`fixed-public/local-apply.log`。 |
| A05 联合更新 | 未核总包时，联合命令在首次写入、暂存、提交及替换共享程序前拒绝；确认期间新增区域引用也拒绝。已确认总包中，空闲的 receipts 区域快进，clients 在途票、引用、文件和旧 a9 程序保留，共享 CLI 延期。另一夹具在 6 件已装适配中发现一处应更新的 reviewer；8 个宿主文件的哈希全部保留，回执明确登记宿主延期及空闲区已快进。见 `joint-ticket-case/{confirmed-change,partial-forward,active-original-final}.log`、`host-deferred-fixed.log` 与 `joint-summary.json`。 |
| A06 项目入口 | 未绑定终端核对绝对路径及版本，项目入口和实际 Codex 工具进程核到 wheel 来源，覆盖修改 PATH 的登录 shell。入口缺失、同名替换、同版本换来源路径或换摘要均中止。HOME 下默认角色和非默认 CODEX_HOME 冲突时，采用、检查及绑定后的启动沿选定目录。见 `host/candidate-klj5ndxo/summary.json` 和 `host/candidate-klj5ndxo/counter/results.json`。 |
| A07 双项目角色 | Codex 0.172.0 同机两项目各派发 tester、reviewer、doc-keeper。六个子线程的完整开发规程逐字匹配各自项目；tester、doc-keeper 为 gpt-6-luna/high，reviewer 为 gpt-6.2-astra/high。不受信任的直接会话实际落到用户角色，项目入口拒绝相同情况；用户的低层额外字段或角色手改也受保护。见 `host/candidate-klj5ndxo/run-1vr_65gg/` 中的 `*-requests.json`、`checks.jsonl`。a2 项目的本地角色由夹具放置，a10 项目经产品入口采用。 |
| A08 定制与技能 | 七组同名技能默认 user 启用、repo 停用；通过 skill codex-config 选择，原生 skills/list 返回 repo 启用、user 停用，再开会话恢复默认。无关禁用项、用户角色、技能内容和配置保留。共有附属文件逐件核对；code-review 的项目版禁止隐式调用，用户版未声明。见 `host/candidate-klj5ndxo/run-1vr_65gg/skills-{default,selected,reopen}.json` 和 `launcher-doctor.log`。另用实际 `codex exec --skills` 与默认入口点名七项，两个根请求共 14 项的绝对路径与完整正文分别匹配项目和用户副本，见 `host/candidate-klj5ndxo/session-skills/result.json`。 |
| A09 候选门禁 | 最终修订的 108 项定向和 12 项 R2 均通过，安装与制品检查通过。无参全量按负责人决定待验。 |

## 固定候选门禁

最终固定提交的 13 个受影响测试文件共 108 项通过，0 失败、0 错误、0 跳过，343.3 秒，退出 0。原 250 行门禁、确认窗口竞争与新增长路径入口覆盖均命中。原 R2 协作专项 12 项通过，0 失败、0 错误、0 跳过，685.1 秒，退出 0。完整 JUnit 与日志由 `fixed-focused.log`、`delivery-gate.log` 中的本机路径定位。联合与恢复的 31 条命令、4 份回执见 `joint-summary.json`。57 件关键原件的摘要索引为 `acceptance.sha256`，该索引 SHA-256 为 `4879220b0470beef11135e9779a65e6ed33ce63dad5638e19ec71bde1e4634fd`，在证据根执行 `sha256sum -c --status acceptance.sha256` 通过。

工作树和制品核验覆盖 `bash scripts/check.sh`、严格 lint、wheel、sdist、pyz 与固定 Git 安装。三份包内各 409 个文件的集合和字节与产品提交全等；core、Python 和 Node 项目在隔离安装下实际 init、lint、gen、brief，并创建测试节点。见 `product-check.log`、`package-files.json`、`dist-codes.jsonl`、`release-gate.log` 与 `dist/SHA256SUMS`。

**首轮全量已完成，修订候选全量待验。** 首轮产品 `378657f9ebaa769e5f5d45bed48283014cdbe604` 以无参 runner 在一次 3000 秒窗口得到完整 JUnit，595 通过、2 失败、0 错误、3 跳过。runner 用时 2737.7 秒，退出 1；守卫同样退出 1，无超时或 OOM。三项跳过为可选 pytest-testmon 用例，其安装环境三项定向通过。该轮证据根为 `/home/apollo/.local/state/devkit/reviews/update-compat-a10.T6AwIHiw`，见 `suite/full.log`、`suite/guard.json`、同目录下的完整 JUnit 及 `optional-fixed.log`。

首轮一个确认窗口用例从同版、零动作的项目出发，没有进入确认分支。夹具修订 `f12f407cc170a8af10dc006ef273c69ebda278d7` 令它从 a9 升级，同窗口竞争和零动作免确认两项补测通过。另一失败是同一条 250 行文件门禁列出五个超限文件。按负责人选择，在原两张票内修订并定向验收，追加全量窗口没有启用。

程序保留原 CLI 和回执契约。模板或 CLI 显式恢复集中在 `core/update_recovery.py`，公共提交证据由已有 `update_journal.py` 持有，旧区域导入路径保留；统计归 `upgrade_actions.py`。兼容性用例归 `tests/test_upgrade_compat.py`，Doctor 与角色测试共用 `doctor_fixtures.py`。分开这些职责使更新调度和恢复测试独立可查，新增一个内部程序模块和两个测试模块，沿用原有依赖。独审逐项比对移动的 7 个产品函数、5 个测试、2 个夹具的语法树，确认原断言、独立候选 worker 字节与 250 行门禁保持；219 个受检 Python 文件均符合要求。见结构修订目录 `/home/apollo/.local/state/devkit/reviews/update-compat-revision.EaYK3k6F` 的 `split-audit.log`、`split-size.log`。

结构修订产品 `97862c537313da1315db2de3723fdb588e3bd3a0` 的真实新会话又发现一处安装限制。uv 为长 129 字节的无空格解释器路径生成了带单引号的启动行，旧检查误拒同槽。最终产品补上该精确形式，保留同槽检查；独审核对三个由 uv 实际生成的入口，长无空格、含单引号、含字面 `$HOME` 的路径均通过，其他槽及追加命令均拒绝。见 `shebang-size.log` 与结构修订目录中 `host/candidate-l827tn2i/run-sm97il3s/create-entry.log`（原始启动拒绝）。

## 更新回执样例

在 NLY a9 内容的隔离副本运行项目短入口，目标为上述 a10 wheel。报告为新增 0、覆盖 1（`docs/agents/devkit-commands.md`）、合并 0、删除 0、保留已修改退役文件 0、人工项 0。另行写入清单的版本、已核来源和文件登记；原仓库约定、区域说明、自有手册由原写者维护。更新后文档与生成物检查通过，重复预览无动作。真实宿主读数另见 A06–A08。原 NLY 的 199 项属于历史 a2→a9。见 `fixed-public/local-apply.log`、`fixed-public/repeat-noop.log`。

## NLY 采用与日常操作

由 NLY 写者在决定采用后执行。以下使用本机固定制品，先保留 a9 的专用槽和已有任务。首次建立别的项目时，装好槽后用 `"$slot/bin/devkit" init <新目录> --name <项目名>`，再绑定项目。

```bash
project="$HOME/orca/workspaces/nly/discussion"
slot="$HOME/.local/share/devkit/tools/nly-discussion-a10"
entry="$HOME/.local/bin/nly-kit"
wheel="/home/apollo/.local/state/devkit/reviews/update-compat-candidate.6V2c7dYy/dist/devkit-0.2.0a10-py3-none-any.whl"
pin=baa0b0e872884a66f89a9acd61e5f350e561841e24d84574bcb050f0e14c7273
printf '%s  %s\n' "$pin" "$wheel" | sha256sum -c - &&
  test ! -e "$slot" && test ! -e "$entry" &&
  uv venv --python 3.13 "$slot" &&
  uv pip install --python "$slot/bin/python" "$wheel" &&
  "$slot/bin/devkit" launcher --root "$project" --output "$entry" --sha256 "$pin"
```

1. 先用 `"$entry" update --dry-run`，确认本区写权和计划后运行 `"$entry" update`。如入口名称已被占用，为本候选选一个新的自有路径。原始 a2 仍可从共享绝对路径直接调用。
2. 按宿主原生流程核实仓库信任并选准 CODEX_HOME。用 `"$slot/bin/devkit" gen --root "$project" --project-roles` 查看将采用的角色，核对后同命令加 `--yes`。独立 NLY 写者处理其自有 AGENTS.md 等差异。
3. 日常运行 `"$entry" doctor`、`"$entry" codex`。需要项目版技能时运行 `"$entry" codex --skills code-review`，多项可接在后面。登录脚本不含项目目录时仍可直接用入口的绝对路径。
4. 本区模板恢复先用 `"$slot/bin/devkit" update --root "$project" --restore-template "$receipt" --dry-run`，核对后把 `--dry-run` 改为 `--apply`。`receipt` 取自局部更新输出；选择原版本 CLI 时使用保留的 a9 槽。联合公共提交及共享 CLI 的回退要求见[更新手册](../../../manual/update.md)。

## 证据与范围

NLY 原件由原会话保全至 `~/.local/state/devkit/reviews/nly-discussion.PwlRCXzR/NLY-KIT-UPGRADE-VERIFY-01.2dt276p4/verification/`。复用反馈 `8c4c928daac9402ea570ff1169814d39`。现场已核 a2→a9 新增 124、覆盖 74、合并 1、删除 0，原 a9 的 405 个安装包文件吻合。同期 26 条图和缓存路径差异归属未知。

宿主试验使用真实 Codex CLI 与本地确定性 Responses 服务。六次派发合在 38 个宿主断言内，0 跳过；额外 CODEX_HOME 和来源反例 20 个进程均按预期退出。最终固定制品的宿主矩阵耗时 120.06 秒，主探针的 32 个进程中 8 个按预期拒绝。Doctor 为 11 通过、3 警告、0 失败，警告覆盖未信任 hooks、技能重名和缺少可选 mmdc。无在线推理，账单未知。Claude Code 与原生桌面新会话、生产 NLY 采用和其他真实业务项目仍待各自验证。本轮仅本地交付，未触发远端 CI、推送或发布。
