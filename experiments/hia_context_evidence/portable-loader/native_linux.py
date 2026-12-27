"""Load only the reviewed Linux weighted artifact, with an explicit --run."""
import _ctypes
import argparse
import ctypes as c
import fcntl
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "six-targets"
if not INPUT.is_dir():
    INPUT = HERE.parent / "release-evidence" / "six-targets"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
RECORD = "5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
BUNDLE = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"
OBJECT = "33633e17df5689d8999dfd7551f2305e5c3c0a7bf2cd234d9b962a4e68d3d4ed"
SHARED = "84868000076412a990dbd2b0978906d01d7a93a493dce20153e4d3a5431a21e2"
WINDOWS_ROWS = "e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5"
TARGET = "x86_64-unknown-linux-gnu"
LIB = "libhia_weighted.so"
LINK = ("-shared", "--build-id=none", "-soname", LIB, "-z", "noexecstack",
        "-z", "relro", "-z", "now", "-z", "defs", "-o", LIB, "weighted.o", "-lc")
ENTRY = 0x10de
MASK = (1 << 64) - 1
PAGES = ((0, 4096, "r--p", 0), (4096, 4096, "r-xp", 4096), (8192, 4096, "r--p", 8192))
# Linux x86-64 UAPI constants, including for CPython builds lacking header names.
ADD_SEALS = getattr(fcntl, "F_ADD_SEALS", 1033)
GET_SEALS = getattr(fcntl, "F_GET_SEALS", 1034)
SEALS = 0x1 | 0x2 | 0x4 | 0x8  # SEAL, SHRINK, GROW, WRITE


def digest(data):
    return sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inputs():
    record, bundle = [(INPUT / name).read_bytes() for name in ("six.json", "weighted-five.zip")]
    require(digest(record) == RECORD and digest(bundle) == BUNDLE, "unexpected six-target input")
    receipt = json.loads(record)
    require(receipt["hepta"] == "3f622aba742181d329ff87e59e1868bad097c658",
            "unexpected primary checkout")
    with ZipFile(BytesIO(bundle)) as z:
        require(z.read("source.hepta") == (INPUT / "weighted.hepta").read_bytes()
                and digest(z.read("source.hepta")) == receipt["source_sha256"] == SOURCE
                and digest(z.read("program.core.hepta")) == receipt["core_sha256"] == CORE,
                "source or Core mismatch")
        obj = z.read(TARGET + ".o")
        require(digest(obj) == receipt["targets"][TARGET]["sha256"] == OBJECT, "wrong HIA object")
    rows = []
    for row in receipt["five_target_emulation"]["matched_cases"]:
        x, gain, bias, charge = row["arguments"]
        require((x*gain + bias - charge) & MASK == row["result"], "bad retained result")
        rows.append((x, gain, bias, charge))
    require(len(rows) == 43, "retained case count")
    edges = (0, 1, 2, 2**63-1, 2**63, 2**63+1, MASK-1, MASK)
    rows.extend(product(edges, repeat=4))
    return obj, rows


def inspect(obj, shared):
    """Bind the wrapper, body, PLT and eager libc slot in this one ELF layout."""
    require(digest(obj) == OBJECT and len(shared) == 13656, "wrong subject")
    require(shared[:6] == b"\x7fELF\x02\x01" and
            struct.unpack_from("<HHIQQ", shared, 16) == (3, 62, 1, 0, 64)
            and struct.unpack_from("<HH", shared, 54) == (56, 7), "ELF64 header mismatch")
    ph = [struct.unpack_from("<II6Q", shared, 64+56*i) for i in range(7)]
    require([(p[0], p[1]) for p in ph] == [(1,4),(1,5),(1,4),(1,6),(2,6),
            (0x6474e551,6),(0x6474e552,4)] and ph[1][2:7] == (4096,4096,4096,309,309),
            "segment permissions or code extent")
    require(struct.unpack_from("<QQq", shared, 0x298) == (0x2ff8, (1<<32)|7, 0)
            and struct.unpack_from("<IBBHQQ", shared, 0x220)[1:] == (18,0,8,ENTRY,87),
            "unexpected export or JUMP_SLOT")
    # The pinned ET_REL contains two x86-64 PLT32 addends, each -4.
    text = bytearray(obj[64:64+277])
    for index, (at, target, symbol) in enumerate(((0xb8,0x1010,4),(0x108,0x1020,2))):
        require(struct.unpack_from("<QQq", obj, 0x158 + index*24) == (at, (symbol<<32)|4, -4)
                and text[at-1:at+4] == b"\xe8" + bytes(4), "unexpected call relocation")
        struct.pack_into("<i", text, at, target - (0x1020 + at + 4))
    require(shared[0x1020:0x1135] == text, "linked body or wrapper changed")
    require(digest(shared) == SHARED, "unreviewed shared image")


def link(obj):
    require(type(obj) is bytes and digest(obj) == OBJECT, "only pinned HIA object accepted")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "weighted.o").write_bytes(obj)
        subprocess.run(["ld", *LINK], cwd=root, check=True, timeout=15,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
        shared = (root / LIB).read_bytes()
    inspect(obj, shared)
    return shared


def mappings(fd, base):
    st = os.fstat(fd)
    expected = (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino)
    pages = []
    for line in Path("/proc/self/maps").read_bytes().splitlines():
        addresses, perms, offset, device, inode, *_ = line.split()
        major, minor = device.split(b":")
        if (int(major,16), int(minor,16), int(inode)) == expected:
            start, end = [int(a,16) for a in addresses.split(b"-")]
            pages.append((start-base, end-start, perms.decode("ascii"), int(offset,16)))
    return tuple(pages)


def check_live(fd, base, shared):
    require(fcntl.fcntl(fd, GET_SEALS) & SEALS == SEALS
            and os.pread(fd, len(shared)+1, 0) == shared, "file changed")
    require(mappings(fd, base) == PAGES, "unexpected inode, offset or runtime permissions")
    require(c.string_at(base+4096, 309) == shared[0x1000:0x1135], "live executable bytes changed")
    abort = c.cast(c.CDLL(None).abort, c.c_void_p).value
    require(c.c_void_p.from_address(base+0x2ff8).value == abort, "unresolved libc abort slot")


def _native(shared, rows):
    """The only loader input is a sealed copy of the exact reviewed local link."""
    require(type(shared) is bytes and digest(shared) == SHARED, "loader refuses other bytes")
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site
            and platform.system() == "Linux" and platform.machine() == "x86_64"
            and platform.libc_ver()[0] == "glibc" and os.sysconf("SC_PAGESIZE") == 4096
            and not any(k.startswith("LD_") for k in os.environ), "require clean Linux x86-64 -I -S -B")
    fd = os.memfd_create("hia-weighted", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        require(os.write(fd, shared) == len(shared), "short memfd write")
        fcntl.fcntl(fd, ADD_SEALS, SEALS)
        require(fcntl.fcntl(fd, GET_SEALS) & SEALS == SEALS
                and os.pread(fd, len(shared)+1, 0) == shared, "unsealed or incomplete image")
        library = c.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_NOW | os.RTLD_LOCAL)
        try:
            call = library.weighted
            call.argtypes, call.restype = [c.c_uint64]*4, c.c_uint64
            base = c.cast(call, c.c_void_p).value - ENTRY
            check_live(fd, base, shared)
            packed = bytearray()
            for x, gain, bias, charge in rows:
                actual = call(x, gain, bias, charge)
                require(actual == (x*gain + bias - charge) % (1 << 64), "native result mismatch")
                packed.extend(struct.pack("<5Q", x, gain, bias, charge, actual))
            require(call(7,6,9,2) == 49 and call(7,6,2,9) == 35, "argument order control")
            require(len(rows) == 4139 and digest(packed) == WINDOWS_ROWS,
                    "Linux packed rows differ from Windows simulation")
            check_live(fd, base, shared)
        finally:
            _ctypes.dlclose(library._handle)
        require(not mappings(fd, base), "image still mapped after dlclose")
    finally:
        os.close(fd)
    return {"matched": len(rows), "retained": 43, "edge_grid": 4096, "distinct": len(set(rows)),
            "packed_sha256": digest(packed), "matches_windows_emulation_digest": True,
            "extra_controls": {"normal": 49, "last_two_swapped": 35},
            "sealed_image": True, "verified_before_and_after": True, "unmapped": True,
            "runtime_pages": PAGES, "resolved_import": "abort", "libc": platform.libc_ver()}


def run(execute=False):
    obj, rows = inputs()
    shared = link(obj)
    require(shared == link(obj), "repeat link changed")
    return {"schema": "hia.weighted.linux-native-loader.v1", "target": TARGET,
            "primary_hepta": "3f622aba742181d329ff87e59e1868bad097c658",
            "native_execution": execute,
            "source_sha256": SOURCE, "core_sha256": CORE, "object_sha256": OBJECT,
            "bundle_sha256": BUNDLE, "receipt_sha256": RECORD, "link_arguments": LINK,
            "shared_sha256": digest(shared), "shared_bytes": len(shared),
            "live_subject_rx_sha256": digest(shared[0x1000:0x1135]),
            "entry_symbol": "weighted", "entry_rva": ENTRY,
            "execution": _native(shared, rows) if execute else None,
            "windows_native": False, "mobile_device_execution": False, "network_test": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="explicitly load and call the pinned ELF")
    print(json.dumps(run(parser.parse_args().run), sort_keys=True, indent=2))
