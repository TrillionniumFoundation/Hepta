# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build offline source bundles and the independent expected receipt. No object execution."""
from pathlib import Path
import json
import lzma
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assemble import digest, checked, need, modules, body, SOURCE
TARGETS = (b"aarch64-unknown-linux-gnu", b"aarch64-linux-android", b"arm64-apple-macos13",
           b"arm64-apple-ios16.0", b"aarch64-pc-windows-msvc")


def main(h, runtime, extra, fp, ledger, older, tool, out):
    out.mkdir(mode=0o700)
    src = checked(fp/"stream", "6b3ad47a5b29f09e631378eb501c1185c132f5c8f9df2fe0dc7617bba68a443a")
    raw = src+(older/"driver.hepta.inc").read_bytes()+(older/"windows.hepta.inc").read_bytes()
    need(digest(raw) == SOURCE, "eleven sources")
    (out/"modules.xz").write_bytes(lzma.compress(raw))
    expected = json.loads((HERE/"modules.json").read_text())
    checked(tool, "af9922f5edd48a6bab1f73a0a390e6fa376b0183c5963633a68a01dc44ee5d1e")
    for i, program in enumerate(modules(out/"modules.xz")):
        obj = subprocess.check_output(["qemu-aarch64", tool], input=TARGETS[2]+b"\n"+program, timeout=65)
        need([digest(body(obj, 1)), digest(obj)] == expected[i][1:], ("Linux-hosted reference", i))

    manifest = checked(ledger, "ded3dab02a31689924cc2c9dac07c697f7faf59093cdc461469a680cbb73eae9")
    groups = {
        "runtime": checked(older/"runtime.jsonl", "9f6032ea5a4a2f01d22feaae050e218c36cb0d1418fcf1add5b9e622300daa1a"),
        "hepta": checked(older/"hepta.jsonl", "e002d4b9803731a735f962b4e4e77e247708eddf9c9c24bb056de64c0319c85e")
    }
    expected = bytearray()
    for ledger in groups.values():
        for row in map(json.loads, ledger.splitlines()):
            expected.extend(bytes.fromhex(row["source"]))
            for obj, n in zip(row["objects"], row["sizes"], strict=True):
                expected.extend(bytes.fromhex(obj)+struct.pack("<I", n))
    refs = list(map(json.loads, manifest.splitlines()))
    seen, pool = set(), []
    for i, row in enumerate(refs):
        data = checked((runtime if i < 791 else extra)/row["path"], row["source"])
        if row["source"] not in seen:
            pool.append((row["path"], data))
            seen.add(row["source"])
    pool.sort(key=lambda pair: (len(pair[1]), pair[0]))
    ids = {digest(data): i for i, (_, data) in enumerate(pool)}
    index = [ids[row["source"]] for row in refs]
    payload = b"".join(struct.pack("<I", len(data))+data for _, data in pool)
    (out/"runtime.xz").write_bytes(lzma.compress(payload, preset=8))
    (out/"expected.bin").write_bytes(struct.pack("<796H", *index)+expected)
    for row in map(json.loads, groups["hepta"].splitlines()):
        checked(h/row["path"], row["source"])
    print(json.dumps({f.name: digest(f.read_bytes()) for f in sorted(out.iterdir())}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
