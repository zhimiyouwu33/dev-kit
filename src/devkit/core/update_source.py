"""Resolve the selected source once and verify the actual uv tool, interpreter and payload."""

import base64
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from dataclasses import asdict, dataclass
from email.parser import Parser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

OFFICIAL = "https://github.com/zhimiyouwu33/workflow-kit.git"
EXPERIMENTAL = "refs/heads/feat/wk-design-01"
COMMIT = r"(?:[a-f0-9]{40}|[a-f0-9]{64})"


def run(*argv, env=None, cwd=None):
    result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(
            f"{Path(argv[0]).name} 退出 {result.returncode}：{result.stderr.strip() or result.stdout.strip()}"
        )
    return result.stdout.strip()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def repository(url):
    parts = urlsplit(url)
    if parts.scheme not in {"file", "https"} or parts.query or parts.fragment or parts.username or parts.password:
        raise ValueError("Git 来源须为无内嵌凭证的 HTTPS URL 或绝对 file URI")
    if parts.scheme == "file":
        if parts.netloc or not Path(unquote(parts.path)).is_absolute():
            raise ValueError("本地 Git 仓需要绝对路径")
    elif not parts.hostname:
        raise ValueError("Git 来源缺少主机")
    return url


@dataclass(frozen=True)
class Source:
    kind: str
    url: str
    pin: str
    git_url: str | None = None
    commit: str | None = None

    def __post_init__(self):
        if self.git_url or self.commit:
            if self.kind != "wheel" or not self.git_url or not re.fullmatch(COMMIT, self.commit or ""):
                raise ValueError("wheel 来源映射需要 Git 仓和完整提交")
            repository(self.git_url)
        if self.kind == "git" and re.fullmatch(COMMIT, self.pin):
            repository(self.url)
        elif self.kind == "wheel" and re.fullmatch("[a-f0-9]{64}", self.pin) and Path(self.url).is_absolute():
            if Path(self.url).suffix != ".whl":
                raise ValueError("制品须为 wheel")
        else:
            raise ValueError("来源需要完整的 Git 提交或 wheel SHA-256")

    def record(self):
        return {k: v for k, v in asdict(self).items() if v is not None}

    def matches_install(self, installed):
        return (self.kind, self.url, self.pin) == (installed.kind, installed.url, installed.pin)

    def verify_build(self):
        if self.kind != "wheel" or not self.commit:
            return
        self.spec()
        with tempfile.TemporaryDirectory(prefix="devkit-wheel-source-") as tmp:
            remote = urlsplit(self.git_url)
            repo = Path(unquote(remote.path)) if remote.scheme == "file" else Path(tmp)
            if remote.scheme != "file":
                run("git", "init", "--bare", str(repo))
                run("git", "-C", str(repo), "fetch", "--depth=1", self.git_url, self.commit)
            if run("git", "-C", str(repo), "rev-parse", "--verify", self.commit + "^{commit}") != self.commit:
                raise ValueError("wheel 的构建提交无法核对")
            tree = run("git", "-C", str(repo), "ls-tree", "-rz", self.commit, "--", "src/devkit")
            expected = {}
            for entry in tree.strip("\0").split("\0"):
                if not entry:
                    continue
                metadata, name = entry.split("\t", 1)
                mode, kind, blob = metadata.split()
                if "__pycache__" in Path(name).parts or name.endswith(".pyc"):
                    continue
                if kind != "blob" or mode not in {"100644", "100755"}:
                    raise ValueError(f"wheel 源码树入口无效：{name}")
                expected[name.removeprefix("src/")] = blob
            actual = {}
            with zipfile.ZipFile(self.url) as archive:
                for name in archive.namelist():
                    if name.endswith("/") or re.fullmatch(r"devkit-[^/]+\.dist-info/[^/]+", name):
                        continue
                    data = archive.read(name)
                    header = f"blob {len(data)}\0".encode()
                    algorithm = "sha256" if len(self.commit) == 64 else "sha1"
                    actual[name] = hashlib.new(algorithm, header + data).hexdigest()
            if not expected or expected != actual:
                raise ValueError("wheel 包文件与声明的 Git 提交不同，请核对构建来源")

    def spec(self):
        if self.kind == "wheel":
            if digest(Path(self.url)) != self.pin:
                raise ValueError("wheel SHA-256 与固定目标不一致")
            return self.url
        return "git+" + self.url + "@" + self.pin


def select(channel, git_url=None, commit=None, wheel=None, sha256=None, experimental_ref=None):
    if experimental_ref and channel != "experimental":
        raise ValueError("指定实验分支需要 --channel experimental")
    if channel == "fixed":
        if wheel and sha256 and (not git_url or commit):
            target = Source(
                "wheel",
                str(Path(wheel).expanduser().resolve()),
                sha256,
                (git_url or OFFICIAL) if commit else None,
                commit,
            )
        elif commit and not (wheel or sha256):
            target = Source("git", git_url or OFFICIAL, commit)
        else:
            raise ValueError("固定来源需要 --commit [--git-url] 或 --wheel 与 --sha256")
        target.spec()
        return target
    if any((git_url, commit, wheel, sha256)) or channel not in {"stable", "experimental"}:
        raise ValueError("仅 fixed 来源允许指定提交或制品")
    if channel == "experimental":
        ref = experimental_ref or EXPERIMENTAL
        if not ref.startswith("refs/heads/"):
            raise ValueError("实验线路需为 refs/heads/ 下的完整分支名")
        run("git", "check-ref-format", ref)
        rows = run("git", "ls-remote", "--exit-code", OFFICIAL, ref).splitlines()
        matches = [row.split()[0] for row in rows if row.split()[1] == ref]
        if len(matches) != 1:
            raise ValueError("无法确定官方实验提交")
        return Source("git", OFFICIAL, matches[0])
    release = json.loads(
        run(
            "gh",
            "release",
            "view",
            "--repo",
            "github.com/zhimiyouwu33/workflow-kit",
            "--json",
            "tagName,isDraft,isPrerelease,publishedAt",
        )
    )
    name = release.get("tagName", "")
    if (
        not re.fullmatch(r"v\d+\.\d+\.\d+", name)
        or not release.get("publishedAt")
        or release.get("isDraft") is not False
        or release.get("isPrerelease") is not False
    ):
        raise ValueError("官方发布页没有标记为已发布的最新稳定版")
    tag = "refs/tags/" + name
    tags = dict(
        reversed(line.split())
        for line in run("git", "ls-remote", "--exit-code", "--tags", OFFICIAL, tag, tag + "^{}").splitlines()
    )
    if tag not in tags:
        raise ValueError("官方正式发布缺少对应 Git 标签")
    return Source("git", OFFICIAL, tags.get(tag + "^{}", tags[tag]))


def wheel_identity(path, site):
    """uv archive_info may have no hashes. Compare every packaged file to the original wheel."""
    with zipfile.ZipFile(path) as archive:
        names = [n for n in archive.namelist() if not n.endswith("/")]
        metadata = [n for n in names if re.fullmatch(r"devkit-[^/]+\.dist-info/METADATA", n)]
        if len(metadata) != 1 or Parser().parsestr(archive.read(metadata[0]).decode())["Name"] != "devkit":
            raise ValueError("wheel 不属于 devkit")
        for name in names:
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("wheel 路径无效")
            if name.endswith(".dist-info/RECORD"):
                continue
            if (site / name).read_bytes() != archive.read(name):
                raise ValueError(f"wheel 与实际安装内容不同：{name}")
    return Source("wheel", str(path), digest(path))


@dataclass(frozen=True)
class Installed:
    entry: str
    version: str
    python: str
    source: Source
    payload: str

    def record(self):
        return asdict(self)


def installed(env=None):
    env = dict(os.environ if env is None else env)
    entry = shutil.which("devkit", path=env.get("PATH"))
    if not entry:
        raise ValueError("PATH 中找不到 devkit，请先核对 uv tool dir --bin")
    tool = Path(run("uv", "tool", "dir", env=env)) / "devkit"
    scripts = Path(run("uv", "tool", "dir", "--bin", env=env))
    wanted = scripts / "devkit"
    if Path(entry).absolute() != wanted or wanted.resolve() != (tool / "bin/devkit").resolve():
        raise ValueError(f"PATH 入口 {entry} 与 uv 管理的 {wanted} 不符，请处理遮蔽后重试")
    receipt = tomllib.loads((tool / "uv-receipt.toml").read_text())["tool"]
    if (
        not any(e["name"] == "devkit" and e["install-path"] == str(wanted) for e in receipt["entrypoints"])
        or len(receipt["requirements"]) != 1
        or receipt["requirements"][0]["name"] != "devkit"
    ):
        raise ValueError("uv 安装记录或附加工具与普通 devkit 工具环境不一致")
    py = tool / "bin/python"
    probe = "import importlib.metadata as m; d=m.distribution('devkit'); print(d.version); print(d.locate_file(''))"
    version, site = run(str(py), "-IB", "-c", probe, env=env).splitlines()
    site = Path(site)
    if not site.resolve().is_relative_to(tool.resolve()):
        raise ValueError("devkit 安装路径不属于 uv 工具环境")
    (info,) = site.glob("devkit-*.dist-info")
    direct = json.loads((info / "direct_url.json").read_text())
    url = direct["url"]
    requirement = receipt["requirements"][0]
    if direct.get("vcs_info", {}).get("vcs") == "git":
        source = Source("git", url, direct["vcs_info"]["commit_id"])
        req = urlsplit(requirement.get("git", ""))
        args = parse_qs(req.query)
        requested = direct["vcs_info"].get("requested_revision")
        recorded = next((values[0] for key, values in args.items() if key in {"rev", "tag", "branch"}), None)
        if req._replace(query="", fragment="").geturl() != url or (recorded and requested and recorded != requested):
            raise ValueError("uv Git 来源与安装元数据不一致")
    elif "archive_info" in direct and urlsplit(url).scheme == "file" and not urlsplit(url).netloc:
        path = Path(unquote(urlsplit(url).path))
        if requirement.get("path") != str(path):
            raise ValueError("uv wheel 位置与安装元数据不一致")
        source = wheel_identity(path, site)
    else:
        raise ValueError("旧安装的来源未知。请核对原始 Git 提交或校验后的原始 wheel，再通过 uv 恢复来源")
    files = {}
    with (info / "RECORD").open(newline="") as stream:
        for name, checksum, _ in csv.reader(stream):
            if name.startswith("devkit/") or name.startswith("../../../bin/devkit"):
                if not checksum:
                    continue
                actual = digest(site / name)
                encoded = base64.urlsafe_b64encode(bytes.fromhex(actual)).decode().rstrip("=")
                if checksum != "sha256=" + encoded:
                    raise ValueError(f"已装文件与安装记录不同：{name}")
                if name.startswith("devkit/"):
                    files[name] = actual
    actual_names = {
        p.relative_to(site).as_posix()
        for p in (site / "devkit").rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }
    if not files or set(files) != actual_names:
        raise ValueError("实际 devkit 目录与安装记录不一致，请检查额外或缺失的文件")
    if run(entry, "--version", env={**env, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": ""}) != f"devkit {version}":
        raise ValueError("PATH 新进程版本与 uv 工具元数据不一致")
    return Installed(
        str(wanted), version, str(py), source, hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    )


def install(target, env, python=None):
    args = ["uv", "tool", "install", "--reinstall", "--python", python or sys.executable, target.spec()]
    run(*args, env=env)
    identity = installed(env)
    if not target.matches_install(identity.source):
        raise ValueError("重新解析 PATH 后，实际安装来源与固定目标不符")
    return identity


def recovery_slot(data):
    """A broken launcher can only be repaired in the same recorded uv slot with matching ownership."""
    old = data["old"]
    tools = Path(run("uv", "tool", "dir"))
    bin_dir = Path(run("uv", "tool", "dir", "--bin"))
    entry = bin_dir / "devkit"
    tool = tools / "devkit"
    binary = tool / "bin/devkit"
    found = shutil.which("devkit")
    if (
        Path(old["entry"]) != entry
        or Path(old["python"]).parent.parent != tool
        or str(entry.parent) not in os.environ.get("PATH", "").split(os.pathsep)
        or (found and Path(found).absolute() != entry)
        or (os.path.lexists(entry) and entry.resolve() != binary.resolve())
        or tool.is_symlink()
        or (tool / "bin").is_symlink()
    ):
        raise ValueError("恢复日志与当前 uv/PATH 入口不一致，请先排除遮蔽")
    if not any(s["stage"] == "安装CLI" for s in data["stages"]):
        raise ValueError("日志没有本次 CLI 安装写入记录")
    sources = [Source(**old["source"]), Source(**data["target"])]
    q = tool / "uv-receipt.toml"
    if q.is_file():
        record = tomllib.loads(q.read_text())["tool"]
        if not any(e.get("name") == "devkit" and e.get("install-path") == str(entry) for e in record["entrypoints"]):
            raise ValueError("恢复位置已非原 uv 安装")
        requirements = record["requirements"]
        if len(requirements) != 1 or requirements[0].get("name") != "devkit":
            raise ValueError("恢复位置存在其他工具或依赖")
        req = requirements[0]
        git_req = req.get("git", "")
        known = any(
            (s.kind == "wheel" and req.get("path") == s.url)
            or (
                s.kind == "git"
                and git_req.split("?")[0] == s.url
                and s.pin in parse_qs(urlsplit(git_req).query).get("rev", [])
            )
            for s in sources
        )
        if not known:
            raise ValueError("当前 uv 来源不在本次恢复日志内，请保留其他安装")
    elif tool.exists():
        inode = [tool.stat().st_dev, tool.stat().st_ino]
        if not any(s.get("slot") == inode for s in data["stages"]):
            raise ValueError("缺少可核实的旧工具目录身份，请先恢复 uv 安装记录")
    return tools


def retained(path, current):
    """Verify an independently invocable old installation before replacing the shared PATH entry."""
    path = Path(path)
    if not path.is_absolute() or path.name != "devkit" or path.resolve() == Path(current.entry).resolve():
        raise ValueError("--old-cli 需要独立 uv 安装的绝对 devkit 入口")
    binary = path.resolve()
    if binary.parent.name != "bin" or binary.parent.parent.name != "devkit":
        raise ValueError("保留入口并非独立的 uv devkit 工具")
    receipt = tomllib.loads((binary.parent.parent / "uv-receipt.toml").read_text())["tool"]
    launchers = [Path(e["install-path"]) for e in receipt["entrypoints"] if e.get("name") == "devkit"]
    if len(launchers) != 1 or launchers[0].resolve() != binary or path not in {launchers[0], binary}:
        raise ValueError("旧程序终点与 uv 的外部启动入口不一致")
    path = launchers[0]
    env = {
        **os.environ,
        "UV_TOOL_DIR": str(binary.parent.parent.parent),
        "UV_TOOL_BIN_DIR": str(path.parent),
        "PATH": str(path.parent) + os.pathsep + os.environ["PATH"],
    }
    old = installed(env)
    same = old.source == current.source or (
        old.source.kind == current.source.kind == "wheel" and old.source.pin == current.source.pin
    )
    if not same or old.payload != current.payload or old.version != current.version:
        raise ValueError("独立入口与在途任务的原程序内容或来源不同")
    return old


def staging_env(folder):
    return {
        **os.environ,
        "UV_TOOL_DIR": str(folder / "tools"),
        "UV_TOOL_BIN_DIR": str(folder / "bin"),
        "UV_CACHE_DIR": str(folder / "cache"),
        "PATH": str(folder / "bin") + os.pathsep + os.environ["PATH"],
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": "",
    }
