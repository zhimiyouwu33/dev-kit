# 在新项目接手 NautilusTrader 技术资产

本页记录首次交付。当前移交使用 [Q1 修补程序和固定回执](index-review/INDEX.md) 中的 kit-release.zip，搭配本目录的 nautilus-trader.zip 和 nautilus-successor.zip。首次接入后即可离线检索 RC8、RC9 的开发文档、API 参考、示例、接口存根和已做过的版本研究。Linux x86_64 上的真实运行探针对照及其解释随资产同行。项目采用关系由项目自己的 SPEC、技术台账和工单维护。

## 核对制品和项目

受测源码为 `86b58d3d51572a38891f66ccdd85514508d7e510`，版本 `0.2.0a15`。从可信的固定提交取 checksums.txt；在交付目录中用 `sha256sum -c checksums.txt` 核对整套 ZIP，单独移交时核对其中对应行。将 kit-release.zip 解到一个新目录，在其中运行 `sha256sum -c SHA256SUMS`。已有 Kit 项目使用与该 wheel 绑定的启动器或独立程序槽。新项目可用 Python 3.12+ 的独立虚拟环境安装。

```sh
python3 -m venv kit-slot
kit-slot/bin/python -m pip install --no-index --no-deps ./devkit-0.2.0a15-py3-none-any.whl
kit-slot/bin/devkit --version
```

本机测试包括 Python 3.13；wheel 无运行时第三方依赖。在本说明后续命令中，devkit 指上述槽内的可执行文件，工作目录为目标项目 Git 根。新项目可先用 `devkit init <目录> --name <名称>` 并初始化 Git。由项目负责人按[收件手册](../../manual/curation.md)登记真实会话写者。预览只需有读取权限。

## 接入两版并查询

将 `packages` 设为本目录在目标机上的绝对路径，供方提供的两个包 SHA-256 如下。同一份包重复应用可返回 present。预览须核对权限、来源、维护人、成员、版本与遗漏。

```sh
base=0a09c2d28afa20f878f4de43bf3b83e16fb65ecce355ee9bc94165e14c6c0dc5
child=875b22dc63e0c180599126912eab5e8133c2897eca62abd7f0f01a32161b16ef
nt_sha=a10a93bb3a049be96772542334dd6920944ade08bf135d4739cfcc72391ae49c
child_sha=214075a4f02f0f49b8ec11de40033e45ed9b6c6ed8b6f0ae92f1ec08537e788f
devkit asset receive "$packages/nautilus-trader.zip" --sha256 "$nt_sha"
devkit asset receive "$packages/nautilus-trader.zip" --sha256 "$nt_sha" --apply
devkit asset find nautilus-trader "$base" v2.0.0rc9 'heartbeat intervals' --limit 3
devkit asset receive "$packages/nautilus-successor.zip" --sha256 "$child_sha"
devkit asset receive "$packages/nautilus-successor.zip" --sha256 "$child_sha" --apply
devkit asset compare nautilus-trader "$base" "$child"
devkit asset show nautilus-trader "$child"
```

命中 `docs/concepts/live.md` 的 Heartbeat timeout 小节后，读命中行附近的官方原文。已有项目也可直接问“当前采用哪个版本”“RC9 对目录维护和报表有什么影响”。用 show 输出的 directory 定位本项目收件私有状态目录中的固定修订，进入其 files/，先读 README.md、capabilities.md、comparison.md。运行 `sha256sum -c SHA256SUMS` 可离线重核原件，`python3 -I replay.py discover` 可重放固定发布快照。执行 wheel 探针另需约定平台和经核准的 wheel，下载入口及离线预置方法见包内 README。实测的是代表性消费者；业务项目采用或升级由各项目签收。

## 在下一工作区继续维护

将 show 给出的修订目录复制到新的自有维护目录。优先通过原有索引定位资料。将新发现写成一个注明版本、官方相对路径、行号、文件摘要和证据范围的文件，加入 asset.json 的 files，并按包内惯例更新 files/SHA256SUMS。运行以下命令并另行传递输出的 ZIP 摘要。

```sh
devkit asset pack work/asset.json next.zip --parent "$child"
```

接收方用同一 receive 流程先查父链，再查 compare。实测 B 的新增条目为 heartbeat.md，清单也发生变化。若另一个维护者从同父派生，预览会标记 fork；负责人保留双方，决定并存时显式加 --keep-fork，人工合并后用两个 --parent 打包。任一旧引用仍可固定回查。升级或回退业务采用应沿原票审批与复测。

同步下一版使用[官方资料同步、检索和项目升级手册](../../manual/upstream.md)。保留已有版本、索引及研究，按原选择范围运行 asset sync，以已接入修订作为 --previous，必要时指定 --previous-commit。检查增量差异后只分析与采用方相关的能力。网络不可用时可继续利用已归档资料，新的发布状态标记未知。

当前程序可索引 .md、.rst、.txt、.py 和 .pyi。浏览网页、图片、外部嵌入和运行依赖的离线覆盖按各包清单核实。其他获准共享的文件可随清单打包，由接收方按格式查阅。
