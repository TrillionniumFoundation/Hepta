# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build the Apple Silicon command using a fixed Darwin HIA object producer."""
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCE = "d12950b64284ae8a40c41ced2bde4b838742ce9703735c5c864e5a0ef06abe36"
SEED = "9e06181849a3b47695d14de5779b05fd89dcad5d1e3eb9c60aad95cc97a87b65"


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, pin):
    data = path.read_bytes()
    need(digest(data) == pin, path.name)
    return data


def modules(path):
    raw = lzma.decompress(path.read_bytes(), memlimit=128 << 20)
    need(digest(raw) == SOURCE, "source identity")
    parts = re.split(rb"(?=^hia-asm.v1 )", raw, flags=re.M)
    need(not parts[0] and len(parts) == 12, "eleven HIA modules")
    return parts[1:]


def body(raw, kind):
    need(struct.unpack_from("<Q", raw)[0] == 0x0100000cfeedfacf, "ARM64 Mach-O")
    filetype, count = struct.unpack_from("<II", raw, 12)
    need(filetype == kind, "Mach-O type")
    off = 32
    version = None
    text = None
    for _ in range(count):
        tag, size = struct.unpack_from("<II", raw, off)
        if tag == 0x19:
            for k in range(struct.unpack_from("<I", raw, off+64)[0]):
                at = off+72+80*k
                if raw[at:at+7] == b"__text\0":
                    span, pos = struct.unpack_from("<QI", raw, at+40)
                    text = raw[pos:pos+span]
        if tag == 0x32:
            version = struct.unpack_from("<II", raw, off+8)
        off += size
    need(version == (1, 13 << 16) and text and not len(text) % 4, "macOS 13 text")
    return text


def run(args, payload=b""):
    return subprocess.check_output(args, input=payload, timeout=90)


def main(source, seed, dest):
    need(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    os.umask(0o077)
    dest.mkdir()
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(dest),
                      CLANG_MODULE_CACHE_PATH=str(dest/"cache"))
    checked(seed, SEED)
    expected = json.loads((HERE/"modules.json").read_text())
    files = []
    rows = []
    for i, src in enumerate(modules(source)):
        obj = run([seed], src)
        code = body(obj, 1)
        need([digest(obj), digest(code)] == expected[i][:2], ("module", i))
        need(not any(w & 0xffe0001f == 0xd4000001 for w, in struct.iter_unpack("<I", code)),
             "unexpected svc")
        need(obj.endswith(b"_hia_entry\0") and obj.count(b"_hia_entry\0") == 1, "fixed entry")
        # Each module exposes the same Mach-O symbol. Only rename its string table entry.
        renamed = obj[:-11]+f"_hia_mod{i:02d}\0".encode()
        need(len(renamed) == len(obj) and body(renamed, 1) == code, "unchanged instructions")
        file = dest/f"m{i:02d}.o"
        file.write_bytes(renamed)
        files.append(file)
        rows.append(dict(index=i, source=digest(src), named=digest(renamed), bytes=len(code),
                         brk_guards=code.count(struct.pack("<III", *[0xd4200ac0]*3))))
    tool = dest/"hia-target"
    cc = ["clang", "-arch", "arm64", "-mmacosx-version-min=13.0", "-O2", "-Wall", "-Wextra", "-Werror"]
    run(cc+["-c", HERE/"stdio.c", "-o", dest/"stdio.o"])
    run(cc+["-c", HERE/"bridge.S", "-o", dest/"bridge.o"])
    run(cc+[dest/"stdio.o", dest/"bridge.o", *files, "-o", tool])
    data = tool.read_bytes()
    text = body(data, 2)
    for i, file in enumerate(files):
        code = body(file.read_bytes(), 1)
        need(text.count(code) == 1, ("linked code", i))
        rows[i]["linked_offset"] = text.index(code)
    print(json.dumps(dict(seed=SEED, sources=SOURCE, tool=digest(data), tool_bytes=len(data),
                          text=digest(text), modules=rows, bridge=digest((HERE/"bridge.S").read_bytes()),
                          stdio=digest((HERE/"stdio.c").read_bytes())), indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
