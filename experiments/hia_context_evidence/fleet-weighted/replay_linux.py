"""Reconstruct and optionally run only the pinned x86-64 weighted subject."""
import _ctypes
import ctypes as c
import fcntl
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
import os
import struct
import sys
from zipfile import ZipFile

SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
ZIP = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"
OBJECT = "33633e17df5689d8999dfd7551f2305e5c3c0a7bf2cd234d9b962a4e68d3d4ed"
TEXT = "38c235eb1b976de6826a22d7a9aa1a3d41ffef99ced5ed7b16439bfc650a3994"
RX = "6e13f5f0b44105e37331dabd3607d100f4b5a289f3a7b4ad345e9ee7f7d096f6"
SHARED = "07cf922dc23435df2d81b769cd0c486801f538a3d8b53f71520788e1fd016246"
PACKED = "e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5"
TARGET = "x86_64-unknown-linux-gnu"
ENTRY = 0x10de
PAGES = [(0, 4096, "r--p", 0), (4096, 4096, "r-xp", 4096), (8192, 4096, "r--p", 8192)]
# Linux x86-64 UAPI. Seal, shrink, grow, write.
ADD, GET, SEALS = 1033, 1034, 15


def digest(b):
    return sha256(b).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def subject(raw):
    need(len(raw) == 17847 and digest(raw) == ZIP, "expected fixed ZIP")
    with ZipFile(BytesIO(raw)) as z:
        need(digest(z.read("source.hepta")) == SOURCE and
             digest(z.read("program.core.hepta")) == CORE, "source or Core")
        obj = z.read(TARGET + ".o")
    need(digest(obj) == OBJECT, "object identity")
    return obj


def relocate(obj):
    need(type(obj) is bytes and digest(obj) == OBJECT, "object identity")
    def unpack(fmt, off):
        return struct.unpack_from("<"+fmt, obj, off)
    text = bytearray(obj[64:341])
    need(digest(text) == TEXT and obj[0x200:0x222] == b"\0__hia_native_fn_0\0abort\0weighted\0"
         and [unpack("IBBHQQ", 0x188+24*i) for i in (2, 3, 4)] ==
         [(1,2,2,1,0,190), (25,18,0,1,190,87), (19,16,0,0,0,0)], "text or symbol")
    # Only these two R_X86_64_PLT32 calls. S + A - P for abort@plt, then local body.
    for i, (at, sym, dest) in enumerate(((184, 4, 0x1010), (264, 2, 0x1020))):
        need(unpack("QQq", 0x158+24*i) == (at, (sym<<32)|4, -4)
             and text[at-1:at+4] == b"\xe8"+bytes(4), "unexpected relocation")
        struct.pack_into("<i", text, at, dest-4-(0x1020+at))
    return text


def fixed_link(obj):
    """One exact stripped GNU ld image. No additional object, address or symbol inputs."""
    body = relocate(obj)
    a = bytearray(13072)
    def put(offset, fmt, *args):
        struct.pack_into("<"+fmt, a, offset, *args)
    put(0, "16sHHI3QI6H", b"\x7fELF\2\1\1", 3,62,1,0,64,0x3050,0,64,56,7,64,11,10)
    headers = [(1,4,0,632,4096), (1,5,4096,309,4096), (1,4,8192,0,4096),
               (1,6,0x2ec0,320,4096), (2,6,0x2ec0,288,8), (0x6474e551,6,0,0,16),
               (0x6474e552,4,0x2ec0,320,1)]
    for i, (typ, prot, off, size, align) in enumerate(headers):
        put(64+56*i, "II6Q", typ, prot, off, off, off, size, size, align)
    put(0x1c8, "4IQ3I", 2,2,1,6,0x0840000000000000,2,0,0xa977bef7)
    put(0x208, "IBBHQQ", 10,16,0,0,0,0)
    put(0x220, "IBBHQQ", 1,18,0,6,ENTRY,87)
    put(0x238, "35s", b"\0weighted\0abort\0libhia_weighted.so\0")
    put(0x260, "QQq", 0x2ff8,(1<<32)|7,0)
    # GNU ld's two PLT entries. Only the unversioned abort slot is imported.
    a[4096:4128] = bytes.fromhex("ff35e21f0000ff25e41f00000f1f4000ff25e21f00006800000000e9e0ffffff")
    a[4128:4405] = body
    dynamic = [(14,16),(0x6ffffef5,0x1c8),(5,0x238),(6,0x1f0),(10,35),(11,24),
               (3,0x2fe0),(2,24),(20,7),(23,0x260),(30,8),(0x6ffffffb,1)]
    for i, pair in enumerate(dynamic):
        put(0x2ec0+16*i, "QQ", *pair)
    put(0x2fe0, "4Q", 0x2ec0,0,0,0x1016)
    put(0x3000, "77s", b"\0.shstrtab\0.gnu.hash\0.dynsym\0.dynstr\0.rela.plt\0.text\0.eh_frame\0.dynamic\0.got\0")
    sections = [(11,0x6ffffff6,2,456,36,2,0,8,0), (21,11,2,496,72,3,1,8,24),
                (29,3,2,568,35,0,0,1,0), (37,4,66,608,24,2,9,8,24),
                (42,1,6,4096,32,0,0,16,16), (47,1,6,4128,277,0,0,16,0),
                (53,1,2,8192,0,0,0,8,0), (63,6,3,11968,288,3,0,8,16),
                (72,1,3,12256,32,0,0,8,8), (1,3,0,12288,77,0,0,1,0)]
    for i, (s, t, flags, off, *rest) in enumerate(sections, 1):
        put(0x3050+64*i, "II4QIIQQ", s,t,flags,off if flags else 0,off,*rest)
    need(digest(a[4096:4405]) == RX and digest(a) == SHARED, "fixed link identity")
    return bytes(a)


def trials(call):
    h, m = 1<<63, (1<<64)-1
    rows = [(v,)*4 for v in (0, 1, m)]
    for i in range(4):
        rows.extend((1,)*i+(v,)+(1,)*(3-i) for v in (m, h))
    for n in range(32):
        rows.append(tuple(int.from_bytes(sha256(f"hia-case-{n}-{i}".encode()).digest()[:8],
                                         "little") for i in range(4)))
    rows.extend(product((0, 1, 2, h-1, h, h+1, m-1, m), repeat=4))
    packed = sha256()
    for i, (x, g, b, c_) in enumerate(rows):
        got = call(x, g, b, c_)
        need(got == (x*g+b-c_) % (1<<64), "result mismatch at row %d" % i)
        packed.update(struct.pack("<5Q", x, g, b, c_, got))
    controls = [call(7,6,9,2), call(7,6,2,9)]
    need(controls == [49,35] and len(rows) == 4139 and len(set(rows)) == 4128
         and packed.hexdigest() == PACKED, "counts, controls or digest")
    return dict(matched=len(rows), distinct=len(set(rows)), packed_sha256=packed.hexdigest(),
                extra_controls=controls)


def pages(fd, base):
    f = os.fstat(fd)
    found = []
    with open("/proc/self/maps", "rb") as maps:
        for line in maps:
            bounds, prot, off, device, ino, *_ = line.split()
            if (int(ino) == f.st_ino and tuple(int(x, 16) for x in device.split(b":"))
                    == (os.major(f.st_dev), os.minor(f.st_dev))):
                start, end = (int(x, 16) for x in bounds.split(b"-"))
                found.append((start-base, end-start, prot.decode("ascii"), int(off,16)))
    return found


def sealed(fd, image):
    need(fcntl.fcntl(fd, GET) & SEALS == SEALS and os.pread(fd, len(image)+1, 0) == image,
         "unsealed or changed image")


def live(fd, image, base):
    sealed(fd, image)
    need(pages(fd, base) == PAGES, "unexpected mapping")
    need(c.string_at(base+4096, 309) == image[4096:4405], "changed RX bytes")
    need(c.c_void_p.from_address(base+0x2ff8).value == c.cast(c.CDLL(None).abort,c.c_void_p).value,
         "abort relocation")


def execute(image):
    need(type(image) is bytes and digest(image) == SHARED, "only the reviewed link")
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
         and os.uname().machine == "x86_64" and c.sizeof(c.c_void_p) == 8
         and os.sysconf("SC_PAGESIZE") == 4096 and hasattr(os, "memfd_create")
         and not any(k.startswith("LD_") and v for k, v in os.environ.items()),
         "require Linux x86-64, 4 KiB, memfd, -I -B and clean loader environment")
    fd = os.memfd_create("hia-weighted", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        need(os.write(fd, image) == len(image), "short write")
        fcntl.fcntl(fd, ADD, SEALS)
        sealed(fd, image)
        lib = c.CDLL("/proc/self/fd/%d" % fd, mode=os.RTLD_LOCAL | os.RTLD_NOW)
        try:
            fn = lib.weighted
            fn.argtypes, fn.restype = [c.c_uint64]*4, c.c_uint64
            base = c.cast(fn, c.c_void_p).value - ENTRY
            live(fd, image, base)
            result = trials(fn)
            live(fd, image, base)
        finally:
            _ctypes.dlclose(lib._handle)
        remaining = pages(fd, base)
        need(remaining in ([], PAGES), "unexpected mapping after dlclose")
    finally:
        os.close(fd)
    return dict(result, runtime_pages=PAGES, verified_before_after=True, sealed=True,
                resolved_import="abort", unmapped_after_dlclose=not remaining,
                python=sys.version.split()[0])


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.argv[1:] in ([], ["--run"]),
         "use python3 -I -B with optional --run")
    image = fixed_link(subject(sys.stdin.buffer.read(17848)))
    run = bool(sys.argv[1:])
    return dict(schema="hia.weighted.linux-fixed.v1", ok=True, target=TARGET, source_sha256=SOURCE,
                core_sha256=CORE, verified_zip_sha256=ZIP, object_sha256=OBJECT, text_sha256=TEXT,
                linked_rx_sha256=RX, shared_sha256=digest(image), expected_rows_sha256=PACKED,
                native_execution=run, execution=execute(image) if run else None)


if __name__ == "__main__":
    try:
        print(json.dumps(main(), sort_keys=True))
    except Exception as exc:
        reason = str(exc) if type(exc) is ValueError else type(exc).__name__
        print(json.dumps({"ok": False, "error": reason}))
        sys.exit(1)
