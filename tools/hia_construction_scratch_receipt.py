"""Read back native construction capability evidence; grant no qualification."""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import stat
import struct


def _need(value, message):
    if not value:
        raise ValueError("construction scratch " + message)


def _physical_directory(path, expected, mode, *, complete=True):
    _need(path.is_absolute() and not any(part in (".", "..") for part in str(path).split("/")),
          "path is not canonical")
    for parent in (path, *path.parents):
        _need(stat.S_ISDIR(parent.lstat().st_mode), "directory is redirected")
    before = path.stat(follow_symlinks=False)
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(descriptor)
        _need(_identity(before) == _identity(opened), "directory changed during open")
        _need(stat.S_IMODE(opened.st_mode) == mode and opened.st_uid == os.getuid(),
              "directory owner or complete mode differs")
        _need(len(expected) == 144, "stat record has another extent")
        actual = (opened.st_dev, opened.st_ino, opened.st_nlink, opened.st_mode,
                  opened.st_uid, opened.st_gid, opened.st_rdev, opened.st_size,
                  opened.st_mtime_ns // 1_000_000_000, opened.st_mtime_ns % 1_000_000_000,
                  opened.st_ctime_ns // 1_000_000_000, opened.st_ctime_ns % 1_000_000_000)
        declared = (*struct.unpack_from("<3Q3I", expected),
                    *struct.unpack_from("<2Q", expected, 40),
                    *struct.unpack_from("<4Q", expected, 88))
        if complete:
            _need(actual == declared, "directory identity differs from native receipt")
        else:
            # The durable directory receives its scratch and final build
            # receipts after this native stat. Its identity/ownership is fixed;
            # size and times legitimately change as those files are published.
            _need(actual[:2] + actual[3:6] == declared[:2] + declared[3:6],
                  "durable directory identity differs from native receipt")
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor, opened


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_nlink, info.st_mode, info.st_uid,
            info.st_gid, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def verify(selected, row, *, output, source_manifest, tool_manifest, read_file, captured):
    """Re-read the exact native receipt and held directory/claim identities.

    ``read_file`` is the existing distribution reader. Its captured inventory
    retains every receipt/claim byte and mode for the ordinary final recheck.
    The 180+3 limits and seven-stage requirement are the native product's
    original limits, not a new allowance granted by this projection.
    """
    selected, output = Path(selected), Path(output)
    _need(type(row) is dict and set(row) == {"path", "receipt"}
          and row["path"] == str(selected), "result names another capability")
    receipt = row["receipt"]
    _need(type(receipt) is dict
          and receipt.get("path") == str(output / "toolchain/construction-scratch.receipt"),
          "receipt moved outside the original toolchain")
    raw = read_file(receipt, captured, maximum=18048, within=output)
    _need(len(raw) >= 1649 and raw[:8] == b"HIACSR01", "receipt header differs")
    version, size, stages, count, length, seconds, cleanup = struct.unpack_from("<7Q", raw, 8)
    path = str(selected).encode("ascii")
    _need((version, size, stages, length, seconds, cleanup)
          == (1, len(raw), 7, len(path), 180, 3_000_000_000)
          and len(raw) == 1649 + len(path) and raw[1648:] == path + b"\0"
          and raw[448:512] == bytes(64), "receipt fields or original limits differ")
    source = read_file(source_manifest, captured, maximum=1048576, within=output)
    tools = read_file(tool_manifest, captured, maximum=1048576, within=output)
    _need(source[:8] == b"HIASXM01" and struct.unpack_from("<Q", source, 8)[0] == count,
          "source count differs from the original manifest")
    _need(raw[64:96] == sha256(source).digest() and raw[96:128] == sha256(tools).digest(),
          "source/tool manifest hashes differ")
    build = read_file({"path": str(output / "toolchain/build.receipt"), "bytes": 128,
                       "sha256": sha256(raw[512:640]).hexdigest(), "mode": 0o400},
                      captured, maximum=128, within=output)
    _need(build == raw[512:640], "original build receipt differs")
    _need(captured[receipt["path"]]["mode"] == 0o400, "receipt mode differs")
    _need(Path(receipt["path"]).stat(follow_symlinks=False).st_nlink == 1,
          "receipt has another link")
    held = []
    try:
        durable = output / "toolchain"
        descriptor, info = _physical_directory(durable, raw[272:416], 0o700, complete=False)
        held.append((durable, descriptor, info))
        root_fd, root_info = _physical_directory(selected, raw[128:272], 0o700)
        held.append((selected, root_fd, root_info))
        _need(set(os.listdir(root_fd)) == {"construction.claim", *("s"+str(i) for i in range(7))},
              "root has missing or unexpected children")
        for index in range(7):
            stage = selected / ("s" + str(index))
            descriptor, info = _physical_directory(stage, raw[640+index*144:784+index*144], 0o500)
            held.append((stage, descriptor, info))
            _need(os.listdir(descriptor) == [], "terminal stage retained a publication")
        claim_path = selected / "construction.claim"
        claim = read_file({"path": str(claim_path), "bytes": 64,
                           "sha256": raw[416:448].hex(), "mode": 0o400},
                          captured, maximum=64, within=selected)
        _need(claim[:8] == b"HIACSC01", "claim header differs")
        version, pid, device, inode, uid, mode, reserved = struct.unpack_from("<7Q", claim, 8)
        _need(version == 1 and pid >= 2 and (device, inode, uid, mode, reserved)
              == (root_info.st_dev, root_info.st_ino, os.getuid(), 0o700, 0),
              "claim names another owner or directory")
        _need(claim_path.stat(follow_symlinks=False).st_nlink == 1,
              "claim has another link")
        for path, descriptor, initial in held:
            _need(_identity(initial) == _identity(os.fstat(descriptor))
                  == _identity(path.stat(follow_symlinks=False)),
                  "terminal directory changed during readback")
    finally:
        for _, descriptor, _ in reversed(held):
            os.close(descriptor)
    return {"path": str(selected), "receipt": receipt}
