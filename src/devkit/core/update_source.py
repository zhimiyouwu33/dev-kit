"""Resolve and verify an explicitly selected update source and its immutable target."""

import hashlib
import re
import subprocess
import tempfile
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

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
            with zipfile.ZipFile(self.url) as archive:
                verify_wheel_files(archive, expected, self.commit)

    def spec(self):
        if self.kind == "wheel":
            if digest(Path(self.url)) != self.pin:
                raise ValueError("wheel SHA-256 与固定目标不一致")
            return self.url
        return "git+" + self.url + "@" + self.pin


def verify_wheel_files(archive, expected, commit):
    actual = {}
    algorithm = "sha256" if len(commit) == 64 else "sha1"
    for name in archive.namelist():
        if name.endswith("/") or re.fullmatch(r"devkit-[^/]+\.dist-info/[^/]+", name):
            continue
        if name in actual:
            raise ValueError(f"wheel 包含重复路径：{name}")
        data = archive.read(name)
        header = f"blob {len(data)}\0".encode()
        actual[name] = hashlib.new(algorithm, header + data).hexdigest()
    if not expected or expected != actual:
        raise ValueError("wheel 包文件与声明的 Git 提交不同，请核对构建来源")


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
    if channel in {"stable", "prerelease"} and not any((git_url, commit, sha256)):
        from devkit.core.release_policy import published_source

        return published_source(channel, wheel)[1]
    if any((git_url, commit, wheel, sha256)) or channel != "experimental":
        raise ValueError("该线路不接受手动指定的提交或制品")
    if channel == "experimental":
        ref = experimental_ref
        if not ref or not ref.startswith("refs/heads/"):
            raise ValueError("首次或切换实验线路需用 --experimental-ref 指定 refs/heads/ 下的完整分支名")
        run("git", "check-ref-format", ref)
        rows = run("git", "ls-remote", "--exit-code", OFFICIAL, ref).splitlines()
        matches = [row.split()[0] for row in rows if len(row.split()) == 2 and row.split()[1] == ref]
        if len(matches) != 1:
            raise ValueError("无法确定官方实验提交")
        return Source("git", OFFICIAL, matches[0])


def preference(args, saved, retry):
    fields = (args.git_url, args.commit, args.wheel, args.sha256)
    requested_ref = args.experimental_ref
    local = getattr(args, "repository", None)
    if retry:
        if args.channel or requested_ref or local or any(fields):
            raise ValueError("重试自动沿用日志固定目标，请移除来源选项")
        return retry.data["choice"], Source(**retry.data["target"])
    channel = args.channel or saved.get("channel")
    if not channel:
        raise ValueError("首次请明确选择 --channel stable、prerelease、candidate、fixed 或 experimental")
    if requested_ref and args.channel != "experimental":
        raise ValueError("指定或切换实验线路需要明确提供 --channel experimental")
    if local and channel != "candidate":
        raise ValueError("--repository 仅用于 --discover 或 candidate 来源")
    if channel == "fixed" and not any(fields) and saved.get("channel") == channel:
        return saved, Source(**saved["source"])
    if not args.channel and "url" in saved and saved["url"] != OFFICIAL:
        raise ValueError("保存的官方仓与当前程序不同，请明确核对并选择来源")
    if channel == "candidate":
        if any((args.git_url, args.commit, args.sha256)):
            raise ValueError("candidate 的提交和摘要从签收登记核对，仅允许提供 --wheel")
        from devkit.core.release_policy import candidate_source

        previous = saved if saved.get("channel") == channel else {}
        return candidate_source(args.wheel, local, previous)
    if channel in {"stable", "prerelease"}:
        if any((args.git_url, args.commit, args.sha256)):
            raise ValueError("发布线路的提交和摘要由 Release 与登记核对，仅允许提供 --wheel")
        from devkit.core.release_policy import published_source

        previous = saved if saved.get("channel") == channel else {}
        legacy = channel == "stable" and not args.channel and not args.wheel and not saved.get("source")
        choice, target = published_source(channel, args.wheel, previous, legacy=legacy)
        if legacy:
            print("沿用历史 stable Git 安装策略；选精确制品请提供 --channel stable --wheel")
        return choice, target
    ref = None
    if channel == "experimental":
        if requested_ref:
            ref = requested_ref
        elif saved.get("channel") == channel:
            ref = saved.get("ref") or EXPERIMENTAL
        target = select(channel, *fields, experimental_ref=ref)
        if not requested_ref:
            return saved, target
        return {"channel": channel, "url": OFFICIAL, "ref": ref}, target
    target = select(channel, *fields)
    if channel == "fixed":
        return {"channel": channel, "source": target.record()}, target
    return {"channel": channel, "url": OFFICIAL}, target
