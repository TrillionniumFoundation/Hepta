"""Verify the fixed Mach-O from stdin. Pass --run on an arm64 Mac to link and call it."""
import base64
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
import tempfile
from zipfile import ZipFile

SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
ZIP = "a5423c36b8d09df8de6a25e51a07ee9a677fdb1f85f55b3e505a0358ceccf7d7"
OBJ = "ad4280073362ff0cb1c2a1e86c10dd76d4eeea03a0e1e0f20943419658359505"
TEXT = "81cd876eaebff8f713b0365efd0da3b36b4f9c3a9fd564325511a2800737c11e"
PACKED = "e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5"
TARGET = "arm64-apple-macos13"
LINK = ["-arch", "arm64", "-mmacosx-version-min=13.0", "-std=c11", "-O2", "-g0",
        "caller.c", "weighted.o", "-o", "check"]
CALLER = b"""#include <stdint.h>
#include <stdio.h>
extern uint64_t weighted(uint64_t, uint64_t, uint64_t, uint64_t);
static int report_text(void) {
    return fwrite((const void *)(uintptr_t)&weighted, 1, 164, stdout) == 164;
}
int main(void) {
    if (!report_text()) return 1;
    for (unsigned i = 0; i < 4141; ++i) {
        uint64_t a[4];
        if (fread(a, sizeof a, 1, stdin) != 1) return 2;
        uint64_t r = weighted(a[0], a[1], a[2], a[3]);
        if (fwrite(&r, sizeof r, 1, stdout) != 1) return 3;
    }
    return report_text() && fflush(stdout) == 0 ? 0 : 4;
}
"""


def digest(data):
    return sha256(data).hexdigest()


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def subject(raw):
    if len(raw) in (688, 689, 690):
        try:
            raw = base64.b64decode(raw.rstrip(b"\r\n"), validate=True)
        except ValueError:
            raise ValueError("invalid object encoding") from None
    bundled = digest(raw) == ZIP
    if bundled:
        with ZipFile(BytesIO(raw)) as z:
            need(digest(z.read("source.hepta")) == SOURCE and
                 digest(z.read("program.core.hepta")) == CORE, "wrong source or Core")
            raw = z.read(TARGET + ".o")
    need(len(raw) == 515 and digest(raw) == OBJ, "wrong object or archive")
    need(struct.unpack_from("<4I", raw) == (0xfeedfacf, 0x100000c, 0, 1)
         and struct.unpack_from("<6I", raw, 184) == (0x32, 24, 1, 13 << 16, 0, 0)
         and struct.unpack_from("<IBBHQ", raw, 488) == (1, 15, 1, 0, 0)
         and raw[504:] == b"\0_weighted\0" and digest(raw[320:484]) == TEXT,
         "wrong arm64 macOS entry")
    return raw, bundled


def cases():
    h, m = 1 << 63, (1 << 64) - 1
    rows = [(x,) * 4 for x in (0, 1, m)]
    for i in range(4):
        for x in (m, h):
            rows.append((1,) * i + (x,) + (1,) * (3-i))
    for n in range(32):
        rows.append(tuple(int.from_bytes(sha256(f"hia-case-{n}-{i}".encode()).digest()[:8],
                                         "little") for i in range(4)))
    rows.extend(product((0, 1, 2, h-1, h, h+1, m-1, m), repeat=4))
    need(len(rows) == 4139 and len(set(rows)) == 4128, "wrong cases")
    return rows + [(7, 6, 9, 2), (7, 6, 2, 9)]


def compare(rows, values):
    need(len(rows) == len(values) == 4141 and values[-2:] == (49, 35), "argument control")
    packed = sha256()
    for i, ((x, g, b, c), got) in enumerate(zip(rows, values)):
        need(got == (x*g + b - c) % (1 << 64), "wrong result at row %d" % i)
        if i < 4139:
            packed.update(struct.pack("<5Q", x, g, b, c, got))
    need(packed.hexdigest() == PACKED, "wrong row digest")
    return packed.hexdigest()


def linked_offset(image):
    """Check a thin clang executable, independent of SDK-specific file offsets."""
    def read(fmt, pos):
        return struct.unpack_from("<" + fmt, image, pos)
    magic, cpu, sub, kind, count, size = read("6I", 0)
    need((magic, cpu, sub, kind) == (0xfeedfacf, 0x100000c, 0, 2), "not arm64 executable")
    at, index, text, symbols, version = 32, 0, [], [], []
    for _ in range(count):
        cmd, n = read("2I", at)
        need(8 <= n <= len(image)-at, "bad load command")
        if cmd == 0x19:  # LC_SEGMENT_64
            seg, base, _, start, length, _, prot, total = read("16s4Q3I", at+8)
            need(72+80*total == n and prot & 6 != 6, "bad or W+X segment")
            for j in range(total):
                index += 1
                name, owner, addr, extent, off = read("16s16sQQI", at+72+j*80)
                if name.rstrip(b"\0") == b"__text":
                    need(owner == seg and seg.rstrip(b"\0") == b"__TEXT" and prot == 5
                         and addr-base == off-start >= 0 and off+extent <= start+length,
                         "bad RX section")
                    text.append((index, addr, off, extent))
        if cmd == 2:  # LC_SYMTAB
            symbols.append(read("4I", at+8))
        if cmd == 0x32:  # LC_BUILD_VERSION
            version.append(read("2I", at+8))
        at += n
    need(at == 32+size and len(text) == len(symbols) == 1 and version == [(1, 13 << 16)],
         "missing text, symbols or macOS 13 target")
    section, addr, off, extent = text[0]
    table, count, strings, length = symbols[0]
    entries = []
    for i in range(count):
        name, kind, sec, _, value = read("IBBHQ", table+16*i)
        if name+10 <= length and image[strings+name:strings+name+10] == b"_weighted\0":
            need(kind == 15 and sec == section and 0 <= value-addr <= extent-164,
                 "bad _weighted definition")
            entries.append(off+value-addr)
    need(len(entries) == 1 and digest(image[entries[0]:entries[0]+164]) == TEXT,
         "linked _weighted changed")
    return entries[0]


def native(obj, rows):
    need(sys.platform == "darwin" and os.uname().machine == "arm64", "requires arm64 macOS")
    need(type(obj) is bytes and digest(obj) == OBJ, "wrong link input")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C", "TMPDIR": tmp}
        def run(args, stage, data=b""):
            p = subprocess.run(args, cwd=tmp, env=env, input=data, capture_output=True, timeout=60)
            need(p.returncode == 0, "%s exit %d" % (stage, p.returncode))
            return p.stdout, len(p.stderr)
        (root/"caller.c").write_bytes(CALLER)
        (root/"weighted.o").write_bytes(obj)
        version = run(["/usr/bin/clang", "--version"], "clang")[0].splitlines()[0].split()
        need(version[:3] == [b"Apple", b"clang", b"version"], "requires Apple clang")
        _, diagnostics = run(["/usr/bin/clang"]+LINK, "link")
        image = (root/"check").read_bytes()
        off = linked_offset(image)
        data = b"".join(struct.pack("<4Q", *r) for r in rows)
        out, err = run(["./check"], "caller", data)
        need(err == 0 and len(out) == 328+8*4141
             and out[:164] == out[-164:] == obj[320:484]
             and image == (root/"check").read_bytes(), "live text or output mismatch")
        packed = compare(rows, struct.unpack("<4141Q", out[164:-164]))
    return dict(macos=platform.mac_ver()[0], python=platform.python_version(),
                apple_clang=version[3].decode("ascii"), link_args=LINK, linker_stderr_bytes=diagnostics,
                caller_sha256=digest(CALLER), executable_sha256=digest(image),
                executable_bytes=len(image), entry_file_offset=off, rx_text_verified=True,
                live_before_after_sha256=digest(out[:164]), matched=4139, distinct=4128,
                extra_controls=[49, 35], packed_sha256=packed)


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.argv[1:] in ([], ["--run"]),
         "use python3 -I -B with optional --run")
    obj, bundled = subject(sys.stdin.buffer.read(17848))
    rows = cases()
    expected = compare(rows, tuple((x*g + b - c) & ((1 << 64)-1) for x, g, b, c in rows))
    run = bool(sys.argv[1:])
    return dict(schema="hia.weighted.macos-native.v1", ok=True, target=TARGET,
                object_sha256=digest(obj), text_sha256=TEXT, text_bytes=164,
                source_sha256=SOURCE, core_sha256=CORE, verified_zip_sha256=ZIP if bundled else None,
                expected_rows_sha256=expected, native_execution=run,
                execution=native(obj, rows) if run else None)


if __name__ == "__main__":
    try:
        print(json.dumps(main(), sort_keys=True))
    except Exception as exc:
        reason = str(exc) if type(exc) is ValueError else type(exc).__name__
        print(json.dumps({"ok": False, "error": reason}))
        sys.exit(1)
