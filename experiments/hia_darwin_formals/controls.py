# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the initial link discrepancy and exercise the old negative cases."""
import json
import os
from pathlib import Path
import platform
from struct import unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import KIT, read, check, digest


def main(build, darwin, out):
    check(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    read(darwin/"mac_replay.py", "34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b")
    sys.path.insert(0, str(darwin))
    import mac_replay as mac
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C", TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    kit = build/"kit"
    for row in read(kit/"SHA256SUMS", KIT).decode().splitlines():
        key, name = row.split("  ")
        read(kit/name, key)
    host, targets = [(kit/name).read_bytes() for name in ("mac.self", "mac.cross")]
    source = {role: (kit/(role+".hepta.inc")).read_bytes() for role in ("host", "cross")}
    hia, cross = kit/"hia", kit/"hia-cross"
    invalid=[b"",b"HIAMAC01",b"HIAMAC02",b"HIAMAC00"+host[8:],
             host[:-1],host+b"x",targets[:-1],targets+b"x",
             host.replace(b"hia-asm.v1",b"hia-asm.v2",1),
             b"hia-asm.v2".join(targets.rsplit(b"hia-asm.v1",1)),host.ljust(8388609,b"\0"),
             b"HIARUN00"+source["host"],b"HIARUN01",b"HIARUN02",b"HIARUN01"+source["cross"],
             b"HIARUN02"+source["host"],b"HIARUN01"+source["host"].replace(b"45056",b"45055",1),
             b"HIARUN02"+source["cross"].replace(b"45071",b"45072",1),
             b"HIARUN01"+source["host"].ljust(1048577,b" ")]
    for raw in invalid:
        mac.invoke(hia,raw,2)
    mac.call([hia,"extra"],b"",64)
    mac.call([cross,"extra"],b"",64)
    pins = {"stdio.o": "ca71e75275e0d97a5a321b8750ad51e552b031bc18fed46de13cfd29c0878d0e",
            "host.o": "c8a0a83c934e5b7f2b4fe1fa242d8af2ef8f869685128b8d7fbc41b1262b414c",
            "modules.o": "34d6ef84dc5f0ad254116e9599f3e7cb5664f71ebc84b7c55b247ad8f41fb84b"}
    outputs = []
    for i in range(4):
        folder = out/str(i)
        folder.mkdir(mode=0o700)
        os.chdir(folder)
        for name, key in pins.items():
            (folder/name).write_bytes(read(build/"3"/name, key))
        inputs = [folder/name if i & 1 else name for name in pins]
        mac.call(mac.FLAGS + inputs + ["-o", folder/"hia" if i & 2 else "hia"])
        outputs.append((folder/"hia").read_bytes())
    first, last = outputs[0], outputs[3]
    check(outputs[0] == outputs[1] and outputs[2] == outputs[3] == hia.read_bytes(), "input spelling")
    check(len(first) == len(last) and first != last, "output spelling")
    pos = 32
    for _ in range(unpack_from("<I", last, 16)[0]):
        cmd, size = unpack_from("<II", last, pos)
        if cmd == 0x1b:
            uuid = range(pos+8, pos+24)
        if cmd == 0x1d:
            offset, length = unpack_from("<II", last, pos+8)
            signature = range(offset, offset+length)
        pos += size
    delta = {i for i, pair in enumerate(zip(first, last)) if pair[0] != pair[1]}
    check(delta <= set(uuid) | set(signature), "only UUID and signature differ")
    print(json.dumps(dict(refusals=len(invalid)+2, outputs=list(map(digest, outputs)),
                          different_uuid_bytes=len(delta.intersection(uuid)),
                          different_linker_signature_bytes=len(delta.intersection(signature))),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
