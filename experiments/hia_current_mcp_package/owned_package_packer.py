#!/usr/bin/env python3
"""One bounded native MCP packer call, with no compiler modules imported.

This uses the existing service-candidate pack-call profile: 10 CPU seconds,
512 MiB address space and 8 MiB stack. Its parent owns 120 wall / 3 cleanup
seconds. These are application packing limits, not compiler-owner limits.
"""
from __future__ import annotations
import argparse
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import resource
import stat
import sys
import time

HERE = Path(__file__).resolve().parent
SOURCE_FILES = ("README.md", "package_admission.py", "run_current_mcp_package.py",
                "owned_package_packer.py", "test_current_mcp_package.py")
REQUEST_SCHEMA = "hepta.audit.current-mcp-package-call-request.v1"
RECORD_SCHEMA = "hepta.audit.current-mcp-package-native-call.v1"
PROFILE = {"wall_seconds": 120, "CPU_seconds": 10, "cleanup_seconds": 3,
           "address_bytes": 512 << 20, "stack_bytes": 8 << 20}
FAMILIES = {"bridge": (8 << 20, 4096), "audit": (16 << 20, 4096), "service": (64 << 20, 65536)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate native packer request field")
            result[key] = value
        return result
    def nonfinite(value):
        raise ValueError("nonfinite native packer request: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)


def identity(info):
    return {key: getattr(info, "st_" + key) for key in ("dev", "ino", "mode", "uid", "gid", "nlink", "size")}


def signature(info):
    return {**identity(info), "mtime_ns": info.st_mtime_ns, "ctime_ns": info.st_ctime_ns}


def capture(path, maximum):
    require(path.is_absolute() and path.resolve(strict=True) == path, "ordinary absolute input path required")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid in (0, os.geteuid()) and not before.st_mode & 0o022
            and 0 <= before.st_size <= maximum, "bounded regular native packer input required")
        with os.fdopen(os.dup(fd), "rb") as stream:
            raw = stream.read(maximum + 1)
        require(len(raw) == before.st_size and signature(os.fstat(fd)) == signature(before)
            and signature(path.lstat()) == signature(before), "native packer input custody changed")
        return raw, signature(before)
    finally:
        os.close(fd)


def create(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def validate_request(value, folder):
    keys = {"schema", "family", "case", "source_root", "driver_root", "manifest_sha256",
        "lineage_sha256", "driver_source_map_sha256", "image_sha256", "input_sha256",
        "capacity", "workspace", "expected_status", "profile"}
    require(type(value) is dict and set(value) == keys and value["schema"] == REQUEST_SCHEMA
        and type(value["family"]) is str and value["family"] in FAMILIES and value["driver_root"] == str(HERE)
        and type(value["source_root"]) is str and value["source_root"].startswith("/")
        and type(value["case"]) is str and 0 < len(value["case"]) <= 80
        and value["profile"] == PROFILE
        and all(type(value["profile"][key]) is int for key in PROFILE)
        and folder == Path.cwd(), "closed native package call request required")
    require(all(type(value[key]) is str and len(value[key]) == 64
                and all(c in "0123456789abcdef" for c in value[key])
                for key in ("manifest_sha256", "lineage_sha256", "driver_source_map_sha256",
                            "image_sha256", "input_sha256")), "explicit native package digests required")
    capacity, workspace = FAMILIES[value["family"]]
    require(type(value["capacity"]) is int and 1 <= value["capacity"] <= capacity
        and (value["family"] == "service" or value["capacity"] == capacity)
        and type(value["workspace"]) is int and value["workspace"] == workspace
        and type(value["expected_status"]) is int
        and (0 < value["expected_status"] <= value["capacity"] or value["expected_status"] == 0xffffffff),
        "original MCP family output/workspace profile required")


def verify_sources(raw, expected_sha):
    require(digest(raw) == expected_sha, "package source map digest differs")
    value = document(raw)
    require(type(value) is dict and set(value) == {"schema", "root", "files"}
        and value["schema"] == "hepta.audit.current-mcp-package-source-map.v1"
        and value["root"] == str(HERE) and set(value["files"]) == set(SOURCE_FILES),
        "closed package source map required")
    require({path.name for path in HERE.iterdir()} == set(SOURCE_FILES), "unexpected package source member")
    retained = []
    for name in SOURCE_FILES:
        data, custody = capture(HERE / name, 1 << 20)
        require(value["files"][name] == {"bytes": len(data), "sha256": digest(data)},
                "package driver source changed: " + name)
        retained.append((HERE / name, data, custody))
    return retained


class Region:
    def __init__(self, folder, name, capacity, fill):
        self.path, self.capacity = folder / name, capacity
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        self.mapping, self.view = None, None
        try:
            with os.fdopen(os.dup(self.fd), "wb") as stream:
                stream.write(b"\xa7" * 16)
                for start in range(0, capacity, 65536):
                    stream.write(bytes([fill]) * min(65536, capacity - start))
                stream.write(b"\x7a" * 16)
            self.original = identity(os.fstat(self.fd))
            self.mapping = mmap.mmap(self.fd, capacity + 32, flags=mmap.MAP_SHARED,
                                     prot=mmap.PROT_READ | mmap.PROT_WRITE)
            self.view = (ctypes.c_ubyte * (capacity + 32)).from_buffer(self.mapping)
            self.pointer = ctypes.addressof(self.view) + 16
        except BaseException:
            self.close()
            raise

    def verify(self):
        require(identity(os.fstat(self.fd)) == self.original and identity(self.path.lstat()) == self.original
            and self.mapping[:16] == b"\xa7" * 16 and self.mapping[-16:] == b"\x7a" * 16,
            "native package guarded storage changed")
        self.mapping.flush()

    def equal_fill(self, start, fill):
        return all(self.mapping[16 + at:16 + min(at + 65536, self.capacity)]
                   == bytes([fill]) * min(65536, self.capacity - at)
                   for at in range(start, self.capacity, 65536))

    def payload_sha256(self):
        view = memoryview(self.mapping)[16:-16]
        try:
            return digest(view)
        finally:
            view.release()

    def close(self):
        self.view = None
        if self.mapping is not None:
            self.mapping.close()
            self.mapping = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def run(path, expected_sha):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.platform == "linux"
            and os.uname().machine == "x86_64" and ctypes.sizeof(ctypes.c_void_p) == 8,
            "isolated Linux native package caller required")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    folder = path.parent
    require(path.name == "request.json" and folder.resolve(strict=True) == folder
        and stat.S_IMODE(folder.stat().st_mode) == 0o700 and folder.stat().st_uid == os.geteuid(),
        "fresh private native call directory required")
    request_raw, request_id = capture(path, 65536)
    require(digest(request_raw) == expected_sha, "native package request digest differs")
    request = document(request_raw)
    validate_request(request, folder)
    pins, pins_id = capture(folder / "package-source-map.json", 65536)
    retained = verify_sources(pins, request["driver_source_map_sha256"])
    image, image_id = capture(folder / "packer.classic.bin", 1 << 20)
    raw, input_id = capture(folder / "input.packet", 64 << 20)
    require(0 < len(image) <= 1 << 20 and digest(image) == request["image_sha256"]
        and digest(raw) == request["input_sha256"], "native package admitted image/input differs")
    retained += [(path, request_raw, request_id), (folder / "package-source-map.json", pins, pins_id),
                 (folder / "packer.classic.bin", image, image_id), (folder / "input.packet", raw, input_id)]
    mapped = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapped.write(image)
    address = ctypes.addressof(ctypes.c_char.from_buffer(mapped))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    libc.mprotect.restype = ctypes.c_int
    require(libc.mprotect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC) == 0,
            "native packer RX mapping unavailable")
    entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)
    source = ctypes.create_string_buffer(b"\x73" * 16 + raw + b"\x37" * 16, len(raw) + 32)
    output = Region(folder, "output.backing.bin", request["capacity"], 0xa5)
    workspace = Region(folder, "workspace.backing.bin", request["workspace"], 0)
    try:
        regions = [(address, len(image)), (ctypes.addressof(source), len(source)),
                   (output.pointer - 16, output.capacity + 32), (workspace.pointer - 16, workspace.capacity + 32)]
        require(all(left + size <= right or right + other <= left
                    for i, (left, size) in enumerate(regions) for right, other in regions[i + 1:]),
                "native packer actual allocations overlap")
        before = time.monotonic_ns()
        result = entry(ctypes.addressof(source) + 16, len(raw), output.pointer, output.capacity,
                       workspace.pointer, workspace.capacity)
        after = time.monotonic_ns()
        require(type(result) is int and result == request["expected_status"] and 0 <= result <= 0xffffffff,
                "native packer full-width return differs from original case")
        output.verify()
        workspace.verify()
        require(source.raw == b"\x73" * 16 + raw + b"\x37" * 16
            and ctypes.string_at(address, len(image)) == image
            and workspace.equal_fill(0, 0)
            and output.equal_fill(result if result <= output.capacity else 0, 0xa5),
            "native packer changed source/RX/workspace or refused/output tail bytes")
        for filename, data, custody in retained:
            require(capture(filename, len(data)) == (data, custody), "native package retained input changed")
        verify_sources(pins, request["driver_source_map_sha256"])
        forbidden = sorted(name for name in sys.modules if name == "hepta"
                           or name.startswith(("hepta.", "tools.", "experiments.")))
        require(not forbidden, "native package call imported a compiler/source translator")
        produced = folder / "produced.bin"
        fd = os.open(produced, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        with os.fdopen(fd, "wb") as stream:
            if result <= output.capacity:
                for start in range(0, result, 65536):
                    stream.write(output.mapping[16 + start:16 + min(start + 65536, result)])
        observed, _product_id = capture(produced, output.capacity)
        record = {"schema": RECORD_SCHEMA, "status": "NATIVE_MCP_PACKER_CASE_OBSERVED",
            "request_sha256": expected_sha, "family": request["family"], "case": request["case"],
            "manifest_sha256": request["manifest_sha256"], "lineage_sha256": request["lineage_sha256"],
            "driver_source_map_sha256": request["driver_source_map_sha256"], "profile": PROFILE,
            "image_sha256": digest(image), "input_sha256": digest(raw), "core_u32": result,
            "capacity": output.capacity, "workspace": workspace.capacity,
            "output_identity": output.original, "workspace_identity": workspace.original,
            "output_sha256": output.payload_sha256(), "workspace_sha256": workspace.payload_sha256(),
            "produced_bytes": len(observed), "produced_sha256": digest(observed),
            "native_started_ns": before, "native_finished_ns": after,
            "actual_backings_disjoint": True, "guarded_backings_unchanged": True,
            "source_unchanged": True, "RX_unchanged": True, "workspace_unchanged": True,
            "output_tail_or_refusal_unchanged": True, "full_RAX_zero_extended_u32": True,
            "compiler_modules_loaded": forbidden, "assembled_ELF_executed": False}
        create(folder / "native-result.json", canonical(record))
        print(json.dumps({"case": request["case"], "core_u32": result, "produced_bytes": len(observed)}), flush=True)
        return record
    finally:
        output.close()
        workspace.close()
        entry = None
        mapped.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--request-sha256", required=True)
    args = parser.parse_args()
    run(args.request, args.request_sha256)
