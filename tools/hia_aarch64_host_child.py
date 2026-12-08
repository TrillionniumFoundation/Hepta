"""Disposable loader for the explicit A64-host 4 MiB construction profile.

This file intentionally imports no HIA parser, verifier, authoring aid, emitter,
or object writer. It copies bytes, maps a supplied native image, and calls its
three-buffer entrypoint. It is a qualification helper, not a security sandbox
or a public service for running arbitrary submitted executable files.
"""
from __future__ import annotations

import ctypes
import fcntl
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import resource
import sys
import time

# This is a new, explicit construction profile. The original child is unchanged.
PROFILE = "hepta.hia.aarch64-host-4m-construction.v1"
SOURCE_BYTES = 1 << 20
WORKSPACE_BYTES = 1 << 20
IMAGE_BYTES = 4 << 20
PACK_BYTES = 4 << 20
PACK_MAGIC = b"HIAAHC04"


def profile_value():
    return {"schema": PROFILE, "source_bytes": SOURCE_BYTES,
            "workspace_bytes": WORKSPACE_BYTES, "image_bytes": IMAGE_BYTES,
            "output_bytes": IMAGE_BYTES, "packing_bytes": PACK_BYTES,
            "native_cpu_seconds": 10, "invocation_wall_seconds": 20,
            "core_instructions": 8192, "core_blocks": 1536, "core_functions": 128,
            "original_one_mib_profile_qualified": False}


def execution_profile():
    return {"schema": "hepta.hia.aarch64-host4-linux-native-limits.v1",
            "cpu_seconds": 10, "address_bytes": 256 << 20,
            "stack_bytes": 8 << 20, "file_bytes": 16 << 20,
            "descriptor_count": 32, "core_dumpable": False,
            "enforcement": "freestanding prlimit64 set-and-readback before mmap or input",
            "wall_seconds": 20, "wall_owner": "external bounded process owner"}


def admit_request(request):
    expected = {"profile", "transport", "format", "image", "image_sha256",
                "source", "source_sha256", "capacity", "workspace_size",
                "workspace_fill", "output"}
    if type(request) is not dict or set(request) != expected:
        raise ValueError("closed A64-host construction request required")
    # Exact canonical bytes reject bool/int aliases and undeclared fields.
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"),
                                         allow_nan=False, ensure_ascii=False)
    if canonical(request["profile"]) != canonical(profile_value()):
        raise ValueError("undeclared A64-host construction profile")
    if request["format"] != "flat-x86-64" or request["transport"] not in {
            "aarch64-host-compile-4m-v1", "aarch64-host-pack-4m-v1"}:
        raise ValueError("undeclared A64-host construction transport")
    for name in ("image", "source", "output"):
        value = request[name]
        if type(value) is not str or not Path(value).is_absolute() or ".." in Path(value).parts:
            raise ValueError("absolute construction input/output path required")
    for name in ("image_sha256", "source_sha256"):
        value = request[name]
        if type(value) is not str or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("complete construction digest required")
    for name, maximum in (("capacity", IMAGE_BYTES), ("workspace_size", WORKSPACE_BYTES),
                          ("workspace_fill", 255)):
        if type(request[name]) is not int or not 0 <= request[name] <= maximum:
            raise ValueError("A64-host construction resource boundary: " + name)
    if sys.platform != "linux" or os.uname().machine != "x86_64":
        raise ValueError("this construction child requires Linux x86_64")
    return request["transport"] == "aarch64-host-pack-4m-v1"



def main():
    request = json.loads(Path(sys.argv[1]).read_text())
    pack_transport = admit_request(request)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    # Linux may still invoke a piped system crash handler with RLIMIT_CORE=0.
    # Deliberate UD2 witnesses must remain real SIGILL failures without spawning
    # host crash collectors or copying caller buffers into diagnostic dumps.
    process_libc = ctypes.CDLL(None, use_errno=True)
    process_libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    process_libc.prctl.restype = ctypes.c_int
    if process_libc.prctl(4, 0, 0, 0, 0) or process_libc.prctl(3, 0, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "disable disposable native child core dumps")
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    image = Path(request["image"]).read_bytes()
    source = Path(request["source"]).read_bytes()
    assert sha256(image).hexdigest() == request["image_sha256"]
    assert sha256(source).hexdigest() == request["source_sha256"]
    extent = PACK_BYTES if pack_transport else SOURCE_BYTES
    assert 0 < len(image) <= IMAGE_BYTES and len(source) <= extent
    if pack_transport:
        assert source[:8] == PACK_MAGIC
    capacity, workspace_size = request["capacity"], request["workspace_size"]
    signature = [ctypes.c_void_p, ctypes.c_uint64] * 3
    if request["format"] in {"seed-shared", "linked-selfhost"}:
        # Seal the exact checked seed bytes before handing them to the loader.
        fd = os.memfd_create("hia-bootstrap-seed", os.MFD_ALLOW_SEALING)
        try:
            offset = 0
            while offset < len(image):
                offset += os.write(fd, image[offset:])
            # Linux UAPI values are used when this Python build omits the names.
            all_seals = 0x0f  # SEAL_SEAL | SEAL_SHRINK | SEAL_GROW | SEAL_WRITE
            fcntl.fcntl(fd, getattr(fcntl, "F_ADD_SEALS", 1033), all_seals)
            assert fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034)) & all_seals == all_seals
            library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            entry = library.f0
            entry.argtypes, entry.restype = signature, ctypes.c_uint64
        finally:
            os.close(fd)
    else:
        assert request["format"] == "flat-x86-64"
        mapped = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        mapped.write(image)
        address = ctypes.addressof(ctypes.c_char.from_buffer(mapped))
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        libc.mprotect.restype = ctypes.c_int
        if libc.mprotect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC):
            raise OSError(ctypes.get_errno(), "mprotect")
        entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *signature)(address)
    source_array = ctypes.create_string_buffer(source, max(1, len(source)))
    output_initial = bytes.fromhex(request["output_initial_hex"]) if "output_initial_hex" in request else bytes([0xa5]) * capacity
    assert len(output_initial) == capacity
    workspace_initial = bytes([request.get("workspace_fill", 0)]) * workspace_size
    if request.get("observe_trap_writes", False):
        # Qualification-only observation: a shared file keeps actual output bytes
        # observable after UD2 terminates this child. No signal is intercepted.
        fd = os.open(request["output"], os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.ftruncate(fd, max(1, capacity))
            shared_output = mmap.mmap(fd, max(1, capacity), flags=mmap.MAP_SHARED,
                                      prot=mmap.PROT_READ | mmap.PROT_WRITE)
            shared_output[:capacity] = output_initial
            output = (ctypes.c_char * max(1, capacity)).from_buffer(shared_output)
        finally:
            os.close(fd)
    else:
        output = ctypes.create_string_buffer(output_initial, max(1, capacity))
    workspace = ctypes.create_string_buffer(workspace_initial, max(1, workspace_size))
    forbidden = [name for name in sys.modules if name.startswith("hepta.") or name.startswith("generate_hia_")]
    assert not forbidden, forbidden
    started = time.monotonic_ns()
    returned = entry(source_array, len(source), output, capacity, workspace, workspace_size)
    elapsed = time.monotonic_ns() - started
    output_bytes, workspace_bytes = output.raw[:capacity], workspace.raw[:workspace_size]
    if request.get("observe_trap_writes", False):
        shared_output.flush()
    else:
        Path(request["output"]).write_bytes(output_bytes)
    fields = {str(i): int.from_bytes(workspace_bytes[i:i + 8], "little")
              for i in (0, 8, 16, 24, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 224, 248, 1024)
              if workspace_size >= i + 8}
    function_offsets = request.get("compiler_function_offsets", ())
    assert all(type(offset) is int and offset % 8 == 0 and 0 <= offset <= workspace_size - 8
               for offset in function_offsets)
    for offset in function_offsets:
        fields[str(offset)] = int.from_bytes(workspace_bytes[offset:offset + 8], "little")
    print(json.dumps({
        "status": "returned", "profile": profile_value(), "transport": request["transport"],
        "result_u64": returned,
        "abi_status": returned >> 32,
        "return_encoding": "packed-ABI-status-and-u32" if request["format"] == "seed-shared" else "zero-extended-u32",
        "core_u32": returned & 0xffffffff,
        "source_sha256": sha256(source).hexdigest(),
        "image_sha256": sha256(image).hexdigest(),
        "output_sha256": sha256(output_bytes).hexdigest(),
        "source_unchanged": source_array.raw[:len(source)] == source,
        "output_unchanged": output_bytes == output_initial,
        "workspace_header": fields, "native_elapsed_ns": elapsed,
        "forbidden_compiler_modules_loaded": forbidden,
        "loader_operations": "copy; sealed shared loader or RW-to-RX mmap; fixed ABI call",
        "limits": {"cpu_seconds": 10, "address_bytes": 256 << 20, "core_dumpable": False,
                   "stack_bytes": 8 << 20, "output_capacity": capacity,
                   "workspace_bytes": workspace_size},
    }, sort_keys=True))


if __name__ == "__main__":
    main()
