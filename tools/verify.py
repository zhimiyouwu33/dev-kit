"""Run the existing regression suite and demo, retaining raw local output."""

import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from workflowkit.common import kit_identity, utc_now


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    target = args.output.resolve()
    if target.exists() and any(target.iterdir()):
        parser.error("输出目录必须不存在或为空")
    target.mkdir(parents=True, exist_ok=True)
    identity = kit_identity()
    commands = [
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        [sys.executable, "-m", "workflowkit", "demo", "--output", str(target / "demo")],
    ]
    results = []
    for label, command in zip(("tests", "demo"), commands):
        with (target / f"{label}.log").open("wb") as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        results.append({"name": label, "argv": command, "exit_code": result.returncode, "log": f"{label}.log"})
        print(f"{label}: exit {result.returncode}")
        if result.returncode:
            break
    report = {
        "created_at": utc_now(), "python": sys.version,
        "platform": platform.platform(), "kit": identity,
        "git": subprocess.run(["git", "--version"], capture_output=True, text=True, check=True).stdout.strip(),
        "results": results, "kit_unchanged": kit_identity() == identity,
    }
    report["ok"] = len(results) == 2 and all(result["exit_code"] == 0 for result in results) and report["kit_unchanged"]
    (target / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(target / "verification.json")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
