"""Portable command line entry. Every process exit is explicit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

from . import __version__
from .common import WorkflowError, state_dir


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="workflow-kit", description="通用项目、区域、任务与候选证据工具包")
    top.add_argument("--version", action="version", version=__version__)
    top.add_argument("--root", type=Path, default=Path.cwd(), help="项目仓库路径；放在子命令前")
    commands = top.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="映射新项目或既有项目；不提交代码")
    init.add_argument("path", type=Path)
    init.add_argument("--id", required=True)
    init.add_argument("--name", required=True)
    init.add_argument("--base", default="main")
    area = commands.add_parser("area", help="区域元数据")
    areas = area.add_subparsers(dest="action", required=True)
    add = areas.add_parser("add")
    add.add_argument("id")
    add.add_argument("--name", required=True)
    add.add_argument("--path", action="append", required=True)
    add.add_argument("--depends-on", action="append", default=[])
    add.add_argument("--contract", action="append", default=[])
    add.add_argument("--owner", default="area-owner")
    add.add_argument("--container", default="root")
    areas.add_parser("list")
    binding = commands.add_parser("bind-check", help="绑定真实检查命令，默认必需；-- 后填写argv")
    binding.add_argument("name")
    binding.add_argument("--optional", action="store_true")
    binding.add_argument("--timeout", type=int, default=120)
    commands.add_parser("doctor", help="验证项目绑定、路径、区域依赖")
    commands.add_parser("status", help="显示当前原件和本地任务状态")
    task = commands.add_parser("task", help="短任务与独立worktree")
    tasks = task.add_subparsers(dest="action", required=True)
    start = tasks.add_parser("start")
    start.add_argument("id")
    start.add_argument("--area", default="root")
    start.add_argument("--title", required=True)
    start.add_argument("--goal", required=True)
    start.add_argument("--acceptance", action="append", required=True)
    start.add_argument("--allow", action="append")
    start.add_argument("--input", action="append")
    start.add_argument("--base")
    start.add_argument("--workspace", type=Path)
    start.add_argument("--host", choices=["generic", "codex", "claude"], default="generic")
    context = tasks.add_parser("context")
    context.add_argument("id")
    context.add_argument("--host", choices=["generic", "codex", "claude"])
    context.add_argument("--out", type=Path)
    checkpoint = tasks.add_parser("checkpoint")
    checkpoint.add_argument("id")
    checkpoint.add_argument("--done", required=True)
    checkpoint.add_argument("--next", required=True)
    checkpoint.add_argument("--risks", default="")
    scope = tasks.add_parser("scope")
    scope.add_argument("id")
    close = tasks.add_parser("close")
    close.add_argument("id")
    close.add_argument("--status", choices=["completed", "abandoned"], default="completed")
    candidate = commands.add_parser("candidate", help="固定提交、产物和入口的本地候选")
    candidates = candidate.add_subparsers(dest="action", required=True)
    freeze = candidates.add_parser("freeze")
    freeze.add_argument("id")
    freeze.add_argument("--artifact", required=True)
    freeze.add_argument("--config", required=True)
    freeze.add_argument("--entry", required=True)
    freeze.add_argument("--data")
    run = candidates.add_parser("run")
    run.add_argument("id")
    run.add_argument("--check", required=True)
    verify = candidates.add_parser("verify")
    verify.add_argument("id")
    accept = candidates.add_parser("accept")
    accept.add_argument("id")
    accept.add_argument("--reviewer", required=True)
    accept.add_argument("--note", required=True)
    release = commands.add_parser("release", help="登记已核验组合；不会部署服务器")
    releases = release.add_subparsers(dest="action", required=True)
    record = releases.add_parser("record")
    record.add_argument("version")
    record.add_argument("--candidate", required=True)
    record.add_argument("--previous")
    skills = commands.add_parser("skills", help="项目级原生技能入口；不修改全局配置")
    skill_commands = skills.add_subparsers(dest="action", required=True)
    install = skill_commands.add_parser("install")
    install.add_argument("--host", required=True, choices=["codex", "claude"])
    export = commands.add_parser("export", help="显式归档本地运行记录；提交前检查日志是否含敏感数据")
    export.add_argument("--output", required=True, type=Path)
    demo = commands.add_parser("demo", help="创建独立示例并实际运行成功/失败关口")
    demo.add_argument("--output", required=True, type=Path)
    return top


def execute(args: argparse.Namespace):
    from . import project, tasks, evidence
    root = args.root.resolve()
    if args.command == "init":
        return project.init_project(args.path.resolve(), args.id, args.name, args.base)
    if args.command == "area":
        if args.action == "add":
            return project.add_area(root, args.id, args.name, args.path, args.depends_on,
                                    args.contract, args.owner, args.container)
        return project.status(root)
    if args.command == "bind-check":
        argv = args.argv[1:] if args.argv and args.argv[0] == "--" else args.argv
        return project.bind_check(root, args.name, argv, not args.optional, args.timeout)
    if args.command == "doctor":
        return project.doctor(root)
    if args.command == "status":
        return project.status(root)
    if args.command == "skills":
        return project.install_skills(root, args.host)
    if args.command == "task":
        if args.action == "start":
            return tasks.start_task(root, args.id, args.area, args.title, args.goal,
                                    args.acceptance, args.allow, args.input, args.base,
                                    args.workspace, args.host)
        if args.action == "context":
            value = tasks.task_context(root, args.id, args.host)
            if args.out:
                target = args.out.resolve()
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("x", encoding="utf-8") as stream:
                    stream.write(value["text"])
                return {"context_path": str(target), "warnings": value.get("warnings", [])}
            return value["text"]
        if args.action == "scope":
            return tasks.check_scope(root, args.id)
        if args.action == "checkpoint":
            return tasks.checkpoint(root, args.id, args.done, args.next, args.risks)
        return tasks.close_task(root, args.id, args.status)
    if args.command == "candidate":
        if args.action == "freeze":
            return evidence.freeze(root, args.id, args.artifact, args.config, args.entry, args.data)
        if args.action == "run":
            return evidence.run_check(root, args.id, args.check)
        if args.action == "verify":
            return evidence.verify(root, args.id)
        return evidence.accept(root, args.id, args.reviewer, args.note)
    if args.command == "release":
        return evidence.record_release(root, args.version, args.candidate, args.previous)
    if args.command == "export":
        source = state_dir(root).resolve()
        target = args.output.resolve()
        if target.exists() or target == source or source in target.parents:
            raise WorkflowError("归档目标必须是状态目录以外的全新目录")
        shutil.copytree(source, target, ignore=shutil.ignore_patterns("*.lock", "*.tmp"))
        return {"archive": str(target), "note": "本地原件副本；含完整日志，分享前检查内容；未上传。"}
    if args.command == "demo":
        from .demo import run_demo
        return run_demo(args.output.resolve())
    raise WorkflowError("未知命令")


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    command_parser = parser()
    if "--" in raw:
        separator = raw.index("--")
        args = command_parser.parse_args(raw[:separator])
        if args.command == "bind-check":
            args.argv = raw[separator + 1:]
        else:
            args = command_parser.parse_args(raw)
    else:
        args = command_parser.parse_args(raw)
        if args.command == "bind-check":
            command_parser.error("bind-check 需要 -- 分隔检查命令，例如 bind-check unit -- python -m unittest")
    try:
        result = execute(args)
        if isinstance(result, str):
            print(result)
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and (result.get("ok") is False or result.get("status") == "FAIL"):
            return 1
        return 0
    except (WorkflowError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
