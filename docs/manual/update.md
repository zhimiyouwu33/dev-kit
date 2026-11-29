# 更新已安装的 Kit

- 状态：有效
- 更新：2026-11-29

从 v0.2.0a5 起可用 `devkit update` 统一更新。a4 已有的 `devkit upgrade` 用于项目模板。先核对实际执行的 `command -v devkit` 与 `devkit --version`。统一更新面向 uv 管理的安装。本机程序、项目模板、宿主配置及区域分别显示更新结果。

## 工作树日常入口（a17）

先在账户自有的持久独立控制槽安装已核验的最终签收 a17 wheel。产品提交为 `fc3b5bbef7b1ded087ec23073a5a3deac914bc15`，wheel SHA-256 为 `edfec8709774c21da9b0198c2d67f482b0b5d355583388ef4d794865ee7db519`。首份 a17 wheel `1fe090d467b7ad05d8253bb32bdb87ae16481c5713c9f756a3ac25c68632e992` 已被替代。控制槽负责选择，业务项目可以继续用此前的固定 launcher 和原 wheel。GitHub Release 仍按独立发布门禁处理。以下示例中的 control 是控制槽内 devkit 的绝对路径，shared 是采用前查得的账户共享 devkit 绝对路径。

```bash
neutral="$HOME/.local/share/devkit/entry/bin"
"$control" entry install --shared "$shared" --output "$neutral/devkit"
```

一次性将 `export PATH="$HOME/.local/share/devkit/entry/bin:$PATH"` 加入账户实际使用的终端启动配置，让新终端和启动 Agent 的父进程都能找到这个目录。优先复用已经位于共享 CLI 之前的自有 PATH 目录，也可直接在其中创建入口。用新终端的 `command -v devkit` 核对，移走遮蔽它的个人别名须由账户所有者处理。项目独立槽继续留在原位置。

1. 每个工作树首次采用时，按本页固定 launcher 步骤核对 wheel、项目与安装位置。运行 `"$control" entry select --root "$project" --launcher "$launcher"` 预览；取得项目写者授权后，加 `--apply` 保存。登记文件 `.devkit-entries.json` 位于日常入口旁。若控制环境的 PATH 不同，给 select 加 `--entry "$neutral/devkit"`。
2. 每次升级先保留原槽和原 launcher，再从新槽对当前工作树运行 `upgrade --dry-run`、`upgrade --apply`，保留模板回执，处理人工项。在新槽创建固定 launcher。运行 `"$control" entry select --root "$project" --previous "$launcher" --launcher "$next_launcher"` 查看切换，获准后加 `--apply`。检查须通过，模板和日常绑定分别生效。模板已推进、入口尚未切换时，可用控制槽或专用槽绝对路径完成切换或恢复。
3. 在新终端进入项目，运行 `devkit --version`、`rtk proxy devkit --version`、`devkit doctor` 及项目使用的 `devkit asset show`。换到另一个项目及项目外核对版本。新开 `devkit codex` 会话，再在会话中核实。普通命令按调用目录传参；日常 `devkit update` 是所选 CLI 的原命令。固定 launcher 的 `update` 仍用于局部模板升级。
4. 在途工作树按派发凭证选择已登记的原程序，保留派发基点、原槽、wheel 和脚本。旧派发来源未知时按原票核对并通过固定入口续作。独立工作的工作树单独登记。切换失败先看具体错误和原记录。
5. 回退时从专用槽按原回执执行 `update --restore-template 回执 --root "$project" --apply`，再按第 2 步反向指定当前和原 launcher 切回。新终端重复第 3 步。停用整个账户入口时，从账户启动配置移除中性目录并重新打开终端，共享 CLI 仍位于初次记录的位置。

从其他工作树或项目外指定 `--root B` 时，日常入口的 `doctor` 和 `asset show/find/compare` 使用 B 核验通过的固定程序。`update --discover` 由调用方程序只读观察 B，旧版缺少发现命令时用控制槽。跨工作树的 `upgrade`、资产接入和共享 `update` 写入在确认前停止。日常写入先进入 B。获准用另一版本管理 B 时，用该专用槽的绝对路径先预览，再按原流程应用。共享 CLI 另按本页“多个项目共用 CLI”核对使用方。

已采用首份 a17 候选的账户需切换日常入口所用的控制槽。保留原槽、项目 launcher 和登记，暂停入口选择操作，在新的自有目录用修补后的控制槽执行 `entry install`，将原入口旁的 `.devkit-entries.json` 原样复制到新入口旁，核对两个文件摘要。按第 3、4 步验证新入口和在途版本，再调整终端启动配置指向新目录。回退时恢复原目录。

## 查当前版本、候选与项目绑定

a16 起在目标项目用 `devkit update --discover --root .`。加 `--json` 读取结构化结果。查询单独列出当前程序、项目模板及采用、跟踪策略、正式发布的稳定和预发行版本、签收候选和 main。使用明确可信的 Kit 完整检出时可加 `--repository /绝对路径/Kit` 离线核对该检出提交中的登记。此结果有固定观察范围；远端状态需另行在线核实。

a14 或 a15 的旧启动器可继续使用。运行旧项目入口的 `doctor` 取得槽路径、版本与 wheel 摘要。在可信 a16 Kit 检出用 `uv run --project /绝对路径/Kit devkit update --discover --root /绝对路径/业务项目 --repository /绝对路径/Kit`。此时实际执行查询的是控制槽；核对业务项目启动器和原槽，分别报告。即使控制槽不可用，仍可从有权访问的 Kit main 固定提交读取 `docs/handoff/versions.json`，按 artifact_commit 下载 archive，核对 wheel SHA 和批准入口。旧版固定策略允许发现新候选。

`upgrade --dry-run` 比较所用 CLI 自带模板和当前项目。输出零项说明此次模板内容没有待应用差额。要判断有无新版，请单独查询版本登记与实际远端 Release。首次采用由项目明确选择；个人开发可优先查看已签收适用候选。已有策略、共享槽、在途票和派发启动器的切换均需核准。

同一用户的共享 CLI 更新策略保存在 `$XDG_CONFIG_HOME/devkit/update.json`（默认 `~/.config/devkit/update.json`）。查询结果的 `preference` 和 `shared_cli_recommendation` 属于共享 CLI。项目外的固定启动器逐次验证 wheel 和槽，使用本次候选的启动器执行 `"$launcher" update --discover --json` 可读到 `project.value.launcher_binding` 的实际绑定。控制槽用 `--root` 查询时该字段为未知，请用原项目入口的 `doctor` 补证。模板版本、模板采用来源及待采用文件取自项目清单。Kit 没有为该项目登记自动跟踪线路，报告的 `tracking_policy` 为未知。

旧项目可在正常升级时采用新版查询导航。用新槽执行 `devkit upgrade --root 项目 --dry-run`，查看“版本发现：是不是最新”旁列出的文件。即使模板已升级且文件动作全为零，这项提示也会保留到对应段落采用为止。用新槽在仓外空目录按原项目语言及选项初始化参照，项目写者逐段比较并手工合入 `AGENTS.md` 和 `docs/agents/guide.md`，保留项目约定。再次预览可逐文件核对提示是否消失。旧项目手册缺少查询说明时使用可信 Kit 检出的 `docs/manual/update.md`。仅采用导航可保留原程序槽及模板版本。

选择 `--channel candidate --wheel /持久目录/签收.whl` 以登记摘要核对已取得的签收 wheel；本地登记可加 `--repository /绝对路径/Kit`。采用已发布预发行或稳定版本时，先从对应 Release 下载 wheel，再用 `--channel prerelease --wheel /持久目录/发布.whl` 或 `--channel stable --wheel /持久目录/发布.whl` 核对并预览。已保存的旧 stable 策略仍按原约定使用固定标签提交安装。恢复旧版本用原项目入口和此前保存的模板回执。固定版本需从该版本验收回执取完整提交或可信 wheel 与 SHA，使用 `--channel fixed`。开发分支通过 `--channel experimental --experimental-ref refs/heads/分支名` 明确选取。历史 experimental 的原有来源按原配置解释，先发现、预览目标，核准后才切换到新策略。

## 从修补前的 a15 更新

修补前后的版本号都是 `0.2.0a15`。从[签收回执](../handoff/upstream-assets/publication.md)核对 wheel 摘要，把签收 wheel 安装到新的独立槽。保留旧槽供在途任务使用。用新槽的 `devkit upgrade --root 项目目录 --dry-run` 查看实际差额，经项目写者核对后执行同一命令的 `--apply`。

在修补前 wheel 新建的隔离项目上，首次预览列出 4 个待覆盖的托管文件。应用后文档检查、适配器检查通过，再次预览为 0 项。项目自有的 `docs/agents/guide.md` 保留原文。已有项目若需引入查询指引，可在新槽临时初始化一份同名项目，按下文“已有项目采用任务导航”逐段合入。项目私有改动会影响实际动作数。

## 项目专用入口（a10）

在项目外保留固定 wheel、发布校验和以及每版本独立的工具槽。以下变量分别填写已核实的发布目录、目标工作区、尚未使用的新槽和自有目录中的新脚本路径。脚本名称由项目自己选择，例如 nly-kit。

```bash
artifacts=/绝对路径/本次制品
project=/绝对路径/项目
slot=/绝对路径/项目专用槽-a10
launcher=/绝对路径/自有目录/nly-kit
wheel="$artifacts/devkit-0.2.0a10-py3-none-any.whl"
(cd "$artifacts" && sha256sum -c SHA256SUMS) || exit 1
test ! -e "$slot" && uv venv --python '>=3.12' "$slot" &&
  uv pip install --python "$slot/bin/python" "$wheel" || exit 1
expected=$(awk '$2 == "devkit-0.2.0a10-py3-none-any.whl" {print $1}' "$artifacts/SHA256SUMS")
"$slot/bin/devkit" launcher --root "$project" --output "$launcher" --sha256 "$expected"
```

首次建项目时先用该槽的 `devkit init <新目录> --name <项目名>`，已有 Kit 项目直接绑定。更新到下一版时保留旧槽与脚本，按新制品创建另一专用槽和入口。脚本验证项目目录、程序、解释器和 wheel，缺失或内容改变会停止。旧任务继续使用原入口。

- `"$launcher" update --dry-run` 只读预览本工作区。已有本区写权时用 `"$launcher" update` 查看计划并确认一次。遇 `.new`、`.merge` 或检查失败时查看日志，先处理当前工作区。
- `"$launcher" doctor` 核实实际程序、PATH、模板、Codex 的配置层及重名技能。需要项目角色时先在 Codex 自行核实项目信任，运行 `"$slot/bin/devkit" gen --root "$project" --project-roles`。预览同名角色、继承与覆盖影响后加 `--yes`。若启动时使用自定义 CODEX_HOME，绑定入口和采用角色时须选同一目录。hook 信任仍由宿主管理。
- `"$launcher" codex` 开新会话，固定工具 PATH 并在本次进程关掉登录 shell。独立任务可通过 `"$launcher" codex exec` 从标准输入读取任务。程序和角色须都能核对；缺少信任、宿主未知或规程不同须先处理。角色的真实执行仍看子线程的模型、深度和规则。
- 日常用 `"$launcher" codex` 按项目登记选择。同名及已登记的异名冲突处理见[日常启动](continuity.md)。需要显式选择某个固定 Matt 技能时，用 `"$launcher" codex --skills code-review` 启动，该入口复用 `devkit skill codex-config` 的单会话选择。以 Doctor 报告的实际启用路径和元数据为准。共享角色、其他项目、用户技能和 Superpowers 保持各自的选择。
- 模板恢复使用同一槽执行 `"$slot/bin/devkit" update --root "$project" --restore-template <原回执> --apply`；恢复前核对工作树、分支、派发及文件后像。切换 CLI 可重新选择保留的原槽和脚本，同时核对模板版本。共享程序的显式恢复沿用原有回执与共享使用方检查。

## 已有项目采用任务导航

1. 运行 `"$launcher" update --dry-run`。预览列出与项目原文不同的候选导航片段。应用升级后，项目的 `AGENTS.md`、`docs/agents/guide.md` 和 `docs/manual/continuity.md` 仍由项目写者维护。简报脚本按托管文件规则更新，`docs/STYLE.md` 按已有基线三方合并；人工项按预览处理。
2. 在仓外用同一候选槽执行 `"$slot/bin/devkit" init "$sample" --name "$name"`。样例目录取空目录，项目名取项目清单 `.devkit/manifest.json` 的 `options.name`。清单有语言和标识时加 `--lang "$lang" --slug "$slug"`。
3. 对预览列出的每条路径执行 `diff -u "$project/$path" "$sample/$path"`。指南选“自然语言接手与方法选择”，协作手册选“用日常语言开始”，AGENTS 对照工作入口与收尾两处。项目写者可以采纳、改写或保留原规则。采用后查看项目 Git 差异并提交自有文档；这些手工编辑单独由项目 Git 管理。
4. 用 `"$slot/bin/devkit" brief --inspect --root "$project"` 核对简报指向实际指南，在新会话按项目规则接手。重跑预览可检查原文差异，项目选择了等效措辞时仍可能收到文案对照提示。


a13 项目采用固定 a14 时，另核对三份 ADR 模板、已建区域副本及架构验证章节的两个链接。固定制品的预览只比较指定导航片段，逐项采用和复核见[a14 现有项目清单](../requirements/changes/add-architecture-evolution/acceptance.md#a13-现有项目采用清单)。

## 补齐项目初始化目录

已有项目在项目根运行专用入口的 `update --dry-run` 查看预览，再用 `update` 按提示确认。也可用专用绝对路径执行 `devkit upgrade --root "$project" --dry-run`，再改用 `--apply` 确认。局部升级用新模板对比现状并生成回执，可以补建本版新增目录。只有首次接入现有业务仓库才使用 `adopt`；新建空项目用 `init`。

用同一专用 CLI 执行 `devkit intake scan` 查实际投递地址，查看 `docs/research/extracted/` 和 `docs/research/notes/`，再运行 `devkit gen --check`、`devkit lint --strict` 及项目入口的 `doctor`。模板文件、项目自有约定和宿主加载各有独立结果。保留升级回执供显式恢复。

## 多个项目共用 CLI

a5 只从当前目录定位一个项目总包并盘点该项目的票据与工作树。从项目外调用时没有项目盘点。多个项目的 `uv tool dir`、`uv tool dir --bin` 与 `command -v devkit` 指向同一安装时，一次替换会影响它们以后从 PATH 启动的进程。安装锁只串行化工具写入。

**执行限制**：先由各项目负责人核对依赖该槽位的项目、工单与真实写者。只要有其他项目仍依赖共享入口，或任何使用方状态未知，就延期共享 CLI 的安装、更新、重试及恢复。只读预览仍可用。`--root`、当前工作树干净、A 项目显示空闲、单独启动控制程序，均不能证明 B 项目安全。直接 `uv tool install --reinstall` 同样会替换共享入口。

在状态不明时保留原槽位和原工单。需使用 a5 做独立工作，可把 wheel 安装到单独虚拟环境，显式调用该环境的程序；避免从中对原槽位执行 `update --yes`、`--resume`、`--restore-cli` 或日志的 `recover.py --apply`。确需单独更新本项目模板时，先预览项目级 `devkit upgrade --dry-run`，沿用该项目已有变更与验收授权。共享宿主配置变更也须核对实际使用方。

恢复执行的条件是所有相关任务已明确接回或结束，或每一项受影响任务已经绑定、实测可独立继续使用兼容的旧环境，并在操作期间协调新派发。发现范围无法核实时继续延期。a5 由负责人执行这项跨项目阻断；程序只检查当前项目。定向运行记录见[验收交接](../handoff/verification.md)。

## 首次使用

旧 CLI 没有 update 入口，或在途任务需保留旧程序时，先把经校验的发布 wheel 安装到独立控制环境。保留现有 PATH 和 uv 工具目录。下面从私有发布页获取 a5，并预览固定版本升级。

```sh
control_dir=$(mktemp -d) &&
  gh release download v0.2.0a5 --repo github.com/zhimiyouwu33/workflow-kit --dir "$control_dir" &&
  (cd "$control_dir" && shasum -a 256 -c SHA256SUMS) &&
  uv venv --python 3.12 "$control_dir/venv" &&
  uv pip install --python "$control_dir/venv/bin/python" "$control_dir/devkit-0.2.0a5-py3-none-any.whl" &&
  repo_url=https://github.com/zhimiyouwu33/workflow-kit.git &&
  pin=$(git ls-remote --exit-code "$repo_url" 'refs/tags/v0.2.0a5^{}' | cut -f1) &&
  test -n "$pin" &&
  wheel_sha=$(awk '$2 == "devkit-0.2.0a5-py3-none-any.whl" {print $1}' "$control_dir/SHA256SUMS") &&
  "$control_dir/venv/bin/devkit" update --channel fixed --git-url "$repo_url" --commit "$pin" \
    --wheel "$control_dir/devkit-0.2.0a5-py3-none-any.whl" --sha256 "$wheel_sha"
```

默认只预览。从项目外调用针对本机，在已接入项目的子目录或区域工作树内调用时再核总包与各区。审阅后，在同一命令加 `--apply` 进行一次确认。对已获准执行的非交互环境可使用 `--yes`。安装后从新进程再运行 `command -v devkit` 和 `devkit --version`。

首次采用及历史实验分支的迁移见本页“查当前版本、候选与项目绑定”。手动选择固定 wheel 时提供 `--wheel`、`--sha256`、`--git-url` 和 `--commit`。执行前逐文件比对源码与包，只有摘要时可预览。

## 在途保护与恢复

未拆分项目直接复用三方合并。已拆分项目先核对当前总包、已派票、工作树和引用，仅推进已确认空闲且可从获准公共基线快进的区域。保留未提交、未合并与状态未知的工作。工单仍用获派时的程序、SPEC、契约和验证依据。旧程序已绑定到独立安装时可按计划提供 `--old-cli <绝对路径>`。否则共享阶段按实际影响延期。

人工合并、验证失败或用户定制需要处理时，按中文诊断查看阶段日志。修复后运行 `devkit update --resume <日志> --apply`，按日志内同一个目标重试。需还原时分别预览 `devkit update --restore-template <日志>` 与 `devkit update --restore-cli <日志>`，核准后加 `--apply` 或 `--yes`。已经形成提交的模板变更按 Git 历史审阅。启动器损坏时用独立 Python 运行同一日志目录下的 `python3 recover.py --apply`。产品功能回退沿用项目原有流程。

共享角色与 hook 的变化会影响新会话。保留当前任务现场，完成接回后再按需要启动新会话核实规范、技能、模型与权限。区域接手和双票步骤见[协作指南](continuity.md)。

Codex 0.172.0 的隔离实测中，首次安装的两个 hook 先显示待审阅。进入当前宿主的 hook 审阅页，核对命令和路径，再信任选定项。重新启动会话后，开头可见“项目简报，由 hook 自动注入”。信任由宿主和用户管理。
