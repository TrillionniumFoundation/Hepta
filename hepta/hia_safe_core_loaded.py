"""Bind supplied Safe Core ELF bytes to a live, sealed executable mapping.

This observes the exact loaded entry and executable bytes, including private
copy-on-write changes invisible to a sealed file hash. It does not run code,
consume a serialized proof receipt, grant execution authority or prove the
Python checker, complete ISA, libc implementation or a hostile host sound.
The caller owns and retains its dlopen reference and descriptor throughout.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import os
import sys

from .hia_safe_core_elf import _ELF, bind_final_artifact
from .hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from .hia_safe_core_selfhost_elf import (SELFHOST_SCALAR_LAYOUT, SELFHOST_CURRENT_SCALAR_LAYOUT,
    bind_selfhost_scalar_artifact, bind_current_selfhost_scalar_artifact)
from .native_mapping_identity import verify_loaded_symbols

MAX_INPUT_BYTES = 8 * 1024 * 1024
MAX_MAPS_BYTES = 16 * 1024 * 1024


class SafeCoreLoadedRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise SafeCoreLoadedRejected("E_HIA_SAFE_CORE_LOADED: " + message)


def _executable_ranges(start, size, file_offset, mapping):
    """Require full continuous RX coverage, with the exact file offset at each byte."""
    with open("/proc/self/maps", "rb") as stream:
        data = stream.read(MAX_MAPS_BYTES + 1)
    require(len(data) <= MAX_MAPS_BYTES, "kernel mapping inventory exceeds its bound")
    end, cursor, ranges = start + size, start, []
    for line in data.splitlines():
        fields = line.split(None, 5)
        require(len(fields) >= 5, "incomplete kernel mapping record")
        lower, upper = (int(value, 16) for value in fields[0].split(b"-"))
        if upper <= start or lower >= end:
            continue
        left, right = max(lower, start), min(upper, end)
        major, minor = (int(value, 16) for value in fields[3].split(b":"))
        offset, inode = int(fields[2], 16), int(fields[4], 10)
        require(left == cursor and right > left and fields[1] == b"r-xp",
                "executable range has a gap, overlap or unexpected permissions")
        require((major, minor, inode) == (mapping["device_major"], mapping["device_minor"], mapping["inode"])
                and offset + left - lower == file_offset + left - start,
                "executable range maps different file bytes")
        ranges.append({"start_offset": left - start, "bytes": right - left,
                       "file_offset": offset + left - lower, "permissions": "r-xp"})
        cursor = right
    require(cursor == end, "executable range lacks complete kernel mapping evidence")
    return ranges


def bind_loaded_safe_core_artifact(object_bytes, final_bytes, export, fd, entry, *, artifact_layout=None,
                                   memory_fd=None):
    """Observe supplied object/final ELF, sealed file, entry and actual RX bytes.

    Run the independent Safe Core semantic checker before loading any candidate.
    Then call this binding check before invoking the entry. The returned evidence
    must name the same exact object/final bytes as that fresh checker result.
    This function does not load the image or call the entry itself. Like the
    checker, it assumes a conforming sequential host and the selected profile's
    external contracts; it cannot constrain later host changes. A nondumpable
    child may retain an earlier opened read-only descriptor for its own memory;
    the descriptor must match the current process procfs inode and stays owned
    by that child. No arbitrary process or writable memory handle is admitted.
    The new leaf
    layout must be explicitly selected and has no imported-call contract.
    """
    require(sys.platform == "linux", "Linux kernel mapping evidence is required")
    require(type(fd) is int and fd >= 0, "an owned sealed descriptor is required")
    require(type(export) is str and 0 < len(export) <= 512, "an explicit bounded export name is required")
    require(type(object_bytes) is bytes and type(final_bytes) is bytes
            and 0 < len(object_bytes) <= MAX_INPUT_BYTES and 0 < len(final_bytes) <= MAX_INPUT_BYTES,
            "bounded immutable object and final bytes are required")
    require(artifact_layout is None or type(artifact_layout) is str and
            artifact_layout in {LEAF_LAYOUT, SELFHOST_SCALAR_LAYOUT, SELFHOST_CURRENT_SCALAR_LAYOUT},
            "unknown loaded-artifact layout")
    binder = (bind_current_selfhost_scalar_artifact if artifact_layout == SELFHOST_CURRENT_SCALAR_LAYOUT else
              bind_selfhost_scalar_artifact if artifact_layout == SELFHOST_SCALAR_LAYOUT else
              bind_scalar_leaf_artifact if artifact_layout == LEAF_LAYOUT else bind_final_artifact)
    bound = binder(object_bytes, final_bytes, export)
    expected = bound["binding"]
    owned = None
    memory = None
    try:
        # Own a duplicate while observing; never close the caller's descriptor.
        owned = os.dup(fd)
        mapping = verify_loaded_symbols(owned, {export: entry})
        require(mapping["file_bytes"] == len(final_bytes), "sealed image extent differs")
        offset = 0
        while offset < len(final_bytes):
            chunk = os.pread(owned, min(1024 * 1024, len(final_bytes) - offset), offset)
            require(chunk and chunk == final_bytes[offset:offset + len(chunk)], "sealed image bytes differ")
            offset += len(chunk)
        entry_offset = expected["linked_text_file_offset"] + expected["entry_offset"]
        require(mapping["symbols"][export]["file_offset"] == entry_offset,
                "resolved symbol is not the checked ELF entry offset")
        elf = _ELF(final_bytes, 3)
        segments = [segment for segment in elf.segments if segment["type"] == 1 and segment["flags"] & 1]
        require(len(segments) == 1, "expected one checked executable segment")
        segment = segments[0]
        require(0 < segment["filesz"] <= 65536 + 32, "executable byte range exceeds Safe Core")
        address = ctypes.cast(entry, ctypes.c_void_p).value
        bias = address - expected["linked_text_vaddr"] - expected["entry_offset"]
        start = bias + segment["addr"]
        ranges = _executable_ranges(start, segment["filesz"], segment["offset"], mapping)
        # Reading /proc/self/mem returns an error/short read for unavailable
        # memory instead of dereferencing an unverified pointer in Python.
        if memory_fd is None:
            memory = os.open("/proc/self/mem", os.O_RDONLY | os.O_CLOEXEC)
        else:
            import fcntl
            require(type(memory_fd) is int and memory_fd >= 0,
                    "an owned current-process memory descriptor is required")
            # Own the exact descriptor before inspecting its access mode or
            # target; a caller's numeric fd may otherwise be closed and reused.
            memory = os.dup(memory_fd)
            flags = fcntl.fcntl(memory, fcntl.F_GETFL)
            current, owned_memory = os.stat("/proc/self/mem"), os.fstat(memory)
            require(flags & os.O_ACCMODE == os.O_RDONLY and not flags & os.O_PATH
                    and fcntl.fcntl(memory, fcntl.F_GETFD) & fcntl.FD_CLOEXEC
                    and fcntl.fcntl(memory_fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC
                    and (owned_memory.st_dev, owned_memory.st_ino) == (current.st_dev, current.st_ino),
                    "memory descriptor is not the current process read-only procfs inode")
        loaded = os.pread(memory, segment["filesz"], start)
        source = final_bytes[segment["offset"]:segment["offset"] + segment["filesz"]]
        require(len(loaded) == segment["filesz"] and loaded == source,
                "actual executable mapping bytes differ from the checked final image")
        require(mapping == verify_loaded_symbols(owned, {export: entry})
                and ranges == _executable_ranges(start, segment["filesz"], segment["offset"], mapping),
                "loaded mapping changed during observation")
        return {"schema": "hepta.hia.safe-core-loaded-binding.v1", "image_binding": expected,
                "loaded_mapping": mapping, "executable_ranges": ranges,
                "loaded_executable_sha256": sha256(loaded).hexdigest(),
                "loaded_executable_bytes": len(loaded), "entry_file_offset": entry_offset,
                "exact_sealed_file_bytes_observed": True, "exact_live_executable_bytes_observed": True,
                "semantic_validation_performed": False, "native_function_invoked": False,
                "whole_language_soundness_proved": False, "serialized_evidence_is_authority": False}
    except SafeCoreLoadedRejected:
        raise
    except (OSError, TypeError, ValueError, OverflowError) as error:
        raise SafeCoreLoadedRejected("E_HIA_SAFE_CORE_LOADED: loaded-image binding could not be established") from error
    finally:
        try:
            if memory is not None:
                os.close(memory)
        finally:
            if owned is not None:
                os.close(owned)
