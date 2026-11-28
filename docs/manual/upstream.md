# 查询、更新和移交上游技术资产

项目第一次采用外部技术时，从技术台账和选型 ADR 开始。只需简单引用的依赖，登记官方链接、固定提交或制品摘要即可。需要跨项目复用时，在独立的维护目录建立一份共享资产。

## 首次整理与导出

维护目录包含 `asset.json` 和 `files/`。清单的 format 为整数 1，id 使用小写英文、数字和短横线。upstream 填稳定官方身份，versions 把版本或合同快照日期映射到完整 Git 提交或 SHA-256。SaaS 快照同时记录观察时间和未保证的服务状态。parents 首版填空数组。license 填许可及原件位置，sharing 为 shareable，maintainer 填责任人，omitted 写明离线缺口。files 仅列获准共享的普通文件相对路径。逐件核对内容、来源和许可，避免把私有记录列入清单。

在 files 下放逐版本固定原件、逐件出处、能力与相邻能力导航、差异、可共享的探针及适用条件。将上游事实、分析、推断、未知和项目实测写清。原件如果不能分发，可附指纹和固定链接，在 omitted 明示需联网或授权。用以下命令导出，保存输出中的 revision 和 sha256；同一输入可重复导出。

```sh
devkit asset pack work/asset.json transfer.zip
```

## 同步与查找官方文档

优先选择上游已经维护的开发文档、API 参考、示例和发布记录。先用 Git 从官方仓库取得标签，核对完整提交。sync 对已固定的本地 Git 对象读取，保留官方相对路径并生成该提交的检索索引。下例是 NT 双版资料的实际范围，`$repo` 为源仓库，`$pin8`、`$pin9` 为解引用后的完整提交。使用部分克隆时可加 --snapshot 指向同版已取得的源快照，程序仍逐件核 Git blob。未持有相应 Git 对象或快照时需先从上游取得。

```sh
source_url=https://github.com/nautechsystems/nautilus_trader.git
devkit asset sync "$repo" rc8 --upstream "$source_url" --commit "$pin8" \
  --path docs=.md --path examples=.md,.py --path python/nautilus_trader=.pyi \
  --extension .md --extension .py --extension .pyi --snapshot "$snapshot8"
devkit asset sync "$repo" rc9 --upstream "$source_url" --commit "$pin9" \
  --path docs=.md --path examples=.md,.py --path python/nautilus_trader=.pyi \
  --extension .md --extension .py --extension .pyi --snapshot "$snapshot9" --previous rc8
```

将同步输出的 files/ 归入共享清单，保留所选版本、许可和已有研究。同步报告列出新增、变动、删除、复用和读取量。新工作区可直接把已接入的修订目录作为 --previous；含多个索引时用 --previous-commit 选基点。先在新目录得到完整后继，再审清单打包。

日常设计从台账找到 ID，用 `devkit asset show <id>` 读取修订目录和 versions 标签，再把标签原样传给 find。带修订的 show 会逐件校验整个包，用于移交或完整性检查。下例定位一个官方小节。接收时程序逐项核对各固定索引的文档集合、Git blob、可检索行、类别及标题。续维护时也从复用原件核对这些行，旧工作区的残缺索引不能传入后继。修复需从已核准的原件重新同步后按正常流程移交。

find 的 hits 仅列 evidence_status 为 verified 的命中。程序按文件去重，只读入命中的原件，核对清单 SHA-256、Git blob 与索引行，报告 originals_checked 和 original_bytes_read。unverified_hits 只供定位：missing 表示缺少原件，modified 表示文件存在但摘要已变，index_mismatch 表示字节与清单相符但与索引不一致。离线引用请使用 verified 命中的版本、路径和行号，按需读相邻上下文。索引没有命中时请变换术语或记录未知，单次空结果不能排除原生能力。旧版已接入的工作区可对原 ZIP 重跑 receive 预览，核对完整索引。

```sh
devkit asset find nautilus-trader "$revision" v2.0.0rc9 'heartbeat intervals' --limit 3
```

## 新工作区接入

从项目绑定的 devkit 运行。在项目根使用单独渠道核准的完整包摘要。以下变量分别是收到的文件、其 SHA-256、稳定 ID 与修订号。先审预览中的来源、版本、维护人、许可、遗漏、成员路径与逐件摘要及谱系，再由已登记的项目总包写者应用。写者沿用资料收件的项目负责人登记和真实会话身份，见[收件手册](curation.md)。

```sh
devkit asset receive "$archive" --sha256 "$digest"
devkit asset receive "$archive" --sha256 "$digest" --apply
devkit asset show
devkit asset show "$id" "$revision"
```

show 返回 directory 和逐文件摘要。固定资料在该目录的 files 下，本地读取不需要访问上游。技术台账记录资产 ID、修订和来源。SPEC 或 ADR 单独记声明、锁、实际加载、制品及对应关系，标明领域、直接或动态调用点、配置、所依赖的行为、探针结果和环境。库安装版本与固定源码之间缺乏证据时注明未知。跨项目只传共享包，各自签收运行结论。

## 查询与升级判断

可以说“我们现在使用什么版本”“这个领域怎样对接”“看看这个技术更新了什么”。从已采用版本和固定资料定位接口、约束与原生替代机会。使用已有 Git、官方发布或项目包管理器按需只读检查，保存渠道、时间、稳定/预发布、撤回状态与观察范围。无定时轮询；断网、限流或不可见时记未知。对于 NT 交付物，read-first 和 release-snapshot 提供可重放的固定发布输入及在线发现入口。只在人工审过探针和环境后显式运行。

对完整版本跨度检查发行说明、源码、配置、数据、环境、许可及安全公告。结合直接代码、间接注册、配置和真实路径区分已证影响、可能影响、有界的无影响、未知。把受影响的升级送回原变更和工单，在独立旧/新环境复验关键行为、失败、恢复及数据，批准后再改有效依赖。原环境、快照和旧引用共同构成回退路径。

## 续维护与接回

从 show 给出的目录复制 asset.json 和 files 到新维护目录，保留原始修订。对补充资料逐件审共享许可，更新清单成员；清单可沿用路径到摘要的字典，pack 会重新读成员并计算摘要。也可换成文件名列表。单版本导出时只选该版本的资料及相应版本描述，用新 ID 表示独立维护的子集；同一资产的修订可以覆盖不同版本范围。

```sh
devkit asset pack work/asset.json successor.zip --parent "$revision"
```

旧环境先核准摘要，再预览、应用。新环境接收后继前需先接入其父链各包。show 列出可用修订、版本和并存的分支头，compare 给出字节差额。业务采用继续由本项目原票固定。需要退回时在自己的采用记录恢复旧修订与环境。

```sh
devkit asset compare "$id" "$revision" "$successor"
```

同父不同内容会显示 fork。接收方先保留双方制品；审核后如要并存，显式使用 receive 的 --apply --keep-fork。将人工核准的合并内容做成新包，pack 重复给出 --parent 引用双方，保留原修订。维护人改变时，总包从原维护者或项目负责人的实际交接记录核准，在 --transfer 指明依据，接收方本地留存。身份冒用或已知版本换指纹须独立核实。共享包不会执行其中的脚本。每包最多 4096 个普通成员，压缩及展开各限 128 MiB。最低接入版本为 Kit 0.2.0a15，格式 1。
