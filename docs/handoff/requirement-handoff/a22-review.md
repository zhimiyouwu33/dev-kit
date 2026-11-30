# Workflow Kit 0.2.0a22 独立安装与联合业务验收

独立 C 的验收结论为 **PASS**。从签收范围对应的 wheel 在空白独立槽安装，使用合成场馆预订项目完成 47 项黑盒断言。原始记录包含 56 次 devkit CLI 调用及 124 次 Git 调用。执行环境为 Linux x86_64、CPython 3.12.14。本次在另一个新建空槽安装后继 wheel 后，重做主旅程、补充反例及显式升级回退。

| 固定对象 | 已核验身份 |
|---|---|
| 受测产品 | `5629fe6c2022e2acda454b196c1cdaefe2f3055c` |
| 受测 Git 树 | `431926e580b64bba0c78b06563ae88754edb4d36` |
| wheel | `devkit-0.2.0a22-py3-none-any.whl` |
| wheel SHA-256 | `49d4b84515253e793a4ee9cf2bf74e402388218176c5bce294397f0528d182a1` |
| 对照 wheel | a21，SHA-256 `0e479588298737e316ac97f50d015bf122a275c5450aebf6dc109532db6894c5` |

456 个包文件逐一比对固定 Git blob、wheel 及安装槽。wheel 的 460 行 RECORD 逐个检查成员、散列与字节数，包括 RECORD 自身按规范留空的两项。隔离模式确认实际导入位置，实际 CLI 返回 0.2.0a22。

## 对前一候选的复验

相对首份候选，后继移动了阶段固定记录校验逻辑，并拆分澄清测试。独审另行比对 Git 两版函数的抽象语法树，12 个运行时函数与 20 个测试及夹具函数逐项相同。最终验收基于后继 wheel 的实际重跑，主旅程的合成签收提交为 `f0a151cc81fd442e76476a6955b2649bab6eaf98`。

## 放行与恢复

用 a21 安装槽初始化旧项目并完成旧 S1 批准。a22 可以读取其历史，标为 legacy-unverified。采用 v1 后，旧批准无法掩盖未答的全局费用责任。全新克隆可恢复条件、八项状态、历史回复的精确原文字节和替代关系。补入签署回复后，S0 原批准失效，重新审签后回到 S1；本次增量只列出 BILL。Q2 退修、漏 Q2、缺负责人批准分别停在正确的位置。补齐两项复核和当前批准后，仅进入 S2。

九类场景包括明示价格快照、用户指定的全表扫描改为复用唯一键、重试风险推断与确认、跨版本保留期冲突、负责人修订、拒绝促销、费用责任未答、排序局部后置、接手者恢复。CLI 核对关联证据及程序停点。专业语义和后置的实际业务影响仍由独立 Q2 对照原话判断。

测试从正式轮确认两项接回修复。已登记的全局待答项直接改为 not-needed 会在阶段门禁被点名阻断。仅变更两条需求之间的关系类别、保留同一份台账字节时，增量准确列出两个端点。另测伪造裁决对象、擅自提升推断、未解的跨版本冲突和已审但零入选，均未进入 S2。

用新槽实跑旧项目模板预览、本地采用及依据回执显式回退。模板清单恢复到升级前原字节，未提交的业务文件完好，原 a21 安装槽仍可读取旧阶段批准。未操作真实业务绑定或共享 CLI。

## 复演与边界

证据包内的 journey.py、extra_probes.py 和 verify_artifact.py 使用 Python 标准库。先用 uv 在独立槽分别安装核过摘要的 a21、a22 wheel，再运行以下命令。两处输出目录须尚不存在。

```bash
python journey.py /abs/a22/bin/devkit /abs/a21/bin/devkit case
python extra_probes.py /abs/a22/bin/devkit /abs/a21/bin/devkit case/booking counterexamples
python verify_artifact.py --wheel /abs/a22.whl --slot /abs/a22 --repo /abs/fixed-kit --revision 5629fe6c2022e2acda454b196c1cdaefe2f3055c --output identity.json
```

主旅程的 command/check 记录在 main/，补充反例在 extra/。extra/extra.bundle 含两个批次完整 Git 历史及所有相关分支。试跑初次升级时因测试夹具未在业务项目 docs/INDEX.md 登记 10 份新增材料，文档检查正常拒绝；该旧批次记录保留于 history/fixture-failure.json。初合产品曾错误放行待答需求，其预审原始反例见 history/red-history.json。两份历史失败材料均单列，本批计数仅取后继的 main/、extra/。

所有业务身份、回答和阶段授权均为合成样例。其原件在合成仓库中真实可回读，没有代表真实业务负责人发言。网页项目设置、托管跨平台 CI 与生产采用由各自证据单独裁定。独立审核角色为 ChatGPT Work Mode / Codex，2026-12-01（北京时间）。
