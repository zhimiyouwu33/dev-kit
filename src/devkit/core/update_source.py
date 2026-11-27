"""Resolve and verify an explicitly selected update source and its immutable target."""

import hashlib
import json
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


def preference(args, saved, retry):
    fields = (args.git_url, args.commit, args.wheel, args.sha256)
    requested_ref = args.experimental_ref
    if retry:
        if args.channel or requested_ref or any(fields):
            raise ValueError("重试自动沿用日志固定目标，请移除来源选项")
        return retry.data["choice"], Source(**retry.data["target"])
    channel = args.channel or saved.get("channel")
    if not channel:
        raise ValueError("首次请明确选择 --channel stable、experimental 或 fixed")
    if requested_ref and args.channel != "experimental":
        raise ValueError("指定或切换实验线路需要明确提供 --channel experimental")
    if channel == "fixed" and not any(fields) and saved.get("channel") == channel:
        return saved, Source(**saved["source"])
    if not args.channel and "url" in saved and saved["url"] != OFFICIAL:
        raise ValueError("保存的官方仓与当前程序不同，请明确核对并选择来源")
    ref = None
    if channel == "experimental":
        ref = requested_ref or (saved.get("ref") if saved.get("channel") == channel else None) or EXPERIMENTAL
    target = select(channel, *fields, experimental_ref=ref)
    choice = {"channel": channel}
    if channel != "fixed":
        choice["url"] = OFFICIAL
    if channel == "experimental":
        choice["ref"] = ref
    if channel == "fixed":
        choice["source"] = target.record()
    return choice, target
