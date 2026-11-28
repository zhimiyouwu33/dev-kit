# 投递资料、找回原件与恢复历史

把文件、目录或 ZIP 的路径交给当前区域的 Agent，或者先运行 `devkit intake scan` 查看本区约定地址。盘点可在只读会话运行。收件后保存来源号；按来源号找原件，按项目或区域索引浏览获准公开的内容。

项目默认投递目录是 `docs/research/raw/`，可以直接放 ZIP、单文件或整个目录。运行 `devkit intake scan` 核对本项目实际地址。已有固定布局指定其他位置时，继续使用扫描返回的地址。完成收件后，用 `devkit intake verify 来源号 --output docs/research/extracted/来源号` 在对应目录查看成员。原件和展开件留在本地，获准分享的摘要由助手发布到 `docs/research/notes/` 并维护专题索引。

从旧版本升级前，可用原专用 CLI 的 `intake scan` 记下仓外投递位置。升级后已归档资料仍按来源号查回。留在旧位置且尚未收件的文件，可将其原路径交给有写权的助手收件。

目标项目中，同一手册随 research-digest 固定安装在 `toolkit/skills/research-digest/curation.md`。从 a5 升级时沿用原项目索引，入口见工程规范和技能清单。

例如，把目录放进已登记的投递位置后说：“请整理本区收到的资料，把可共享的摘要放进区域索引。”也可以直接给目录路径。Agent 在当前写权和共享许可内完成收件、分类、建专题与索引检查。下方 JSON 是给操作工具的 Agent 用的。

## 收件与归属

1. 在项目根、区域目录或派发工作树执行 `devkit intake scan`。派发区使用现有票据和会话身份。无票项目由负责人在已提交的 layout.toml 指定 `intake_owner`，也可在本项目用 `git config --local devkit.intakeOwner 负责人会话身份` 登记。Kit 读取现有宿主身份或明确配置的 DEVKIT_SESSION_ID，写权来自项目负责人或当前固定票。仅有同一系统账户时，Kit 的核验属于流程约束。
2. 执行 `devkit intake receive "/私有资料/设计包.zip"`，用 `devkit intake show 来源号` 查成员、清单和未读项。默认私有状态在仓外的 XDG_STATE_HOME 下。自定义仓内投递位置在已提交的 layout.toml 的 intake_inboxes 表登记（总包键 root，区域键用完整节点名）。资料须受 Git 忽略，已跟踪的业务文件须留在原处并按诊断处理。外部复制在下一次盘点发现。原件核验用 `devkit intake verify 来源号`，导出加 `--output 尚不存在的私有路径`。a5 私有 ZIP 的 archive/SHA 目录用 `devkit intake verify --legacy 目录`。
3. 根据内容准备私有分类文件。以下示例用于可读的单成员 ZIP。把 show 已列出的未读项完整填回；有实质疑问时，在 questions 逐项填 question、recommendation 和 impact。归属未定可填 ownership 为 pending。sharing 为 private 表示仅私存，awaiting_permission 表示等待共享许可。获准公开待归属摘要时，在发布计划单独设置 share 为 true；不确定时保留在私有区。

```json
{"status":"classified","topics":["design-review"],"types":["候选设计"],"areas":[],"uses":["审核参考"],"unread":[],"questions":[],"members":[{"path":"design.md","topics":["design-review"],"types":["候选设计"],"areas":[],"uses":["审核参考"]}]}
```

4. 执行 `devkit intake classify 来源号 --file 私有分类.json`。选择可共享的摘要，各专题可分别发布。总包上级索引为 docs/INDEX.md，节点为 modules/节点/INDEX.md。用 sha256sum 读取现有文件字节摘要；新目标用 JSON null。上级索引须已存在。

```json
{"topic":"design-review","title":"发票候选设计","summary":"候选提出退款例外。业务负责人尚未确认。适用于发票区域的设计审核。","expected":{"index":"替换为上级索引当前的64位摘要","topic_index":null,"source":null,"summary":null}}
```

5. 执行 `devkit intake publish 来源号 --file 发布计划.json`。读者按上级 INDEX → 专题 INDEX → summary.md 和 SOURCE.md 定位。盘点结果 followup 按来源号列出待分类、缺许可和待续的专题。遇 open_target 时，从 show 的 publication_targets 找原工作树。尚未完成时，用 `devkit intake resume 来源号 --topic design-review` 续做；旧摘要发生冲突时，先保留双方并由当前写者核实，必要时恢复预期输入再续做。旧票停工后由新写者接回。替换或移动后运行 devkit lint，检查链接及成员定位。未获确认的资料继续作为参考。

## 重大恢复的两次决定

先从变更单恢复需求，再固定目标设计。把 layout.toml 顶层的 route 设为 existing，recovery_change 指向项目或区域的变更目录，例如 docs/requirements/changes/add-history。第一次提交固定 delta.md（行为与例外）、coverage.md（原始段、范围、摘要、去向和缺口）、acceptance.md（验收方向）。保持历史原件或权限域内的来源号可复查。

独立 Reviewer 核对原件、语义、废止、冲突和验证办法，把下面的记录放进该变更的 review.md 并单独提交。每项 inputs 用 `git rev-parse 提交:仓内路径` 取 Git blob；私有数据可通过受权来源清单的固定 blob 关联。作者、审核人和覆盖判定须填写实际值。

```devkit-requirements-review
revision = "需求送审完整提交"
author = "需求作者"
reviewer = "独立审核人"
status = "pass"
coverage = "填写已读边界、已修正项、例外、残余和复核依据"
[inputs]
"docs/requirements/changes/add-history/delta.md" = "送审 blob"
"docs/requirements/changes/add-history/coverage.md" = "送审 blob"
"docs/requirements/changes/add-history/acceptance.md" = "送审 blob"
```

取得真实所有者决定后，将记录写入原 proposal.md 并在审核提交之后提交。此记录保留人的决定和版本，身份由项目既有授权机制核实。方案随后使用 design inspect 固定指纹、独立设计审核、design approve 和 design verify，获准后按原流程派发。

```devkit-requirements-decision
owner = "实际负责人"
status = "approved"
decision = "记录确认的范围、例外及决定出处"
review_revision = "含完整独审记录的提交"
```

需要定向修订时，按上述顺序重新固定变化的输入、审核和决定。旧票按获派版本读取。新克隆须带完整可达历史并重新建立本地设计批准及运行回执。

## 独立交付设计版本

普通修改保留 Git 历史。重要版本按完整提交分别建空导出目录，在外部交接目录保存来源号、用途、审核状态、完整 Git SHA、`git ls-tree -r 提交 -- 路径` 清单、`git diff 前驱 提交 -- 路径` 和 `git archive --format=zip -o 全新路径.zip 提交 -- 路径`。对导出物运行 sha256sum，在空目录解包并与固定清单复核；需要完整父链时另建 Git bundle 并在独立克隆验证。涉及私有资料时按已获准共享范围选择文件。当前规格仍从原 SPEC 和项目索引读取。
