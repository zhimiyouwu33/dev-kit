"""Return a bounded manifest page or UTF-8 excerpt from one immutable receipt."""

import codecs
import hashlib
import os
import stat

try:
    from .intake_records import scope_path, source_record, token
except ImportError:
    from intake_records import scope_path, source_record, token


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns, info.st_mtime_ns]


def verified_stamp(stream, entry):
    before = os.fstat(stream.fileno())
    if not stat.S_ISREG(before.st_mode) or before.st_size != entry["size"]:
        raise ValueError("归档成员类型或长度变化，请执行 intake verify")
    if hashlib.file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
        raise ValueError("归档成员摘要不符，请核对原件")
    if stamp(os.fstat(stream.fileno())) != stamp(before):
        raise ValueError("归档成员在核验期间变化")
    return stamp(before)


def page(ctx, ident, member, offset, limit):
    maximum = 16384 if member is not None else 64
    limit = limit if limit is not None else (4096 if member is not None else 20)
    if not (0 < limit <= maximum) or offset < 0:
        raise ValueError(f"offset 须非负；limit 须为 1 至 {maximum}")
    row = source_record(ctx, ident)
    records = row["members"]
    if member is None:
        if offset > len(records):
            raise ValueError("成员游标超出清单")
        end = min(offset + limit, len(records))
        unread = {item["path"]: item["reason"] for item in row["analysis"]["unread"]}
        return {
            "source": ident,
            "total": len(records),
            "offset": offset,
            "members": [{**item, "analysis_unread": unread.get(item["path"])} for item in records[offset:end]],
            "next_offset": end if end < len(records) else None,
        }
    entry = next((item for item in records if item["path"] == member and item["kind"] == "file"), None)
    if entry is None:
        raise ValueError("来源中没有这个普通文件成员")
    size = entry["size"]
    if offset > size:
        raise ValueError("字节游标超出成员")
    path = scope_path(ctx, "blobs", token(entry["sha256"]))
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != size:
            raise ValueError("归档成员类型或长度变化，请执行 intake verify")
        # New receipts pin metadata after verifying the archived inode. Legacy receipts and
        # changes of file identity take the full digest path; reading a page writes no state.
        if stamp(info) != row.get("verified_members", {}).get(entry["sha256"]):
            verified_stamp(stream, entry)
        stream.seek(offset)
        # The returned cursor always points to the start of a UTF-8 character.
        data = stream.read(min(size - offset, limit))
        decoder = codecs.getincrementaldecoder("utf-8")()
        try:
            text = decoder.decode(data, final=offset + len(data) == size)
        except UnicodeDecodeError as exc:
            raise ValueError("该区间不能按 UTF-8 读取，请核对游标或登记未读原因") from exc
        end = offset + len(data) - len(decoder.getstate()[0])
        if end == offset and offset < size:
            raise ValueError("本页不足一个完整字符，请增加 limit（至少 4 可读 UTF-8）")
        if any(ord(char) < 32 and char not in "\t\r\n" for char in text):
            raise ValueError("成员含二进制内容，请登记未读原因")
        after = os.fstat(stream.fileno())
        if (after.st_ctime_ns, after.st_size) != (info.st_ctime_ns, info.st_size):
            raise ValueError("归档成员在读取期间变化，请重新核对")
        return {
            "source": ident,
            "member": member,
            "size": size,
            "member_sha256": entry["sha256"],
            "start": offset,
            "end": end,
            "page_sha256": hashlib.sha256(data[: end - offset]).hexdigest(),
            "text": text,
            "next_offset": end if end < size else None,
        }
