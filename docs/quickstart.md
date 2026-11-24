# 中文快速上手

**先运行 README 演示，再把同一工具绑定到一个真实项目。** 示例命令默认终端位于 kit 仓库；`--root` 放在子命令前，路径可换成实际绝对路径。

## 1. 接入总包

**接入只增加工作流绑定，保留原有代码和已有 AGENTS.md。**

```sh
python -m workflowkit init ../my-project --id p01 --name "我的项目"
python -m workflowkit --root ../my-project doctor
```

在 `.workflow/docs/blueprint.md` 写清当前目标、关键约束、数据所有者与整体验收。在 `.workflow/project.json` 维护全局规则。已有仓库主分支不是 `main` 时，初始化加 `--base master` 等实际分支名。

默认 `root` 兼任唯一工作区职责；没有稳定边界时直接在 root 开任务。已存在 `.workflow/` 会拒绝重复初始化。当前原件需由操作者审查并提交后才能开工，CLI 不替你提交业务代码。

## 2. 按需增加区域

**区域是责任映射，代码不用搬家。** 先创建或定位合同原件，再登记提供方和消费方。

```sh
python -m workflowkit --root ../my-project area add records --name "资料" --path src/records --contract docs/contracts/record.md
python -m workflowkit --root ../my-project area add portal --name "查询" --path web/portal --depends-on records --contract docs/contracts/record.md
python -m workflowkit --root ../my-project area list
```

`AREA.json` 是原件；区域 `INDEX.md` 保存需求、设计、决定和资料的导航。两个非 root 区域不能登记重叠写入路径；依赖必须已经存在，循环依赖会报错。`container_id` 表示归属，`depends_on` 表示协作，`derived_from` 可登记历史来源。

将文档、合同和元数据提交到集成线。暂时没有依赖时，省略 `--depends-on`；没有合同就省略 `--contract`，不能指向不存在的假文件。

## 3. 绑定真实检查

**检查是项目已有命令，PASS 由实际进程产生。** `--` 后是参数数组，不是 shell 脚本字符串。

```sh
python -m workflowkit --root ../my-project bind-check unit --timeout 120 -- "{python}" -m unittest discover -s tests
python -m workflowkit --root ../my-project bind-check journey --timeout 120 -- "{python}" checks/journey.py
```

检查默认必需；非发布要求可加 `--optional`。检查绑定进入 `.workflow/project.json`，请审查并提交。至少有一项必需检查才能冻结候选。

| 传入检查的值 | 用法 |
|---|---|
| `{python}` | 当前解释器；仅整个参数匹配时替换 |
| `{artifact}`、`{config}`、`{data}`、`{entry}` | 替换冻结候选中的对应值；未指定 data 时为空字符串 |
| `WORKFLOW_SOURCE_SHA` | 项目检查用于核对服务实际构建身份 |
| `WORKFLOW_ARTIFACT` / `CONFIG` / `DATA` / `ENTRY` | 环境变量提供产物、配置、数据文件路径和真实入口 |

HTTP 服务必须由项目先启动；检查脚本应向真实入口核对版本，再跑完整旅程。通用 CLI 只传值并核查输入不变，无法凭一个 URL 推断远端服务器实际运行了什么。

## 4. 新任务与新 Agent

**一个任务固定一组输入和一个写入范围，保持短分支。**

```sh
python -m workflowkit --root ../my-project task start t001 --area portal --title "固定版本链接" --goal "刷新后仍能查询原版本" --acceptance "页面、原值、审核与批次都保留同一版本" --allow web/portal
python -m workflowkit --root ../my-project task context t001 --out ../t001-context.md
python -m workflowkit --root ../my-project status
```

默认分支示例：`task/p01/portal/int/t001`。默认工作区：项目同级 `my-project-work/t001`。`int` 是可读提示，真正目标保存在任务 `target_ref`；任务基线以完整 SHA 为准。

在任务工作区打开新的 Codex、Claude Code 或其他 Agent 会话，将 `t001-context.md` 作为任务入口。读取任务、约束和指向的相关原件后施工。CLI 不自动启动模型，也不保证宿主没有继承其他会话历史。

选装原生技能时，在创建任务前运行并提交生成文件：

```sh
python -m workflowkit --root ../my-project skills install --host codex
python -m workflowkit --root ../my-project skills install --host claude
```

只安装实际使用的宿主即可。已有同名不同内容会阻止安装；已有项目指令不会被改写。实际宿主加载和权限策略需在本机核对，见[Agent 说明](agents.md)。

## 5. 中断、续接与接回

**中断时保存事实，接手时沿用任务 ID。**

```sh
python -m workflowkit --root ../my-project task checkpoint t001 --done "已接好固定版本链接，尚未提交" --next "补刷新反例并运行旅程" --risks "尚未验证真实入口"
python -m workflowkit --root ../my-project task context t001
python -m workflowkit --root ../my-project task scope t001
```

范围检查返回 `ok: false` 时先处理越界或协调职责。实现者在自己的 worktree 审查、测试、提交；集成人员在目标集成线检查并执行正常 Git 合并。公共合同变化先由总包和受影响区域接受，再开新任务或更新明确的任务安排。

```sh
git -C ../my-project merge --no-ff task/p01/portal/int/t001
python -m workflowkit --root ../my-project task close t001 --status completed
```

`close` 仅解除写者登记，不代表验收通过，也不删除工作区。旧记录的输入与基线不会被悄悄改写。工作区删除后仍可查看记录，但未提交代码恢复能力取决于你保留的文件和 Git 状态。

## 6. 固定候选并登记发布

**先提交全部原件，构建一次，再对同一产物和真实入口验收。** 配置文件应只包含可归档的非密钥配置；生产凭据另由执行环境提供。

```sh
python -m workflowkit --root ../my-project candidate freeze c001 --artifact ../artifacts/app.pyz --config ../artifacts/config.json --data ../artifacts/data.json --entry http://127.0.0.1:8080
python -m workflowkit --root ../my-project candidate run c001 --check unit
python -m workflowkit --root ../my-project candidate run c001 --check journey
python -m workflowkit --root ../my-project candidate verify c001
python -m workflowkit --root ../my-project candidate accept c001 --reviewer F --note "核对固定入口与原始证据，接受此组合"
python -m workflowkit --root ../my-project release record v0.1.0 --candidate c001
```

源码、kit、产物或配置变更后不能继续沿用原候选。必需检查重跑后须重新签收；中断证据不完整时保留旧候选并创建新候选，不删记录来取得通过。

发布登记状态是 `NOT_DEPLOYED`。业务上线、运行身份确认、代码回退和数据恢复仍需按项目发布清单执行。第二版可使用 `--previous v0.1.0` 登记上一发布。

## 7. 保存记录与可选安装

**源码 Git 与本机运行记录分别保存。**

```sh
python -m workflowkit --root ../my-project export --output ../my-project-evidence
python -m pip install .
workflow-kit --help
```

`export` 复制本地任务、候选、日志和发布登记。产物、配置、数据文件和 Git 提交仍需另行保留；归档不是完整灾备。安装后可从任意目录调用 `workflow-kit`，与 `python -m workflowkit` 同一个入口。

命令退出码：`0` 成功，`1` 实测或核验不通过，`2` 参数/前提/运行环境错误。若进程被强制结束后出现残留项目或候选锁，先确认无在运行进程并保留证据，再人工处理锁；任务锁由操作系统管理。
