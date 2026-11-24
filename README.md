# Workflow Kit · 通用项目工作流 v0.1.0

**把一个项目分成能独立施工、能续接、能在固定候选上验收的工作区域。**
用同一套版本化底座管理总包、区域和任务；Agent 按任务加载需要的技能，程序核对 Git、范围和证据。
适用于未来新建或接手的项目，业务代码保留原路径。
首版是可运行的本地 CLI、项目级技能与文档，无需后台服务、模型 API 或付费 CI。

**首次接手请先读：[项目需求与接手主文档](docs/PROJECT-HANDOFF.md)。** 它说明为什么做、完整目标、原始需求出处、首版证据边界、未完成项及建议的下一工作包；本README以下是v0.1试用入口，不代表全部项目范围。

## 最短试用

**安装 Python 3.11+ 和 Git 后，三条命令即可运行独立演示。** 私有仓库克隆使用你本机已有的 GitHub 登录方式。

```sh
git clone https://github.com/zhimiyouwu33/workflow-kit.git
cd workflow-kit
python -m workflowkit demo --output ../workflow-kit-demo
```

系统命令是 `python3` 时替换 `python`。输出目录须不存在或为空。打开 `../workflow-kit-demo/report.md` 查看实际结果；`report.json` 与 `evidence/` 保存机器记录和原始日志。

演示会实际完成：

1. 建立总包、两个区域、共同合同和两个独立 Git worktree。
2. 记录未提交路径与续接说明，生成新 Agent 的任务上下文，再接回组合；检查点不备份未提交文件。
3. 对同一提交构建一个产物，从真实本地 HTTP 入口检查版本、刷新、原值、审核和原批次。
4. 注入“原值链接改读 latest”的错误：局部单测通过，完整旅程失败，发布登记被阻止。
5. 重新运行旧产物，确认示例数据未被覆盖；另验证已有 CLI 的原目录和 AGENTS.md 保留。

演示结束会停止 HTTP 进程。查看页面时，在演示输出目录运行：

```sh
python good-build.pyz --config runtime-config.json --data data-snapshot.json
```

打开命令打印的地址并加上 `/view/v1`。将 `good-build.pyz` 换成 `bad-build.pyz` 可观察错误版本链接。按 `Ctrl+C` 停止。

## 文档导航

**新接手先读主文档，试用时看快速上手，涉及设计变化再沿链接查原件。**

| 文档 | 解决什么问题 |
|---|---|
| [项目需求与接手](docs/PROJECT-HANDOFF.md) | 完整目标、需求进度、固定证据、下一工作包与待决定事项 |
| [用户原始需求](docs/requirements/user-requests.md) | 当前对话中的原话转录U01—U06，明确出处和缺口 |
| [快速上手与命令](docs/quickstart.md) | 接入项目、建区域、开任务、调用 Agent、验收和归档 |
| [架构图与职责](docs/architecture.md) | 总包、区域、任务、技能和证据如何连接 |
| [完整目录说明](docs/directory.md) | 原件、派生视图、源码和本地状态各放哪里 |
| [Agent 与技能](docs/agents.md) | 五项按需技能、宿主适配与写入边界 |
| [验证记录](docs/verification.md) | 实际测试、反例、独立审核和未验证范围 |
| [发布与升级](docs/release-and-upgrade.md) | 固定版本、手动升级、回退和本地记录移交 |
| [变更记录](CHANGELOG.md) | 产品版本的实现与兼容变化 |
| [设计依据 v0.2](docs/design/design-v0.2.md) | 完整设计原文；文档修订号不等于产品版本 |

## 首版能做什么

**已实现的是可核验的工作流程与原生技能入口。**

| 能力 | 首版行为 |
|---|---|
| 项目接入 | 新建或映射现有 Git 项目；保留现有指令与代码 |
| 区域管理 | 稳定 ID、归属、依赖、合同、路径；检查重叠与环 |
| 开工与续接 | 从有效基线创建短分支/worktree，固定输入摘要，保存检查点 |
| 上下文聚焦 | 短任务入口、必要约束、按需资料及技能路由 |
| 范围检查 | 比较提交、暂存、未提交和未跟踪变更，检查重命名两端 |
| 候选与证据 | 固定源码、产物、配置和数据文件；真实执行绑定命令；失败或未运行时阻止登记 |
| 发布登记 | 明确回执绑定本次检查组合；保留上一发布引用；状态明确为 NOT_DEPLOYED |
| 项目级技能 | 为 Codex 或 Claude Code 安装五项标准 SKILL.md 和参考资料；拒绝覆盖冲突文件 |

首版不会自动启动或编排模型，不会部署业务服务器，也不会恢复生产数据。目录和 worktree 是施工组织方式；强权限隔离需要宿主执行环境。本地审核者名称是回执声明，受保护的生产发布还需外部身份、CI 和凭据边界。

## 本地验证

**本地验证可直接运行，无需 GitHub Actions。**

```sh
python -m unittest discover -s tests -v
python tools/verify.py --output ../workflow-kit-verification
```

第二条会保存测试输出、演示结果、当前 kit 内容摘要及环境信息。它不会安装依赖、调用模型或推送代码。受保护 CI 可以复用相同命令；本仓库首版没有启用托管 CI 和分支规则。

开始接入真实项目前，建议先运行一次演示，再只选择一个工作包试用。支持范围和已知限制见[验证记录](docs/verification.md)。
