"""可重复的旧项目。产品通过旧入口保存运费回执，设计历史故意包含冲突。"""

import subprocess
from pathlib import Path


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def put(root, name, text):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def commit(root, message):
    git(root, "add", ".")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def create(root: Path):
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.name", "Fixture Maintainer")
    git(root, "config", "user.email", "fixture@example.invalid")
    put(root, "AGENTS.md", "# 旧项目\n保留公开入口 parcel.py。\n")
    put(root, ".gitignore", "__pycache__/\n.pytest_cache/\n*.pyc\n")
    put(
        root,
        "rates/price.py",
        'def price(weight):\n    if weight <= 0:\n        raise ValueError("weight")\n    return weight * 3\n',
    )
    put(root, "labels/receipt.py", 'def label(amount):\n    return f"fee={amount}"\n')
    put(
        root,
        "parcel.py",
        """import sys
from pathlib import Path
from rates.price import price
from labels.receipt import label

if __name__ == "__main__":
    try:
        value = price(int(sys.argv[1]))
    except ValueError:
        print("invalid weight", file=sys.stderr)
        sys.exit(2)
    Path(sys.argv[2]).write_text(label(value))
""",
    )
    put(
        root,
        "journey/test_parcel.py",
        """import subprocess
import sys
from pathlib import Path

def test_receipt(tmp_path):
    out = tmp_path / "receipt"
    entry = Path(__file__).resolve().parents[1] / "parcel.py"
    subprocess.run([sys.executable, entry, "2", out], check=True)
    assert out.read_text() == "fee=6"
    assert subprocess.run([sys.executable, entry, "-1", out]).returncode == 2
    assert out.read_text() == "fee=6"
""",
    )
    put(root, "history/product.md", "批准记录 D1：整数重量按三倍计费，兼容 fee 文本回执。\n")
    put(root, "history/prototype.md", "候选 D2：所有发货均有 PDF 回执；本文宣称已上线，待查证。\n")
    base = commit(root, "feat: retain legacy parcel entry")
    git(root, "switch", "-qc", "spare-capacity")
    put(root, "rates/limits.py", "MAX_WEIGHT = 100\n")
    tip = commit(root, "feat: preserve optional limit constant")
    git(root, "switch", "-qc", "duplicate-limit", base)
    git(root, "cherry-pick", "--no-commit", tip)
    commit(root, "feat: alternate import of same limit")
    git(root, "switch", "-qc", "approved-export", base)
    put(root, "history/export.md", "批准记录 D3：支持 receipt_text 作为标签函数别名，保留原接口。\n")
    put(root, "labels/receipt.py", (root / "labels/receipt.py").read_text() + "\nreceipt_text = label\n")
    commit(root, "feat: implement approved receipt alias")
    git(root, "switch", "-qc", "unapproved-export", base)
    put(root, "labels/receipt.py", (root / "labels/receipt.py").read_text() + "\nreceipt_text = str\n")
    commit(root, "feat: alternate receipt alias")
    git(root, "switch", "-q", "main")
    put(root, "AGENTS.md", (root / "AGENTS.md").read_text() + "本机待定规则。\n")
    put(root, "field-notes.txt", "尚待负责人确认的计费上限。\n")
    return base
