"""Bound ordinary Linux ELF execution to its complete live executable pages.

This is a byte-and-mapping observation under one retained loader owner, not
Core refinement, behavioral equivalence or authority for a serialized receipt.
The existing finite checked execution profiles keep their independent proofs.
"""
from __future__ import annotations

import ctypes
import fcntl
from hashlib import sha256
import os
import stat
import struct
import sys

from .elf_shared_abi import inspect_owned_shared_elf
from .native_mapping_identity import NativeMappingRejected

MAX_IMAGE_BYTES = 64 * 1024 * 1024
MAX_MAPS_BYTES = 16 * 1024 * 1024
_PAGE = 4096
_CHUNK = 1024 * 1024
_SCHEMA = "hepta.native.elf-loaded-image.v1"


def _require(condition, message):
    if not condition:
        raise NativeMappingRejected("E_NATIVE_MAPPING: " + message)


def _file_page_bytes(data, offset, count):
    # The final mmap page is zero beyond EOF. Other page padding still comes
    # from the exact image and is checked even when outside p_filesz.
    return data[offset:offset + count].ljust(count, b"\0")


def _page_hash(data, offset, count):
    result = sha256()
    for start in range(0, count, _CHUNK):
        result.update(_file_page_bytes(data, offset + start, min(_CHUNK, count - start)))
    return result.hexdigest()


def image_layout(data, exports):
    """Inspect exact supplied ELF bytes; do not load or reemit an image."""
    _require(type(data) is bytes and 64 <= len(data) <= MAX_IMAGE_BYTES,
             "bounded immutable ELF image required")
    _require(type(exports) is tuple and 1 <= len(exports) <= 128,
             "bounded resolved export set required")
    try:
        # Some existing callers resolve only one of several public exports.
        # Derive the complete bounded table from bytes for ABI inspection,
        # while granting invocation only to the caller's supplied subset.
        shoff = struct.unpack_from("<Q", data, 40)[0]
        shsize, shnum = struct.unpack_from("<HH", data, 58)
        _require(shsize == 64 and 1 <= shnum <= 4096
                 and shoff + 64 * shnum <= len(data), "bounded ELF sections required")
        sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + 64 * i) for i in range(shnum)]
        dyns = [s for s in sections if s[1] == 11]
        _require(len(dyns) == 1, "one complete dynamic symbol table required")
        dyn = dyns[0]
        _require(dyn[9] == 24 and 24 <= dyn[5] <= 24 * 65536 and dyn[5] % 24 == 0
                 and dyn[4] + dyn[5] <= len(data) and dyn[6] < len(sections),
                 "bounded dynamic symbol records required")
        strings = sections[dyn[6]]
        _require(strings[1] == 3 and strings[4] + strings[5] <= len(data),
                 "bounded dynamic string table required")
        public = []
        for at in range(dyn[4], dyn[4] + dyn[5], 24):
            nameoff, info, _other, shndx, _addr, _size = struct.unpack_from("<IBBHQQ", data, at)
            if not nameoff or not shndx or info >> 4 == 0:
                continue
            _require(nameoff < strings[5], "dynamic export name outside its table")
            start = strings[4] + nameoff
            end = data.find(b"\0", start, strings[4] + strings[5])
            _require(start < end <= start + 512, "bounded dynamic export name required")
            public.append(data[start:end].decode("ascii"))
        _require(len(public) == len(set(public)) and set(exports) <= set(public),
                 "resolved export subset differs from the actual ELF surface")
        inspect_owned_shared_elf(data, tuple(sorted(public)))
        phoff, shoff = struct.unpack_from("<QQ", data, 32)
        phnum, shnum = struct.unpack_from("<H", data, 56)[0], struct.unpack_from("<H", data, 60)[0]
        loads, executable = [], []
        for index in range(phnum):
            typ, flags, off, addr, _paddr, filesz, memsz, align = struct.unpack_from(
                "<IIQQQQQQ", data, phoff + 56 * index)
            if typ != 1:
                continue
            _require(filesz <= memsz and addr + memsz < 1 << 64
                     and align >= _PAGE and align & (align - 1) == 0
                     and off % _PAGE == addr % _PAGE,
                     "unsupported ordinary ELF load extent or alignment")
            if memsz == 0:
                # GNU ld emits an empty, page-aligned read-only PT_LOAD when
                # this image has no read-only data. It contributes no pages;
                # executable or partial-page empty loads remain unsupported.
                _require(flags in (4, 6) and off % _PAGE == 0 and addr % _PAGE == 0,
                         "unsupported empty ordinary ELF load segment")
                continue
            left, right = addr // _PAGE * _PAGE, (addr + memsz + _PAGE - 1) // _PAGE * _PAGE
            loads.append((left, right))
            if flags == 5:
                _require(0 < filesz == memsz, "executable zero-fill is outside the ordinary image profile")
                mapped_off = off // _PAGE * _PAGE
                _require(right - left <= MAX_IMAGE_BYTES + _PAGE,
                         "executable mapping exceeds the ordinary image bound")
                executable.append({"virtual_address": addr, "file_offset": off, "file_bytes": filesz,
                    "mapped_virtual_address": left, "mapped_file_offset": mapped_off,
                    "mapped_bytes": right - left,
                    "mapped_sha256": _page_hash(data, mapped_off, right - left)})
        _require(loads == sorted(loads) and all(a[1] <= b[0] for a, b in zip(loads, loads[1:])),
                 "ordinary ELF load pages overlap or are out of order")
        _require(executable and sum(x["mapped_bytes"] for x in executable) <= MAX_IMAGE_BYTES + 128 * _PAGE,
                 "complete executable page inventory exceeds its bound")
        sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + 64 * i) for i in range(shnum)]
        dyn = next(s for s in sections if s[1] == 11)
        strings = sections[dyn[6]]
        symbols = {}
        for at in range(dyn[4], dyn[4] + dyn[5], 24):
            nameoff, info, _other, shndx, addr, size = struct.unpack_from("<IBBHQQ", data, at)
            if not nameoff or not shndx or info >> 4 == 0:
                continue
            start = strings[4] + nameoff
            end = data.find(b"\0", start, strings[4] + strings[5])
            name = data[start:end].decode("ascii")
            if name not in exports:
                continue
            matches = [s for s in executable if s["virtual_address"] <= addr
                       and addr + size <= s["virtual_address"] + s["file_bytes"]]
            _require(len(matches) == 1 and name not in symbols,
                     "export has ambiguous executable file position")
            segment = matches[0]
            symbols[name] = {"virtual_address": addr,
                "file_offset": segment["file_offset"] + addr - segment["virtual_address"], "bytes": size}
        _require(set(symbols) == set(exports), "complete actual ELF exports required")
        return {"schema": "hepta.native.elf-load-layout.v1", "machine": 62, "page_bytes": _PAGE,
                "segments": executable, "exports": {name: symbols[name] for name in exports}}
    except NativeMappingRejected:
        raise
    except (ValueError, TypeError, IndexError, KeyError, StopIteration, struct.error, OverflowError) as error:
        raise NativeMappingRejected("E_NATIVE_MAPPING: unsupported or incomplete ordinary ELF layout") from error


def _map_records():
    with open("/proc/self/maps", "rb") as stream:
        raw = stream.read(MAX_MAPS_BYTES + 1)
    _require(len(raw) <= MAX_MAPS_BYTES, "kernel mapping inventory exceeds its bound")
    result = []
    for line in raw.splitlines():
        fields = line.split(None, 5)
        _require(len(fields) >= 5, "incomplete kernel mapping record")
        lower, upper = (int(x, 16) for x in fields[0].split(b"-"))
        major, minor = (int(x, 16) for x in fields[3].split(b":"))
        offset, inode = int(fields[2], 16), int(fields[4])
        permissions = fields[1].decode("ascii")
        _require(0 <= lower < upper < 1 << 64 and offset >= 0 and major >= 0 and minor >= 0 and inode >= 0
                 and len(permissions) == 4, "invalid kernel mapping interval")
        result.append((lower, upper, permissions, offset, major, minor, inode))
    _require(all(a[1] <= b[0] for a, b in zip(result, result[1:])), "unordered kernel mapping inventory")
    return result


def _check_ranges(layout, ranges):
    """Check complete coverage in both directions, including page padding."""
    segments = layout["segments"]
    _require(type(ranges) is list and 1 <= len(ranges) <= 1024, "bounded complete RX range inventory required")
    fields = {"virtual_address", "bytes", "file_offset", "permissions"}
    for row in ranges:
        _require(type(row) is dict and set(row) == fields
                 and all(type(row[k]) is int for k in ("virtual_address", "bytes", "file_offset"))
                 and row["virtual_address"] >= 0 and row["bytes"] > 0 and row["file_offset"] >= 0
                 and row["permissions"] == "r-xp", "malformed or writable executable range")
    _require(all(a["virtual_address"] + a["bytes"] <= b["virtual_address"]
                 for a, b in zip(ranges, ranges[1:])), "overlapping or unordered executable mappings")
    expected = [{"virtual_address": s["mapped_virtual_address"], "bytes": s["mapped_bytes"],
                 "file_offset": s["mapped_file_offset"], "permissions": "r-xp"} for s in segments]
    for source, target in ((expected, ranges), (ranges, expected)):
        for row in source:
            start, end = row["virtual_address"], row["virtual_address"] + row["bytes"]
            cursor = start
            for other in target:
                lo, hi = other["virtual_address"], other["virtual_address"] + other["bytes"]
                if hi <= start or lo >= end:
                    continue
                left, right = max(lo, start), min(hi, end)
                _require(left == cursor and right > left
                         and other["file_offset"] + left - lo == row["file_offset"] + left - start,
                         "RX mapping has a gap, extra bytes or a different file offset")
                cursor = right
            _require(cursor == end, "complete executable mapping evidence is missing")


def _image_ranges(layout, rows, bias, identity):
    selected = []
    for lo, hi, perms, off, major, minor, inode in rows:
        if (major, minor, inode) == identity and "x" in perms:
            selected.append({"virtual_address": lo - bias, "bytes": hi - lo,
                             "file_offset": off, "permissions": perms})
    _check_ranges(layout, selected)
    return selected


def observe_loaded_image(data, fd, symbols, *, memory_fd=None):
    """Observe actual current-process bytes while retaining the exact loader owner."""
    _require(sys.platform == "linux" and os.sysconf("SC_PAGE_SIZE") == _PAGE,
             "qualified Linux ELF page evidence required")
    _require(type(fd) is int and fd >= 0 and type(symbols) is dict,
             "owned sealed descriptor and explicit resolved exports required")
    layout = image_layout(data, tuple(sorted(symbols)))
    owned = memory = None
    try:
        owned = os.dup(fd)
        initial = os.fstat(owned)
        seals = fcntl.fcntl(owned, getattr(fcntl, "F_GET_SEALS", 1034))
        _require(stat.S_ISREG(initial.st_mode) and initial.st_size == len(data) and seals & 15 == 15,
                 "ordinary image is not an exact fully sealed file")
        for start in range(0, len(data), _CHUNK):
            part = data[start:start + _CHUNK]
            _require(os.pread(owned, len(part), start) == part, "sealed image bytes differ")
        addresses = {}
        for name, function in symbols.items():
            _require(isinstance(function, ctypes._CFuncPtr), "resolved entry is not a native function")
            address = ctypes.cast(function, ctypes.c_void_p).value
            _require(type(address) is int and address > 0, "resolved entry address is missing")
            addresses[name] = address
        biases = {address - layout["exports"][name]["virtual_address"] for name, address in addresses.items()}
        _require(len(biases) == 1, "resolved exports do not match their exact ELF positions")
        bias = biases.pop()
        _require(0 <= bias < 1 << 64 and bias % _PAGE == 0, "loaded image bias is unsupported")
        identity = (os.major(initial.st_dev), os.minor(initial.st_dev), initial.st_ino)
        ranges = _image_ranges(layout, _map_records(), bias, identity)
        if memory_fd is None:
            memory = os.open("/proc/self/mem", os.O_RDONLY | os.O_CLOEXEC)
        else:
            _require(type(memory_fd) is int and memory_fd >= 0, "owned self-memory descriptor required")
            memory = os.dup(memory_fd)
            _require(fcntl.fcntl(memory_fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC,
                     "self-memory descriptor must not survive exec")
        flags = fcntl.fcntl(memory, fcntl.F_GETFL)
        current, actual = os.stat("/proc/self/mem"), os.fstat(memory)
        _require(flags & os.O_ACCMODE == os.O_RDONLY and not flags & os.O_PATH
                 and fcntl.fcntl(memory, fcntl.F_GETFD) & fcntl.FD_CLOEXEC
                 and (current.st_dev, current.st_ino) == (actual.st_dev, actual.st_ino),
                 "memory observation is not this process's read-only procfs inode")
        for segment in layout["segments"]:
            start = bias + segment["mapped_virtual_address"]
            size, offset = segment["mapped_bytes"], segment["mapped_file_offset"]
            for part in range(0, size, _CHUNK):
                count = min(_CHUNK, size - part)
                loaded = os.pread(memory, count, start + part)
                _require(len(loaded) == count and loaded == _file_page_bytes(data, offset + part, count),
                         "actual complete executable page bytes differ from the final image")
        final = os.fstat(owned)
        _require((final.st_dev, final.st_ino, final.st_size) ==
                 (initial.st_dev, initial.st_ino, initial.st_size)
                 and fcntl.fcntl(owned, getattr(fcntl, "F_GET_SEALS", 1034)) == seals
                 and {name: ctypes.cast(fn, ctypes.c_void_p).value for name, fn in symbols.items()} == addresses
                 and _image_ranges(layout, _map_records(), bias, identity) == ranges,
                 "loaded image changed during its complete observation")
        return {"schema": _SCHEMA, "artifact_sha256": sha256(data).hexdigest(), "artifact_bytes": len(data),
                "worker_pid": os.getpid(), "device_major": identity[0], "device_minor": identity[1],
                "inode": identity[2], "seals": seals, "load_bias": bias, "layout": layout, "ranges": ranges,
                "exact_sealed_file_bytes_observed": True, "exact_live_executable_pages_observed": True,
                "semantic_validation_performed": False, "serialized_evidence_is_authority": False}
    except NativeMappingRejected:
        raise
    except (OSError, ValueError, TypeError, AttributeError, OverflowError) as error:
        raise NativeMappingRejected("E_NATIVE_MAPPING: complete loaded image could not be observed") from error
    finally:
        try:
            if memory is not None:
                os.close(memory)
        finally:
            if owned is not None:
                os.close(owned)


def check_loaded_image_observations(before, after, data, exports, worker_pid):
    """Consume both original child observations; never treat them as load authority."""
    layout = image_layout(data, tuple(sorted(exports)))
    fields = {"schema", "artifact_sha256", "artifact_bytes", "worker_pid", "device_major", "device_minor",
              "inode", "seals", "load_bias", "layout", "ranges", "exact_sealed_file_bytes_observed",
              "exact_live_executable_pages_observed", "semantic_validation_performed", "serialized_evidence_is_authority"}
    _require(type(before) is dict and type(after) is dict and set(before) == set(after) == fields
             and before == after, "both identical complete before/after load observations are required")
    _require(type(worker_pid) is int and worker_pid > 0
             and before["schema"] == _SCHEMA and before["artifact_sha256"] == sha256(data).hexdigest()
             and type(before["artifact_bytes"]) is int and before["artifact_bytes"] == len(data)
             and before["layout"] == layout
             and type(before["worker_pid"]) is int and before["worker_pid"] == worker_pid
             and all(type(before[k]) is int and before[k] >= 0 for k in
                     ("device_major", "device_minor", "inode", "seals", "load_bias"))
             and before["inode"] > 0 and before["seals"] & 15 == 15
             and before["load_bias"] < 1 << 64 and before["load_bias"] % _PAGE == 0
             and before["exact_sealed_file_bytes_observed"] is True
             and before["exact_live_executable_pages_observed"] is True
             and before["semantic_validation_performed"] is False
             and before["serialized_evidence_is_authority"] is False,
             "owned child load observations differ from the exact ordinary image")
    _check_ranges(layout, before["ranges"])
