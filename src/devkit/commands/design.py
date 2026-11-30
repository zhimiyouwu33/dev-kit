"""施工前检查设计包、登记独立审核与负责人决定、验证可运行基线。"""

import json
import sys
from pathlib import Path

from devkit.core import brownfield, skeleton
from devkit.core.project import find_root
from devkit.runtime import brownfield_gate, contracts_check, design_gate, design_readiness, tree_to_mermaid
from devkit.runtime.design_inputs import git


def register(subparsers):
    parser = subparsers.add_parser("design", help="检查设计、登记批准、验证施工基线和对账")
    actions = parser.add_subparsers(dest="action", required=True)
    status = actions.add_parser("readiness", help="查看当前方案阶段、独审、授权与紧接一步")
    status.add_argument("--root", type=Path)
    status.add_argument("--area", help="查看 S4 单个区域")
    blueprint = actions.add_parser("blueprint", help="从固定提交生成持续架构蓝图")
    blueprint.add_argument("--root", type=Path)
    blueprint.add_argument("--revision", default="HEAD", help="要查看的 Git 提交")
    blueprint.add_argument("--area", help="从获准的完整设计取单个区域 JSON 交接包")
    blueprint.add_argument("--since", help="比较先前提交，指出变化与涉及区域")
    blueprint.add_argument("--out", type=Path, help="导出离线 HTML 与 JSON 到新目录或空目录")
    blueprint.add_argument(
        "--include-doc", action="append", default=[], metavar="PATH", help="嵌入已确认可共享的设计正文"
    )
    blueprint.add_argument("--check", action="store_true", help="只读核对已有导出与固定依据")
    for name in ("inspect", "approve", "verify", "reconcile", "advance"):
        sub = actions.add_parser(name)
        sub.add_argument("--root", type=Path)
        if name == "advance":
            sub.add_argument("node")
        if name == "approve":
            sub.add_argument("--decision", required=True, help="负责人的明确批准依据")
    parser.set_defaults(func=run)


def run(args):
    root = (args.root or find_root()).resolve()
    try:
        if args.action == "blueprint":
            from devkit.core import blueprint, blueprint_html

            revision = brownfield.pin(root, args.revision)
            if args.area:
                from devkit.core.design_handoff import area_packet

                if args.since or args.out or args.check or args.include_doc:
                    raise ValueError("--area 单独输出一个固定版本的小包；全局对比和离线导出使用原命令")
                print(blueprint_html.serialize(area_packet(root, revision, args.area)), end="")
                return 0
            since = brownfield.pin(root, args.since) if args.since else None
            view = blueprint.build(root, revision, since, args.include_doc)
            if args.out:
                blueprint_html.export(view, args.out.absolute(), args.check)
                print(f"持续架构蓝图 {revision}：{args.out / 'index.html'}")
            elif args.check:
                raise ValueError("核对离线蓝图需要指定 --out")
            else:
                print(blueprint_html.serialize(view), end="")
            return 0
        revision = brownfield.pin(root, "HEAD")
        if args.action == "readiness":
            state = design_readiness.assess(root, revision, args.area)
            changed = git(root, "--no-optional-locks", "status", "--porcelain", "--", design_readiness.BASE)
            state["working_records_changed"] = bool(changed)
            state["basis_note"] = "按上述固定 Git 提交核对。"
            if changed:
                state["basis_note"] += "阶段记录目录另有未提交变更，本次判定未采用；请先核对差异。"
            if changed and state["stage"] == "S0" and state["status"] in {"not-enabled", "needs-material"}:
                path = root / design_readiness.START
                if path.is_file() and not path.is_symlink():
                    state.update(
                        status="uncommitted",
                        actor="获准登记本次资料的项目写者",
                        record=design_readiness.START,
                        next=(
                            "S0 草案尚未提交。若本轮已授权登记，核对真实来源及本次 inputs、摘要和索引，"
                            "仅提交本次相关路径，保留其他在途改动。再运行 devkit design readiness："
                            "修正实际缺项并回读到 S0 needs-review，交独立审核人。仅咨询时保留草案。"
                        ),
                    )
            print(json.dumps(state, ensure_ascii=False, indent=2))
            return int(state["status"] in {"revise", "insufficient", "blocked", "awaiting-user"})
        brownfield.require_clean(root, revision)
        if args.action == "advance":
            from devkit.core.brownfield_candidate import advance

            if design_readiness.require(root, revision, args.node):
                design_gate.require(root, revision, area=args.node)
            advance(root, args.node)
        elif args.action == "reconcile":
            design_gate.reconcile(root, revision)
        elif args.action == "verify":
            plan, approval = design_gate.require(root, revision)
            path = design_gate.ready_path(root, revision)
            path.unlink(missing_ok=True)
            if approval["baseline"] is not None:
                brownfield.verify(root)
            else:
                design_gate.check_journeys(root, plan)
            design_gate.local_checks(root, plan)
            if plan["route"] == "new" and skeleton.check(root):
                raise ValueError("新项目的 walking skeleton 尚未通过")
            brownfield.require_clean(root, revision)
            if design_gate.require(root, revision)[1] != approval:
                raise ValueError("测试期间审批已变化")
            brownfield_gate.save(path, design_gate.proof(root, revision, approval, plan))
            if approved := plan["_readiness_areas"]:
                print("本次验证适用的 S4 区域：" + "、".join(sorted(approved)))
        else:
            plan, inputs, fingerprint = design_gate.snapshot(root, revision)
            if tree_to_mermaid.main(["--root", str(root), "--check"]) or contracts_check.main(["--root", str(root)]):
                raise ValueError("设计依赖或公共契约检查失败")
            if args.action == "inspect":
                print(
                    json.dumps(
                        {
                            "revision": revision,
                            "fingerprint": fingerprint,
                            "inputs": inputs,
                            **({"readiness_areas": plan["_readiness_areas"]} if plan["_readiness_areas"] else {}),
                        },
                        ensure_ascii=False,
                        sort_keys=True,
                    )
                )
            else:
                review = design_gate.review(root, revision, plan, fingerprint)
                if not args.decision.strip():
                    raise ValueError("需要明确的负责人决定")
                baseline = None
                if design_gate.ownership.load(root, revision) is not None:
                    brownfield.approve(root, design_gate.OVERVIEW, plan["scope"], args.decision)
                    baseline = json.loads((brownfield_gate.store(root) / "approval.json").read_text())
                brownfield.require_clean(root, revision)
                brownfield_gate.save(
                    design_gate.storage(root),
                    dict(
                        revision=revision,
                        fingerprint=fingerprint,
                        review=review,
                        decision=args.decision,
                        baseline=baseline,
                        **({"readiness_areas": plan["_readiness_areas"]} if plan["_readiness_areas"] else {}),
                    ),
                )
        print(f"设计 {args.action} 通过 {revision}")
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"设计受阻：{exc}", file=sys.stderr)
        return 1
