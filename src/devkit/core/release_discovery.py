"""Describe installation, project, policy and evidence without applying any change."""

import json
import os
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from devkit import __version__
from devkit.core import update_install
from devkit.core import update_regions as regions
from devkit.core.manifest import MANIFEST, project_path
from devkit.core.project_program import wheel_program
from devkit.core.release_candidates import observation
from devkit.core.release_origin import Local
from devkit.core.release_policy import evidence, observed_targets, saved_publication_problem
from devkit.core.update_journal import configuration
from devkit.core.update_source import EXPERIMENTAL, Source
from devkit.core.upgrade_plan import effective_version


def read_preference():
    path = configuration()
    if not path.is_file():
        return {"status": "unconfigured", "path": str(path)}
    data = json.loads(path.read_text())
    channel = data["channel"]
    if channel == "fixed" or "source" in data:
        source = Source(**data["source"])
        data["source"] = source.record()
        if source.kind == "wheel":
            data["availability"] = observation(source.spec)
        elif urlsplit(source.url).scheme == "file":
            folder = unquote(urlsplit(source.url).path)
            data["availability"] = observation(lambda: Local(folder).tree(source.pin))
        else:
            data["availability"] = {"status": "unknown", "reason": "本次未查询该固定 Git 来源的安装可达性"}
    if channel == "stable" and "source" not in data:
        return {"status": "legacy", "path": str(path), **data, "install_mode": "legacy_git"}
    if channel == "experimental" and "ref" not in data:
        return {"status": "legacy", "path": str(path), **data, "effective_ref": EXPERIMENTAL}
    return {"status": "configured", "path": str(path), **data}


def project(start):
    directory = start.resolve(strict=True)
    root = next((p for p in (directory, *directory.parents) if project_path(p, MANIFEST).is_file()), None)
    if root is None:
        return {"status": "unmanaged", "directory": str(directory)}
    item = json.loads(project_path(root, MANIFEST).read_text())
    bind = regions.checkout_identity(root).get("dispatch")
    binding = None
    if bind:
        payload = json.loads(regions.git(root, "cat-file", "blob", bind))
        binding = {"receipt": bind, "program": payload.get("program"), "ticket": payload.get("ticket")}
    codex_dir = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    receipt = codex_dir / "devkit-install.json"
    claims = json.loads(receipt.read_text()) if receipt.is_file() else {}
    version = observation(lambda: effective_version(item))
    return {
        "status": "managed",
        "root": str(root),
        "template_version": version.get("value"),
        "template_version_evidence": version,
        "template_source": item.get("update_source"),
        "pending_adoption": item.get("pending", []),
        "binding": binding,
        "codex_receipt": str(receipt) if claims else None,
        "codex_claims": sorted(
            key for key, value in claims.items() if isinstance(value, list) and value and value[0] == str(root)
        ),
    }


def advice(preference, targets):
    if preference["status"] != "verified":
        return {"status": "unknown", "reason": "现有来源配置不可读取"}
    value = preference["value"]
    channel = value.get("channel")
    if channel == "fixed":
        return {"status": "fixed", "reason": "保留已固定目标；切换线路由用户另行确认"}
    if value.get("install_mode") == "legacy_git":
        return {
            "status": "legacy",
            "channel": channel,
            "reason": "保留历史 stable Git 安装。采用精确 wheel 请显式选择 --channel stable --wheel",
        }
    if channel == "experimental":
        ref = value.get("ref", EXPERIMENTAL)
        return {"status": "experimental", "ref": ref, "reason": "保留已选实验分支；预览时再单独核对该分支"}
    if channel is None:
        return {"status": "unconfigured", "reason": "首次采用前需明确选择线路"}
    if channel not in targets:
        return {"status": "unknown", "reason": "保存的线路无法识别"}
    selected = targets[channel]
    if channel in {"stable", "prerelease"} and selected["status"] == "verified":
        blocked = observation(lambda: saved_publication_problem(channel, selected, value))
        if reason := blocked.get("reason") or blocked.get("value"):
            return {"status": "unknown", "channel": channel, "reason": reason}
    return {"status": selected["status"], "channel": channel, "reason": selected.get("reason")}


def running_program(installed):
    info = installed.get("value")
    source = None
    if info and Path(info["python"]).parent.parent == Path(sys.prefix) and info["version"] == __version__:
        if Path(__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
            source = info["source"]
    if source is None:

        def local_wheel():
            version, fixed, site = wheel_program(Path(sys.prefix))
            if version != __version__ or not Path(__file__).resolve().is_relative_to(site.resolve()):
                raise ValueError("当前入口的包来源与所见 wheel 槽不同")
            return fixed.record()

        source = observation(local_wheel).get("value")
    return {
        "version": __version__,
        "entry": sys.argv[0],
        "python": sys.executable,
        "source": source,
        "source_status": "verified" if source else "unknown",
    }


def discover(args):
    installed = observation(lambda: update_install.installed(probe=False).record())
    policy = observation(read_preference)
    local_project = observation(lambda: project(args.root or Path.cwd()))
    upstream = evidence(args.repository)
    running = running_program(installed)
    targets = observed_targets(running, installed, local_project, upstream)
    report = {
        "schema": 1,
        "running": running,
        "installed": {**installed, "path_entry": shutil.which("devkit")},
        "project": local_project,
        "preference": policy,
        "upstream": upstream,
        "targets": targets,
        "recommendation": advice(policy, targets),
        "authorization": {
            "applied": False,
            "required": ["明确选择或保留来源", "核对写者、在途与恢复条件", "确认当前更新计划"],
        },
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        show(report)
    return 0


def describe_source(source):
    if not source:
        return "来源未知"
    identity = "SHA-256" if source["kind"] == "wheel" else "Git 提交"
    return f"{source['url']} · {identity} {source['pin']}"


def show(report):
    running = report["running"]
    print(f"当前程序 {running['version']} · {running['entry']} · {describe_source(running['source'])}")
    installed = report["installed"]
    if item := installed.get("value"):
        print(f"PATH 安装 {item['version']} · {item['entry']} · {describe_source(item['source'])}")
    else:
        print(f"PATH 安装 · {installed.get('reason', '未知')}")
    project = report["project"]
    if (item := project.get("value", {})).get("status") == "managed":
        print(
            f"项目 {item['root']} · 模板 {item['template_version'] or '未知'}"
            f" · 待采用 {len(item['pending_adoption'])} 项"
        )
        if item.get("binding"):
            print(f"  派发绑定 {item['binding']['receipt']}，在途任务沿固定入口")
    else:
        print(f"项目 · {project.get('reason') or '当前目录无项目清单'}")
    preference = report["preference"]
    if (item := preference.get("value", {})).get("channel"):
        value = item.get("ref") or item.get("effective_ref")
        print(f"来源策略 {item['channel']} · {value or describe_source(item.get('source'))}")
    else:
        print(f"来源策略 · {preference.get('reason') or '尚未选择'}")

    upstream = report["upstream"]
    if upstream["origin"] == "github" and upstream["remote_main"]["status"] != "verified":
        print(
            "远端查询未完成。可从可信 Kit 检出核对有日期的历史记录：devkit update --discover --repository /绝对路径/Kit"
        )
    for key, label in (("remote_main", "远端 main"), ("local_head", "本地 HEAD"), ("releases", "GitHub Release")):
        state = upstream[key]
        if state["status"] != "not_requested":
            version = state.get("version", {}).get("value")
            detail = state.get("value", state.get("reason", f"已观察 {len(state.get('items', []))} 条"))
            print(f"{label} · {version or '版本未知'} · {detail}" if "version" in state else f"{label} · {detail}")
    tag_fact = upstream["local_tags" if upstream["origin"] == "local" else "remote_tags"]
    print(f"Git 标签 · {len(tag_fact['value'])} 条" if "value" in tag_fact else f"Git 标签 · {tag_fact['reason']}")

    labels = {"stable": "正式稳定版", "prerelease": "已发布预发行", "candidate": "签收候选"}
    availability = {"verified": "已核对可获取", "stale": "历史观察", "missing": "制品缺失", "unknown": "待核对"}
    compared = {
        "newer": "目标版本更高",
        "older": "目标版本更低",
        "same_source": "同一制品或提交",
        "same_version_source_unknown": "版本相同，来源未知",
        "same_version_different_source": "版本相同，来源不同",
    }
    for name, item in report["targets"].items():
        print(f"{labels[name]} · {item.get('version', '未知')} · {availability.get(item['status'], item['status'])}")
        if item.get("reason"):
            print(f"  {item['reason']}")
        if item["status"] == "verified" and item.get("verified_scope"):
            scope = {"signed_release": "签收发布四件制品", "recorded_release": "历史登记的四件制品"}.get(
                item["verified_scope"], "发布 wheel"
            )
            print(f"  已核验范围 {scope}")
        if item.get("cli_comparison"):
            cli = compared.get(item["cli_comparison"], "未知")
            template = compared.get(item.get("template_comparison"), "未知")
            print(f"  相对当前运行程序 {cli} · 相对项目模板 {template}")
        if acquire := item.get("acquire"):
            sha = item.get("sha256") or item["value"]["sha256"]
            if acquire.get("local_object"):
                print(f"  固定 ZIP 来源 {acquire['local_object']}")
            else:
                print(f"  获取 {acquire['url']}")
            print(f"  {acquire['wheel']} · SHA-256 {sha}")
            if acquire.get("select"):
                print(f"  预览 {acquire['select']}")
        if limits := item.get("limitations"):
            print(f"  限制 {'；'.join(limits) if isinstance(limits, list) else limits}")
    recommendation = report["recommendation"]
    if recommendation.get("reason"):
        print(recommendation["reason"])
    print("更新写入需明确确认，并核对项目写者、在途任务和恢复条件。")
