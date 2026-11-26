"""Repeatable design pilot. External sessions can review and build between stages."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from brownfield_fixture import commit, create, git, put

CORE = "domains/receipts"
PORT = "shells/clients"
NODES = (CORE, PORT)
CONTRACT = "contracts/receipts-submit.md"
ARCH = "docs/architecture/"
OVERVIEW = ARCH + "00-overview.md"
REVIEW = ARCH + "design-review.toml"


class Pilot:
    def __init__(self, work: Path, route: str, command: list[str]):
        self.work, self.route, self.command = work.resolve(), route, command
        self.root = self.work / ("project" if route == "new" else "recovery/project")
        self.source = self.work / "legacy"
        self.core, self.ports = ("receipts", "clients") if route == "new" else ("rates", "labels")
        self.scope = "journey"

    def run(self, *args, expected=0):
        proc = subprocess.run([*self.command, *map(str, args)], cwd=self.work, text=True, capture_output=True)
        if proc.returncode != expected:
            raise AssertionError(f"{args}: expected {expected}, got {proc.returncode}\n{proc.stdout}{proc.stderr}")
        return proc

    def setup(self):
        self.work.mkdir(parents=True)
        if self.route == "new":
            self.run("init", self.root, "--name", "Receipt Pilot")
            put(self.root, f"{self.ports}/probe.py", 'print("receipt ready")\n')
            put(
                self.root,
                "journey/test_probe.py",
                """
import subprocess
import sys

def test_walking_skeleton():
    assert subprocess.check_output([sys.executable, "-m", "clients.probe"]) == b"receipt ready\\n"
""".lstrip(),
            )
        else:
            legacy_head = create(self.source)
            self.run("brownfield", "start", self.source, self.root.parent)
            assert git(self.root, "rev-parse", "HEAD") == legacy_head
        git(self.root, "config", "user.name", "Design Pilot")
        git(self.root, "config", "user.email", "design-pilot@example.invalid")
        git(self.root, "config", "commit.gpgsign", "false")
        if self.route == "existing":
            git(self.root, "merge", "--no-ff", "--no-edit", "origin/approved-export")
            assert git(self.root, "show", "HEAD:labels/receipt.py") != git(
                self.root, "show", "origin/unapproved-export:labels/receipt.py"
            )
            self.run("adopt", self.root, "--name", "Receipt Pilot")
            pending = json.loads((self.root / ".devkit/manifest.json").read_text())["pending"]
            assert set(pending) == {"AGENTS.md", ".gitignore"}
            for rel in pending:
                current = (self.root / rel).read_text()
                suggested = (self.root / ".devkit/proposed" / rel).read_text()
                put(self.root, rel, suggested + "\n" + current)
                self.run("adopt", "--root", self.root, "--done", rel)
        commit(self.root, "chore: establish pilot inputs")

    def draft(self):
        r, core, clients = self.root, self.core, self.ports
        put(
            r,
            OVERVIEW,
            f"""# 运费回执设计
CLI、HTTP 协议适配和 Agent 工具转交同一个权威提交入口，数据库统一记录。
读 [目标目录](layout.toml)、[模块图](../diagrams/context.mmd) 和 [流程图](../diagrams/receipt.mmd)。
现有旅程位于 `{self.scope}/`，最终用例验证成功、拒绝、重复提交和同键冲突。
""",
        )
        put(
            r,
            ARCH + "policy.md",
            """# 运行约束
调用方提供经过认证的角色；试点使用显式角色代替外部身份服务。只允许操作员写入。
SQLite 同一事务检查请求标识并落一条回执，同键不同金额返回冲突。
共享说明、契约和旅程由总包负责。两个区域按公共契约独立派发，联合候选全量测试。
""",
        )
        context = "flowchart LR\n CLI --> Submit\n HTTP --> Submit\n Agent --> Submit\n Submit --> SQLite\n"
        put(r, "docs/diagrams/context.mmd", context)
        put(
            r,
            "docs/diagrams/receipt.mmd",
            """sequenceDiagram
    participant C as Caller
    participant S as Submit
    participant D as SQLite
    C->>S: request ID, amount, role
    S->>D: check and record once
    D-->>C: outcome via Submit
""",
        )
        put(
            r,
            ARCH + "tree.md",
            f"""# 拆分树

- 状态：已确认

| 节点 | 类型 | 职责 | 依赖契约 | 分支 |
|---|---|---|---|---|
| {CORE} | 领域 | 权威回执 | | integ/domains-receipts |
| {PORT} | 外壳 | 输入与结果转换 | {CORE} ^1.0 | integ/shells-clients |
""",
        )
        put(r, ARCH + "ownership.toml", f'[nodes."{CORE}"]\npaths=["{core}"]\n[nodes."{PORT}"]\npaths=["{clients}"]\n')
        layout = f'''route = "{self.route}"
author = "design-pilot-author"
targets = ["{core}/record.py", "{clients}/client.py", "{clients}/tests"]
shared = ["docs", "contracts", "journey"]
boundary_exemption = "用 CLI、WSGI 和 Agent 工具验证公共合同；试点未配置静态源码边界检查。"
scope = "{self.scope}"
architecture = "docs/diagrams/context.mmd"
flow = "docs/diagrams/receipt.mmd"
policy = "{ARCH}policy.md"
'''
        extra = []
        if self.route == "existing":
            layout += f'as_is = "{ARCH}as-is.md"\nmigration = "{ARCH}migration.md"\n'
            put(r, ARCH + "as-is.md", "# 已验证现状\n旧入口 parcel.py 生成 fee 文本。PDF 和未批准别名仅为候选。\n")
            put(r, ARCH + "migration.md", "# 渐进迁移\n保留已批准的 D3 别名、旧入口和既有目录，在原处扩展。\n")
            extra = [ARCH + name for name in ("as-is.md", "migration.md")]
        put(r, ARCH + "layout.toml", layout)
        put(
            r,
            CONTRACT,
            f"""# 权威回执提交

- 版本：1.0.0
- 提供方：{CORE}

`{core}.record.submit(db, request_id, amount, role)` 原子保存，返回 (status, {{"result": str}})。
200 accepted 或 replay，400 invalid，403 forbidden，409 conflict。已拒绝请求不能改变记录。
""",
        )
        for node in NODES:
            n = r / "modules" / node
            shutil.copytree(r / "modules/_node-template", n)
            deps = "\n## 依赖\n- 契约 receipts-submit ^1.0\n" if node == PORT else ""
            goal = "事务内保存回执并区分重放和冲突" if node == CORE else "三个公共入口经由同一权威提交函数"
            put(n, "spec/SPEC.md", f"# 节点规格\n\n- 状态：已确认\n\n验收：{goal}。\n" + deps)
        idx = r / "docs/INDEX.md"
        rows = [ARCH + n for n in ("layout.toml", "ownership.toml", "policy.md")]
        rows.extend(["docs/diagrams/receipt.mmd", *extra])
        index = idx.read_text()
        additions = "".join(f"| {path} | 设计输入 | 设计审核时 | 有效 | 2026-11-26 |\n" for path in rows)
        put(r, "docs/INDEX.md", index.replace("## 节点索引", additions + "\n## 节点索引"))
        self.run("tree", "--root", r)
        commit(r, "docs: prepare pilot design")

    def inspect(self):
        proc = self.run("design", "inspect", "--root", self.root)
        return next(json.loads(s) for s in proc.stdout.splitlines() if s.startswith("{"))

    def synthetic_review(self):
        fingerprint = self.inspect()["fingerprint"]
        put(
            self.root,
            REVIEW,
            f'''reviewer = "synthetic-fixture-reviewer"
fingerprint = "{fingerprint}"
specification = "pass"
engineering = "pass"
evidence = ["Synthetic regression decision; no independent review represented."]
evidence_files = ["{OVERVIEW}"]
''',
        )
        self.register_review()

    def register_review(self):
        idx = self.root / "docs/INDEX.md"
        text = idx.read_text()
        if REVIEW not in text:
            row = f"| {REVIEW} | 固定设计审核 | 批准前 | 有效 | 2026-11-26 |\n\n"
            put(self.root, "docs/INDEX.md", text.replace("## 节点索引", row + "## 节点索引"))
        commit(self.root, "docs: record fixed review")

    def approve(self, decision):
        self.run("design", "approve", "--root", self.root, "--decision", decision)
        self.run("design", "verify", "--root", self.root)

    def worktree(self, node):
        return self.root.parent / (self.root.name + "-wt") / node.replace("/", "-")

    def dispatch(self):
        for node in NODES:
            self.run("spawn", node, "--root", self.root)

    def candidate(self, destination="candidate", *, expected=0, select=None):
        root = self.root
        revisions = select or [git(self.worktree(node), "rev-parse", "HEAD") for node in NODES]
        selects = [value for pair in zip(NODES, revisions, strict=True) for value in ("--select", "=".join(pair))]
        self.run(
            "brownfield",
            "candidate",
            self.work / destination,
            "--root",
            root,
            "--base",
            git(root, "rev-parse", "HEAD"),
            *selects,
            expected=expected,
        )
        return self.work / destination


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("route", choices=("new", "existing"))
    parser.add_argument("stage", choices=("prepare", "inspect", "record-review", "dispatch", "candidate"))
    parser.add_argument("--devkit", type=Path, help="installed devkit executable")
    parser.add_argument("--decision", help="owner approval evidence for dispatch")
    args = parser.parse_args()
    command = [str(args.devkit.resolve())] if args.devkit else [sys.executable, "-B", "-m", "devkit"]
    p = Pilot(args.workspace, args.route, command)
    if args.stage == "prepare":
        p.setup()
        p.draft()
    elif args.stage == "record-review":
        p.register_review()
    elif args.stage == "dispatch":
        if not args.decision:
            parser.error("dispatch requires --decision")
        p.approve(args.decision)
        p.dispatch()
    elif args.stage == "candidate":
        print(p.candidate())
    print(p.inspect())


if __name__ == "__main__":
    cli()
