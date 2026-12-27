"""Offline ZIP layout and exact ELF check for the Hepta arm64 WSP APK."""

from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import struct
import zipfile
import zlib

# The exact WSP library and 892-row fixture in the reviewed AAR.
CASES = "assets/org/hepta/wsp/cases.bin"
CASES_SHA256 = "7f599516ae10cdc627199b4b3c9558a4eb6c2d3c1f591038c7b721a520fc3330"
LIB = "lib/arm64-v8a/libhia_wsp.so"
LIB_SHA256 = "99e37884aefa5e299be5c9471781098df88f7e24905d0c6fd35fe3a8fcdaa8ed"
PAGE = 16384
MIB = 1024 * 1024
END = struct.Struct("<4s4H2IH")
LOCAL = struct.Struct("<4s5H3I2H")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def directory(raw):
    """Require one ordinary ZIP directory at its declared physical offset."""
    pos = raw.rfind(b"PK\x05\x06", max(0, len(raw) - END.size - 65535))
    require(pos >= 0 and pos + END.size <= len(raw), "missing ZIP end record")
    _, disk, start, here, count, size, offset, comment = END.unpack_from(raw, pos)
    require(
        disk == start == 0 and here == count and 1 <= count <= 16384,
        "expected one bounded directory on one disk",
    )
    require(
        pos + END.size + comment == len(raw)
        and offset + size == pos
        and size <= 8 * MIB,
        "incorrect ZIP directory bounds",
    )
    return count, offset


def validate_name(info):
    name = info.filename
    require(
        name == info.orig_filename
        and "\\" not in name
        and ":" not in name
        and not any(p in ("", ".", "..") for p in name.removesuffix("/").split("/")),
        "noncanonical ZIP name",
    )
    mode = stat.S_IFMT(info.external_attr >> 16)
    require(
        mode in (0, stat.S_IFDIR if info.is_dir() else stat.S_IFREG),
        "unexpected entry type",
    )
    require(
        info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
        and not info.flag_bits & ~0x080E,
        "unsupported ZIP method or flags",
    )
    if info.is_dir():
        require(info.file_size == 0, "directory contains data")
    elif name == LIB:
        require(
            info.compress_type == zipfile.ZIP_STORED, "native library must be stored"
        )
    else:
        require(
            not name.startswith("lib/") and not name.endswith(".so"),
            "unexpected native entry in single-library demo",
        )


def entry(raw, info, limit):
    """Check local metadata and payload against the central directory."""
    at = info.header_offset
    require(0 <= at <= limit - LOCAL.size, "local header overlap or offset")
    sig, _, flags, method, _, _, crc, packed, size, n, extra = LOCAL.unpack_from(
        raw, at
    )
    require(
        sig == b"PK\x03\x04"
        and flags == info.flag_bits
        and method == info.compress_type,
        "local header disagrees with directory",
    )
    start = at + LOCAL.size
    data = start + n + extra
    end = data + info.compress_size
    require(end <= limit, "ZIP entry overlap or bad payload offset")
    require(
        raw[start : start + n]
        == info.filename.encode("utf-8" if flags & 0x800 else "ascii"),
        "local filename disagrees with directory",
    )
    expected = info.CRC, info.compress_size, info.file_size
    if flags & 8:
        require(
            all(x in (0, y) for x, y in zip((crc, packed, size), expected)),
            "inconsistent local data descriptor fields",
        )
        descriptor = struct.pack("<3I", *expected)
        require(
            any(
                end + len(d) <= limit and raw.startswith(d, end)
                for d in (descriptor, b"PK\x07\x08" + descriptor)
            ),
            "invalid data descriptor",
        )
    else:
        require(
            (crc, packed, size) == expected,
            "local CRC or sizes disagree with directory",
        )
    payload = raw[data:end]
    if method == zipfile.ZIP_STORED:
        if not info.is_dir():
            alignment = PAGE if info.filename == LIB else 4
            require(
                data % alignment == 0,
                f"stored entry data requires {alignment}-byte alignment",
            )
    else:
        stream = zlib.decompressobj(-15)
        payload = stream.decompress(payload, info.file_size + 1)
        require(
            stream.eof and not stream.unused_data and not stream.unconsumed_tail,
            "invalid DEFLATE extent",
        )
    require(
        len(payload) == info.file_size and zlib.crc32(payload) == info.CRC,
        "entry size or CRC mismatch",
    )
    return data, payload


def check(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "regular APK file required")
    with path.open("rb") as source:
        raw = source.read(128 * MIB + 1)
    require(len(raw) <= 128 * MIB, "APK exceeds demo size limit")
    count, offset = directory(raw)
    with zipfile.ZipFile(BytesIO(raw)) as apk:
        items = sorted(apk.infolist(), key=lambda i: i.header_offset)
        require(
            len(items) == count and apk.start_dir == offset,
            "directory count or offset mismatch",
        )
    names = {i.filename.removesuffix("/") for i in items}
    require(len(names) == count, "duplicate ZIP name")
    require(
        {LIB, CASES, "AndroidManifest.xml", "classes.dex"}
        <= {i.filename for i in items},
        "missing WSP fixture, arm64 library, manifest or primary DEX",
    )
    require(
        sum(i.file_size for i in items) <= 256 * MIB,
        "expanded APK exceeds demo size limit",
    )
    for index, info in enumerate(items):
        validate_name(info)
        require(info.file_size <= 32 * MIB, "entry exceeds demo size limit")
        limit = items[index + 1].header_offset if index + 1 < count else offset
        data, content = entry(raw, info, limit)
        if info.filename == LIB:
            require(
                sha256(content).hexdigest() == LIB_SHA256, "different HIA library bytes"
            )
            library_offset = data
        elif info.filename == CASES:
            require(sha256(content).hexdigest() == CASES_SHA256, "different WSP asset")
        elif info.filename == "AndroidManifest.xml":
            require(
                content.startswith(b"\x03\x00\x08\x00")
                and content[4:8] == struct.pack("<I", len(content)),
                "expected binary XML header",
            )
        elif info.filename == "classes.dex":
            require(
                content.startswith(b"dex\n")
                and content[4:7].isdigit()
                and content[7:8] == b"\0",
                "expected DEX header",
            )
    return {
        "schema": "hepta.wsp-apk-layout.v1",
        "fixture_sha256": CASES_SHA256,
        "apk_sha256": sha256(raw).hexdigest(),
        "zip_entries": count,
        "library": LIB,
        "library_sha256": LIB_SHA256,
        "library_offset": library_offset,
        "alignment_bytes": PAGE,
        "zip_layout_checked": True,
        "signature_checked": False,
        "android_execution": False,
        "manifest_semantics_checked": False,
        "dex_semantics_checked": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    try:
        result = check(parser.parse_args().apk)
    except (
        OSError,
        ValueError,
        zipfile.BadZipFile,
        struct.error,
        zlib.error,
        NotImplementedError,
    ) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))
