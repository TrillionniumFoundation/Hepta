"""Disposable stdlib-only loader for the fixed compiler-object service.

No public borrowed export is synthesized. The object's first private function
receives two pointers: six input words (three buffer descriptors), and a result
area. Flat descendants instead use their existing six-word external wrapper.
Only the embedding operator's finite service constructs these requests. This
loader is a process-lifetime boundary, not an arbitrary-code security sandbox.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import platform
import re
import resource
import stat
import struct
import sys
import time

PROFILE = "hepta.hia.operator.fixed-current-compiler-object-service.v1"
CAPACITY = 1 << 20
EXPORTS = ["f32", "f66", "f67", "f92", "f96", "f97", "f98", "f99"]
LIMITS = {"wall_seconds": 20, "cleanup_seconds": 3, "cpu_seconds": 10,
          "address_bytes": 256 << 20, "stack_bytes": 8 << 20,
          "file_bytes": 16 << 20, "file_descriptors": 32}
KEYS = {"schema", "profile", "challenge", "mode", "role", "image_sha256",
        "source_sha256", "image_bytes", "source_bytes", "image_identity", "source_identity",
        "source_frame_sha256", "child_sha256", "output_capacity", "workspace_bytes",
        "object_binding", "limits"}
GUARD = bytes([0xd3]) * 32


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_COMPILER_OBJECT_CHILD: " + message)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate request field")
        value[key] = item
    return value


def validate_request(request):
    require(type(request) is dict and set(request) == KEYS,
            "closed compiler-service request required")
    require(request["schema"] == PROFILE + ".request" and request["profile"] == PROFILE,
            "compiler-service request profile differs")
    require(type(request["challenge"]) is str and re.fullmatch("[0-9a-f]{32}", request["challenge"]) is not None,
            "fresh fixed-size request challenge required")
    for name in ("image_sha256", "source_sha256", "source_frame_sha256", "child_sha256"):
        require(type(request[name]) is str and re.fullmatch("[0-9a-f]{64}", request[name]) is not None,
                "exact original byte identities required")
    require(type(request["limits"]) is dict and set(request["limits"]) == set(LIMITS)
            and all(type(request["limits"][key]) is int and request["limits"][key] == value
                    for key, value in LIMITS.items()), "original resource limits differ")
    require(request["mode"] in ("compiler-object-slots", "flat-three-buffer")
            and request["role"] in ("compiler", "consumer"), "unknown private native ABI")
    require(all(type(request[key]) is int for key in (
        "image_bytes", "source_bytes", "output_capacity", "workspace_bytes"))
        and 0 < request["image_bytes"] <= CAPACITY and 0 <= request["source_bytes"] <= CAPACITY,
        "native image and input extents differ")
    capacity = CAPACITY if request["role"] == "compiler" else 1
    require(request["output_capacity"] == request["workspace_bytes"] == capacity,
            "owner-owned buffer extents differ")
    for key, size in (("image_identity", request["image_bytes"]),
                      ("source_identity", request["source_bytes"] + 8)):
        row = request[key]
        require(type(row) is list and len(row) == 8 and all(type(v) is int for v in row)
                and row[4] == 1 and row[5] == size, "original physical input identity differs")
    binding = request["object_binding"]
    if request["mode"] == "compiler-object-slots":
        require(request["role"] == "compiler" and type(binding) is dict and set(binding) == {
            "object_sha256", "object_bytes", "text_offset", "text_bytes", "text_sha256",
            "private_entry_text_offset", "public_exports", "object_bytes_rewritten",
            "legacy_wrapper_present", "relocations", "imports"}, "closed original object binding required")
        require(binding["object_sha256"] == request["image_sha256"]
                and type(binding["object_bytes"]) is int and binding["object_bytes"] == request["image_bytes"]
                and type(binding["text_offset"]) is int and binding["text_offset"] == 64
                and type(binding["text_bytes"]) is int and 16 <= binding["text_bytes"] <= request["image_bytes"] - 64
                and type(binding["private_entry_text_offset"]) is int and binding["private_entry_text_offset"] == 0
                and binding["public_exports"] == EXPORTS and binding["object_bytes_rewritten"] is False
                and binding["legacy_wrapper_present"] is False and type(binding["relocations"]) is int
                and binding["relocations"] == 0 and binding["imports"] == []
                and type(binding["text_sha256"]) is str and re.fullmatch("[0-9a-f]{64}", binding["text_sha256"]) is not None,
                "original private compiler entry binding differs")
    else:
        require(binding is None, "flat descendants cannot carry an object entry override")


def _open_directory(path):
    require(path.is_absolute() and ".." not in path.parts, "absolute canonical child directory required")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for part in path.parts[1:]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = following
        return fd
    except BaseException:
        os.close(fd)
        raise


def _read(path, maximum):
    folder = _open_directory(path.parent)
    try:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=folder)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                    and before.st_uid in (0, os.getuid()) and before.st_mode & 0o022 == 0
                    and 0 < before.st_size <= maximum, "owned bounded regular child input required")
            raw = stream.read(maximum + 1)
            require(len(raw) == before.st_size and identity(before) == identity(os.fstat(stream.fileno())),
                    "child input changed during read")
        require(identity(before) == identity(os.stat(path.name, dir_fd=folder, follow_symlinks=False)),
                "child input pathname changed during read")
        return raw, identity(before)
    finally:
        os.close(folder)


def _write(folder, name, raw):
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=folder)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _buffer(raw):
    value = ctypes.create_string_buffer(GUARD + raw + GUARD, len(raw) + 64)
    return value, ctypes.addressof(value) + 32


def _guarded(value, size):
    return value.raw[:32] == value.raw[32 + size:] == GUARD


def _physical_observation(inputs):
    """Retain an after-entry refusal instead of losing a returned-call record."""
    try:
        for path, maximum, raw, captured in inputs:
            require(_read(path, maximum) == (raw, captured), "physical input changed after entry")
    except (OSError, ValueError) as error:
        return False, {"type": type(error).__name__, "message": str(error)[:1024]}
    return True, None


def _limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            "disposable child core dumps were not disabled")
    for limit, value in ((resource.RLIMIT_CPU, LIMITS["cpu_seconds"]),
                         (resource.RLIMIT_AS, LIMITS["address_bytes"]),
                         (resource.RLIMIT_STACK, LIMITS["stack_bytes"]),
                         (resource.RLIMIT_FSIZE, LIMITS["file_bytes"]),
                         (resource.RLIMIT_NOFILE, LIMITS["file_descriptors"])):
        resource.setrlimit(limit, (value, value))
    return libc


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    require(len(args) == 2 and type(args[1]) is str and re.fullmatch("[0-9a-f]{64}", args[1]) is not None,
            "original request and independently pinned request SHA256 required")
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and sys.platform == "linux" and platform.machine().lower() in ("x86_64", "amd64")
            and ctypes.sizeof(ctypes.c_void_p) == ctypes.sizeof(ctypes.c_size_t) == 8
            and sys.byteorder == "little", "original isolated Linux x86-64 LP64 child required")
    request_path = Path(args[0])
    raw_request, request_identity = _read(request_path, 65536)
    require(digest(raw_request) == args[1], "original request bytes differ")
    request = json.loads(raw_request, object_pairs_hook=_pairs)
    validate_request(request)
    image_path, source_path = request_path.parent / "image.bin", request_path.parent / "source.frame"
    image, image_identity = _read(image_path, CAPACITY)
    framed, source_identity = _read(source_path, CAPACITY + 8)
    child_path = Path(__file__).resolve()
    child, child_identity = _read(child_path, 1 << 20)
    require(digest(image) == request["image_sha256"] and len(image) == request["image_bytes"]
            and list(image_identity) == request["image_identity"]
            and digest(framed) == request["source_frame_sha256"]
            and list(source_identity) == request["source_identity"]
            and len(framed) == request["source_bytes"] + 8
            and struct.unpack_from("<Q", framed)[0] == request["source_bytes"]
            and digest(child) == request["child_sha256"], "original child input custody differs")
    source = framed[8:]
    require(digest(source) == request["source_sha256"], "original native source bytes differ")
    if request["mode"] == "compiler-object-slots":
        binding = request["object_binding"]
        require(image[:16] == b"\x7fELF\x02\x01\x01" + bytes(9)
                and struct.unpack_from("<HHI", image, 16) == (1, 62, 1), "original compiler ELF identity differs")
        text = image[64:64 + binding["text_bytes"]]
        require(digest(text) == binding["text_sha256"]
                and text[:7] == bytes.fromhex("554889e54881ec"), "original private compiler text differs")
    else:
        text = image
        require(not image.startswith(b"\x7fELF"), "ELF objects cannot be invoked as flat descendants")
    libc = _limits()
    forbidden = [name for name in sys.modules if name == "hepta" or name.startswith("hepta.")
                 or name.startswith("generate_hia_")]
    require(not forbidden, "host compiler modules entered the disposable child")
    output_capacity, workspace_size = request["output_capacity"], request["workspace_bytes"]
    source_buffer, source_address = _buffer(source)
    output_buffer, output_address = _buffer(b"\xa5" * output_capacity)
    workspace_buffer, workspace_address = _buffer(bytes(workspace_size))
    slots = (ctypes.c_uint64 * 6)(source_address, len(source), output_address,
                                output_capacity, workspace_address, workspace_size)
    slots_before = bytes(slots)
    result_area = (ctypes.c_uint64 * 8)(*([0xa5a5a5a5a5a5a5a5] * 8))
    result_before = bytes(result_area)
    mapped = mmap.mmap(-1, len(text), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapped.write(text)
    address = ctypes.addressof(ctypes.c_char.from_buffer(mapped))
    libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    libc.mprotect.restype = ctypes.c_int
    require(libc.mprotect(address, len(text), mmap.PROT_READ | mmap.PROT_EXEC) == 0,
            "exact original text could not be made read/execute")
    require(ctypes.string_at(address, len(text)) == text, "loaded text differs before invocation")
    folder = _open_directory(request_path.parent)
    try:
        _write(folder, "call-intent.json", json.dumps({"schema": PROFILE + ".intent",
            "request_sha256": args[1], "mode": request["mode"], "role": request["role"],
            "entry_offset": 0, "state": "ABOUT_TO_CALL"}, sort_keys=True).encode() + b"\n")
        started = time.monotonic_ns()
        if request["mode"] == "compiler-object-slots":
            entry = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)(address)
            entry(ctypes.addressof(slots), ctypes.addressof(result_area))
            returned = result_area[0]
            result_padding_unchanged = bytes(result_area)[8:] == result_before[8:]
            convention = "private two-pointer ABI; u32 in the first 16-byte result slot; RAX is not interpreted"
        else:
            entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)
            returned = entry(*slots)
            result_padding_unchanged = bytes(result_area) == result_before
            convention = "existing flat three-buffer wrapper; complete zero-extended RAX"
        elapsed = time.monotonic_ns() - started
        output, workspace = (value.raw[32:32 + size] for value, size in (
            (output_buffer, output_capacity), (workspace_buffer, workspace_size)))
        physical_unchanged, physical_error = _physical_observation((
            (request_path, 65536, raw_request, request_identity), (image_path, CAPACITY, image, image_identity),
            (source_path, CAPACITY + 8, framed, source_identity), (child_path, 1 << 20, child, child_identity)))
        observations = {
            "source_unchanged": source_buffer.raw[32:32 + len(source)] == source,
            "input_slots_unchanged": bytes(slots) == slots_before,
            "guards_unchanged": result_padding_unchanged and all(_guarded(value, size) for value, size in (
                (source_buffer, len(source)), (output_buffer, output_capacity), (workspace_buffer, workspace_size))),
            "mapped_text_unchanged": ctypes.string_at(address, len(text)) == text,
            "physical_inputs_unchanged": physical_unchanged}
        valid = all(observations.values()) and type(returned) is int and 0 <= returned <= 0xffffffff
        result = {"schema": PROFILE + ".call", "status": "RETURNED" if valid else "REJECTED_AFTER_ENTRY",
            "request_sha256": args[1], "challenge": request["challenge"], "mode": request["mode"],
            "role": request["role"], "image_sha256": digest(image), "source_sha256": digest(source),
            "object_binding": request["object_binding"], "output_sha256": digest(output),
            "workspace_sha256": digest(workspace), "result_u32": returned, "result_convention": convention,
            "native_entry_completed": True, "native_elapsed_ns": elapsed,
            "physical_input_error": physical_error,
            "forbidden_compiler_modules_loaded": forbidden, "limits": request["limits"], **observations}
        _write(folder, "output.bin", output)
        _write(folder, "workspace.bin", workspace)
        _write(folder, "result.json", json.dumps(result, sort_keys=True, separators=(",", ":")).encode() + b"\n")
        require(valid, "native entry returned changed custody, guards or a non-u32 result")
        print(json.dumps({"status": result["status"], "request_sha256": args[1],
                          "native_entry_completed": True}, sort_keys=True))
    finally:
        os.close(folder)
        mapped.close()


if __name__ == "__main__":
    main()
