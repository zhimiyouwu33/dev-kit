# 目录与存放位置

**kit 源码、业务项目原件和本地运行记录有各自的维护入口。** 先确定对象属于哪一处，再修改原件或重新生成视图。

## kit 仓库

**通用命令与资源随 kit 一起发布。** Python 模块为 CLI 提供项目、任务和候选接口，Markdown 和 JSON 资源随包分发。

```text
workflow-kit/
├── AGENTS.md
├── README.md
├── pyproject.toml
├── docs/
│   ├── PROJECT-HANDOFF.md           # 首次接手入口；完整目标与需求级进度
│   ├── requirements/user-requests.md # 用户原话U01—U06转录及来源限制
│   ├── architecture.md
│   ├── directory.md
│   ├── agents.md
│   ├── quickstart.md
│   ├── verification.md
│   ├── verification/                # 本次实跑的验证快照
│   ├── release-and-upgrade.md
│   ├── implementation-status.md
│   ├── decisions/0001-small-core.md
│   ├── design/design-v0.2.md
│   └── plans/2026-11-24-v0.1.md
├── tests/
├── tools/verify.py
├── CHANGELOG.md
└── workflowkit/
    ├── __init__.py
    ├── __main__.py
    ├── cli.py
    ├── common.py
    ├── project.py
    ├── tasks.py
    ├── evidence.py
    ├── demo.py
    └── resources/
        ├── profiles.json
        ├── skills/workflow-<能力>/
        │   ├── SKILL.md
        │   └── references/<按需资料>.md
        └── templates/
            ├── task.md
            ├── handoff.md
            ├── review.md
            ├── release.md
            └── rollback.md
```

| 入口 | 职责 |
| --- | --- |
| `cli.py`、`__main__.py` | 命令路由、结构化输出与退出状态 |
| `common.py` | JSON、Git、路径和摘要的公共操作 |
| `project.py` | 接入、区域、检查命令绑定与技能安装 |
| `tasks.py` | 基线、worktree、上下文、写入检查与检查点 |
| `evidence.py` | 候选冻结、检查执行与核验、人工回执与发布登记 |
| `demo.py`、`tests/` | 可重复演示与回归验证 |

## 接入后的业务项目

**已审阅的绑定和所选宿主的项目级技能随业务项目版本管理。** 业务文件保留原路径。区域通过 `AREA.json` 引用代码、说明与合同所在位置。

```text
业务项目/
├── AGENTS.md                           # 缺失时生成；保留现有项目指令
├── .workflow/
│   ├── project.json                     # 项目原件、集成线、检查绑定
│   ├── kit.lock.json                    # kit 身份与已安装资源摘要
│   ├── INDEX.md                         # 短入口；当前区域用status查询
│   ├── docs/blueprint.md                # 项目蓝图原件
│   └── areas/
│       ├── root/
│       │   ├── AREA.json                # 默认兜底区域
│       │   └── INDEX.md                 # 区域阅读入口
│       └── <区域 ID>/
│           ├── AREA.json                # 区域绑定原件
│           └── INDEX.md                 # 区域阅读入口
├── .agents/skills/workflow-<能力>/       # Codex 项目级安装产物
├── .claude/skills/workflow-<能力>/       # Claude Code 项目级安装产物
└── <既有业务文件与目录>
```

按需选择宿主安装路径。安装后的技能目录包含正文和相对链接所指的参考资料，内容来源是 kit 的 `resources/skills/`。

## 本机运行记录

**Git common-dir 下的 `workflowkit/` 保存本机状态。** common-dir 是同一仓库的各 worktree 共用的 Git 管理目录，以 `git rev-parse --git-common-dir` 的实际结果为准。

| 对象 | 位置与用途 |
| --- | --- |
| 任务 | `workflowkit/tasks/<任务 ID>.json`，固定任务范围、基线以及续接入口 |
| 写者登记与检查点 | `workflowkit/`，关联任务及实际工作区 |
| 候选 | `workflowkit/candidates/<候选 ID>/candidate.json`，保存冻结身份 |
| 检查与回执 | 候选目录中的 `runs/<运行 ID>/{started.json,result.json,output.log}` 与 `reviews/<回执 ID>.json` |
| 发布登记 | `workflowkit/releases/<版本>.json`，绑定候选、检查与回执 |
| 默认任务工作区 | 仓库同级的 `<仓库名>-work/<任务 ID>`，工作树中的源码由对应 Git 分支管理 |
| 演示输出 | 调用者指定的输出目录，生成独立测试仓库、报告和机器可读结果 |

跨机器保留证据时用 `export --output` 归档本机记录，并保留其关联的 Git 提交、产物和配置。归档若需共享，先检查日志中是否含敏感数据。

证据：[实现合同](plans/2026-11-24-v0.1.md)、[Git worktree 文档](https://git-scm.com/docs/git-worktree)。
