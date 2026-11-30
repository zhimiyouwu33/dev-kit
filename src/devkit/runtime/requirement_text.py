"""Check UTF-8 text at exact anchor boundaries in fixed Git and intake sources."""

import codecs
import subprocess
from contextlib import closing


def git_spans(root, oid, spans):
    # Walk one decompressed blob once. Validate even overlapping anchors at each
    # endpoint; unrelated file sections can contain binary data.
    events = {}
    for start, end in spans:
        events[start] = events.get(start, 0) + 1
        events[end] = events.get(end, 0) - 1
    with subprocess.Popen(["git", "cat-file", "blob", oid], cwd=root, stdout=subprocess.PIPE) as proc:
        with closing(proc.stdout) as stream:
            position = depth = 0
            for boundary, delta in sorted(events.items()):
                decoder = codecs.getincrementaldecoder("utf-8")()
                while position < boundary:
                    data = stream.read(min(boundary - position, 65536))
                    if not data:
                        raise ValueError("固定 Git 文本在原文定位前截断")
                    position += len(data)
                    if depth:
                        text = decoder.decode(data, final=position == boundary)
                        if any(ord(char) < 32 and char not in "\t\r\n" for char in text):
                            raise ValueError("台账定位含二进制内容，请定位可回读的文本")
                depth += delta


def check(root, ctx, spans):
    try:
        from . import intake_context, intake_read
    except ImportError:
        import intake_context
        import intake_read

    private = None
    for (source, member), ranges in spans.items():
        if source not in ctx["receipts"]:
            try:
                git_spans(root, ctx["source_objects"][source][member], ranges)
            except UnicodeDecodeError as exc:
                raise ValueError("Git 原文定位须从 UTF-8 字符边界开始和结束") from exc
            continue
        if private is None:
            private = intake_context.worktree_context(root)
        for start, end in ranges:
            while start < end:
                # A dangling codepoint at the last boundary fails here even when
                # a preceding page could return a shorter, valid prefix.
                page = intake_read.page(private, ctx["receipts"][source], member, start, min(end - start, 16384))
                start = page["end"]
