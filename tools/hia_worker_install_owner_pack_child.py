"""Disposable byte-ABI carrier for the fixed HIAWIPK1 installation packer.

The compiler-source loader remains limited to 1 MiB. This distinct carrier
accepts the installation packer's original three 1 MiB parts and 2 MiB total
ELF bound. It imports no compiler, verifier, author, or product module.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
import mmap
import os
import resource
import stat
import struct
import sys
import time

IMAGE_LIMIT = 1 << 20
OUTPUT_LIMIT = 2 << 20
WORKSPACE_BYTES = 4096


def require(ok, message):
    if not ok:
        raise ValueError(message)


def physical(s):
    return tuple(getattr(s, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
        "st_size", "st_mtime_ns", "st_ctime_ns"))


def read(path, maximum):
    require(type(path) is str and path.startswith("/")
            and os.path.realpath(path, strict=True) == path,
            "canonical pack input required")
    before = os.lstat(path)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid in (0, os.geteuid()) and not before.st_mode & 0o022
            and 0 < before.st_size <= maximum, "bounded ordinary pack input required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        require(physical(os.fstat(fd)) == physical(before), "opened pack input differs")
        chunks, remaining = [], before.st_size
        while remaining:
            part = os.read(fd, min(65536, remaining))
            require(bool(part), "pack input truncated")
            chunks.append(part)
            remaining -= len(part)
        require(not os.read(fd, 1) and physical(os.fstat(fd)) == physical(before)
                == physical(os.lstat(path)), "pack input changed")
        return b"".join(chunks), physical(before)
    finally:
        os.close(fd)


def write_new(path, raw):
    require(type(path) is str and path.startswith("/")
            and os.path.realpath(os.path.dirname(path), strict=True) == os.path.dirname(path),
            "canonical pack output required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        at = 0
        while at < len(raw):
            n = os.write(fd, raw[at:])
            require(n > 0, "short pack output write")
            at += n
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    require(len(sys.argv) == 3 and sys.flags.isolated and sys.dont_write_bytecode
            and not sys.flags.optimize, "isolated fixed pack request required")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            "native pack child core dumps were not disabled")
    for kind, limit in ((resource.RLIMIT_CPU, 10), (resource.RLIMIT_AS, 256 << 20),
                        (resource.RLIMIT_STACK, 8 << 20), (resource.RLIMIT_FSIZE, 16 << 20),
                        (resource.RLIMIT_NOFILE, 32)):
        resource.setrlimit(kind, (limit, limit))
    request_raw, request_identity = read(sys.argv[1], 65536)
    require(sha256(request_raw).hexdigest() == sys.argv[2], "pack request SHA differs")
    request = json.loads(request_raw)
    require(type(request) is dict and set(request) == {
        "schema", "image", "input", "output", "workspace", "capacity", "workspace_bytes"}
        and request["schema"] == "hepta.hia.worker-install-owner-pack-request.v1"
        and type(request["capacity"]) is int and request["capacity"] == OUTPUT_LIMIT
        and type(request["workspace_bytes"]) is int
        and request["workspace_bytes"] == WORKSPACE_BYTES,
        "closed installation pack request differs")
    held = []
    def captured(ref, limit):
        require(type(ref) is dict and set(ref) == {"path", "bytes", "sha256"}
                and type(ref["bytes"]) is int, "pack input reference differs")
        raw, identity = read(ref["path"], limit)
        require(len(raw) == ref["bytes"] and sha256(raw).hexdigest() == ref["sha256"],
                "pack input identity differs")
        held.append((ref["path"], limit, raw, identity))
        return raw
    image = captured(request["image"], IMAGE_LIMIT)
    source = captured(request["input"], OUTPUT_LIMIT)
    require(len(source) >= 35 and source[:8] == b"HIAWIPK1", "fixed installation pack protocol required")
    parts = struct.unpack_from("<3Q", source, 8)
    require(all(0 < n <= IMAGE_LIMIT for n in parts) and 32 + sum(parts) == len(source),
            "complete three-part installation pack input required")
    mapping = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    try:
        mapping.write(image)
        address = ctypes.addressof(ctypes.c_char.from_buffer(mapping))
        libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        libc.mprotect.restype = ctypes.c_int
        require(libc.mprotect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC) == 0,
                "native packer mapping failed")
        entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)
        source_array = ctypes.create_string_buffer(source, len(source))
        initial = b"\xa5" * OUTPUT_LIMIT
        output = ctypes.create_string_buffer(initial, OUTPUT_LIMIT)
        workspace = ctypes.create_string_buffer(WORKSPACE_BYTES)
        forbidden = [n for n in sys.modules if n.startswith(("hepta.", "tools.", "generate_hia_"))]
        require(not forbidden, "compiler or author module loaded in disposable pack child")
        started = time.monotonic_ns()
        returned = entry(source_array, len(source), output, OUTPUT_LIMIT, workspace, WORKSPACE_BYTES)
        elapsed = time.monotonic_ns() - started
        full_output, full_workspace = output.raw, workspace.raw
        require(type(returned) is int and 0 <= returned < 1 << 32,
                "installation packer did not return zero-extended u32")
        source_unchanged = source_array.raw == source
    finally:
        mapping.close()
    for path, limit, raw, identity in held:
        require(read(path, limit) == (raw, identity), "pack input changed after native return")
    require(read(sys.argv[1], 65536) == (request_raw, request_identity), "pack request changed")
    write_new(request["output"], full_output)
    write_new(request["workspace"], full_workspace)
    result = dict(status="returned", result_u64=returned, core_u32=returned, abi_status=0,
        return_encoding="zero-extended-u32", format="flat-x86-64",
        artifact_sha256=sha256(image).hexdigest(), image_sha256=sha256(image).hexdigest(),
        source_sha256=sha256(source).hexdigest(), input_sha256=sha256(source).hexdigest(),
        input_bytes=len(source), source_unchanged=source_unchanged,
        output_sha256=sha256(full_output).hexdigest(), output_unchanged=full_output == initial,
        workspace_sha256=sha256(full_workspace).hexdigest(), native_elapsed_ns=elapsed,
        forbidden_compiler_modules_loaded=forbidden, request_sha256=sha256(request_raw).hexdigest(),
        limits=dict(cpu_seconds=10, address_bytes=256 << 20, core_dumpable=False,
                    stack_bytes=8 << 20, output_capacity=OUTPUT_LIMIT, workspace_bytes=WORKSPACE_BYTES),
        transport="fixed-HIAWIPK1; original per-part-1MiB/total-2MiB",
        source_and_image_closed=True)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
