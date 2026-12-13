"""Fresh call proof plus actual Linux mappings for every retained callee.

The caller retains the sealed descriptor and its dlopen handle. This operation
never invokes an entry and never grants installation or adoption authority.
"""
from __future__ import annotations

import ctypes
import fcntl
from hashlib import sha256
import os
import stat
import struct
import sys

from .hia_loaded_source import loaded_source_identity
from .hia_program import verify_program
from .hia_safe_core_calls import validate_call_artifact, CallProofRejected
from .hia_safe_core_calls_elf import bind_call_artifact


MAX_MAPS = 16 << 20
SEALS = 0x0001 | 0x0002 | 0x0004 | 0x0008


def require(value, message):
    if not value:
        raise CallProofRejected("actual loaded call binding: " + message)


def _maps():
    with open("/proc/self/maps", "rb") as stream:
        raw = stream.read(MAX_MAPS + 1)
    require(len(raw) <= MAX_MAPS, "kernel map inventory exceeds bound")
    rows = []
    for line in raw.splitlines():
        fields = line.split(None, 5)
        require(len(fields) >= 5, "incomplete kernel map row")
        begin, end = (int(value, 16) for value in fields[0].split(b"-"))
        major, minor = (int(value, 16) for value in fields[3].split(b":"))
        rows.append({"begin": begin, "end": end, "permissions": fields[1].decode("ascii"),
                     "offset": int(fields[2], 16), "device": (major, minor), "inode": int(fields[4])})
    return raw, rows


def _range(rows, info, begin, size, offset, permissions):
    require(size > 0, "nonempty actual range required")
    cursor, end, evidence = begin, begin + size, []
    for row in rows:
        if row["end"] <= begin or row["begin"] >= end:
            continue
        left, right = max(begin, row["begin"]), min(end, row["end"])
        require(left == cursor and right > left and row["permissions"] == permissions
                and row["device"] == (os.major(info.st_dev), os.minor(info.st_dev))
                and row["inode"] == info.st_ino
                and row["offset"] + left - row["begin"] == offset + left - begin,
                "actual range has a gap, wrong permissions, file identity or offset")
        evidence.append({"start_offset": left - begin, "bytes": right - left,
                         "file_offset": offset + left - begin, "permissions": permissions})
        cursor = right
    require(cursor == end, "actual range is not completely mapped")
    return evidence


def validate_loaded_call_artifact(document, object_bytes, final_bytes, fd, entry, *,
                                  export, timeout_ms=15000, query_directory=None, native=False):
    """Freshly prove exact supplied bytes and read all actual executable bytes.

    Validate before dlopen as well: this API receives a handle already owned by
    the caller. Its fresh proof refuses loader hooks before any entry invocation.
    No serialized proof report is accepted as an input. With native=True,
    selected HIA components freshly perform every machine/Core/CNF obligation;
    a native refusal does not fall back to the hosted semantic checker.
    """
    require(sys.platform == "linux" and os.uname().machine == "x86_64"
            and type(fd) is int and fd >= 0 and isinstance(entry, ctypes._CFuncPtr),
            "actual Linux x86-64 sealed descriptor and resolved native entry required")
    require(type(native) is bool, "native proof selector must be a Boolean")
    identity = loaded_source_identity(__name__, ("hia_safe_core_calls_loaded.py",))
    checked = verify_program(document)
    if native:
        from .hia_safe_core_calls_native import validate_native_call_artifact
        validation = validate_native_call_artifact(checked, object_bytes, final_bytes, export=export,
            timeout_ms=timeout_ms, query_directory=query_directory)
    else:
        validation = validate_call_artifact(checked, object_bytes, final_bytes, export=export,
            timeout_ms=timeout_ms, query_directory=query_directory)
    names = tuple(fn["name"] for fn in checked.as_dict()["functions"])
    if native:
        from .hia_safe_core_call_binder_native import NativeCallELFBinder, selected_call_binder
        binder = selected_call_binder()
        require(type(binder) is NativeCallELFBinder, "source-bound native ELF binder is required")
        binding = binder.bind(object_bytes, final_bytes, names, export)
        require(binding is not None, "fresh native ELF binding refused")
    else:
        binding = bind_call_artifact(object_bytes, final_bytes, names, export)
    require(validation["image_binding"] == binding["binding"], "proof and loaded-object binding differ")
    owned = memory = None
    try:
        owned = os.dup(fd)
        info = os.fstat(owned)
        require(stat.S_ISREG(info.st_mode) and info.st_size == len(final_bytes)
                and fcntl.fcntl(owned, getattr(fcntl, "F_GET_SEALS", 1034)) & SEALS == SEALS,
                "image descriptor is not a completely sealed exact file")
        require(os.pread(owned, len(final_bytes) + 1, 0) == final_bytes,
                "sealed physical bytes differ from the fresh proof")
        address = ctypes.cast(entry, ctypes.c_void_p).value
        require(address is not None, "resolved public entry is null")
        bias = address - binding["text_vaddr"] - binding["entry"]
        require(bias > 0 and bias % os.sysconf("SC_PAGESIZE") == 0, "resolved public entry has an invalid load bias")
        memory = os.open("/proc/self/mem", os.O_RDONLY | os.O_CLOEXEC)
        segment = binding["executable_segment"]
        start = bias + segment["addr"]
        before_raw, before_maps = _maps()
        ranges = _range(before_maps, info, start, segment["filesz"], segment["offset"], "r-xp")
        expected = final_bytes[segment["offset"]:segment["offset"] + segment["filesz"]]
        actual = os.pread(memory, segment["filesz"], start)
        require(actual == expected and len(actual) == segment["filesz"],
                "actual executable bytes differ from the fresh all-input proof")
        functions = []
        for row in binding["binding"]["function_extents"]:
            begin = bias + binding["text_vaddr"] + row["offset"]
            raw = os.pread(memory, row["bytes"], begin)
            require(len(raw) == row["bytes"] and sha256(raw).hexdigest() == row["sha256"],
                    "an actual callee differs from its independently proved extent")
            functions.append({**row, "actual_address": begin, "actual_sha256": sha256(raw).hexdigest()})
        got = bias + binding["got_vaddr"]
        got_ranges = _range(before_maps, info, got, 8, binding["got_vaddr"], "r--p")
        actual_abort = struct.unpack("<Q", os.pread(memory, 8, got))[0]
        libc = ctypes.CDLL("libc.so.6", mode=os.RTLD_LOCAL | os.RTLD_NOW)
        expected_abort = ctypes.cast(libc.abort, ctypes.c_void_p).value
        require(actual_abort == expected_abort and actual_abort != 0,
                "actual immediately resolved abort slot differs from libc abort")
        after_raw, after_maps = _maps()
        require(ranges == _range(after_maps, info, start, segment["filesz"], segment["offset"], "r-xp")
                and got_ranges == _range(after_maps, info, got, 8, binding["got_vaddr"], "r--p")
                and os.pread(memory, segment["filesz"], start) == expected
                and os.pread(memory, 8, got) == struct.pack("<Q", actual_abort),
                "actual executable/GOT authority changed during observation")
        final = os.fstat(owned)
        require((info.st_dev, info.st_ino, info.st_size) == (final.st_dev, final.st_ino, final.st_size)
                and fcntl.fcntl(owned, getattr(fcntl, "F_GET_SEALS", 1034)) & SEALS == SEALS
                and os.pread(owned, len(final_bytes) + 1, 0) == final_bytes
                and identity == loaded_source_identity(__name__, ("hia_safe_core_calls_loaded.py",)),
                "sealed image or executing observer changed")
        validation["claims"]["loaded_bytes_observed"] = True
        return {"schema": "hepta.hia.safe-core-call-loaded-validation.v1", "status": "native_smt_validated_loaded" if native else "smt_validated_loaded",
                "ok": True, "complete": True, "validation": validation, "source_identity": identity,
                "loaded_binding": {"device_major": os.major(info.st_dev), "device_minor": os.minor(info.st_dev),
                    "inode": info.st_ino, "file_bytes": info.st_size, "seals": SEALS,
                    "entry_address": address, "load_bias": bias, "functions": functions,
                    "executable_ranges": ranges, "got_ranges": got_ranges,
                    "executable_sha256": sha256(actual).hexdigest(), "executable_bytes": len(actual),
                    "actual_abort": actual_abort, "libc_abort": expected_abort,
                    "maps_before_sha256": sha256(before_raw).hexdigest(),
                    "maps_after_sha256": sha256(after_raw).hexdigest()},
                "native_function_invoked": False, "execution_authority_granted": False,
                "serialized_evidence_is_authority": False, "installed_native_service_qualified": False}
    finally:
        try:
            if memory is not None:
                os.close(memory)
        finally:
            if owned is not None:
                os.close(owned)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
