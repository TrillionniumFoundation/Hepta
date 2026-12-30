# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the approved ledgers for later object readback and linking. Never run user object code."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import zlib

IMAGE = "af9922f5edd48a6bab1f73a0a390e6fa376b0183c5963633a68a01dc44ee5d1e"
TARGETS = ("aarch64-unknown-linux-gnu", "aarch64-linux-android", "arm64-apple-macos13",
           "arm64-apple-ios16.0", "aarch64-pc-windows-msvc")
HOST = {"aarch64": [], "x86_64": ["qemu-aarch64"]}[platform.machine()]


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def check(path, pin):
    data = path.read_bytes()
    need(digest(data) == pin, str(path))
    return data


def catalog(prior, ledger):
    runtime = check(ledger, "ded3dab02a31689924cc2c9dac07c697f7faf59093cdc461469a680cbb73eae9")
    hepta = check(prior/"cases.jsonl", "06e6243f04d90c57a214a480450266ca708f79fd634cb483d79b5baf206d5130")
    return list(map(json.loads, runtime.splitlines())), list(map(json.loads, hepta.splitlines()))


def call(exe, payload, status=0):
    proc = subprocess.run(HOST+[exe], input=payload, capture_output=True, timeout=100)
    need(proc.returncode == status and not proc.stderr, (status, proc.returncode, proc.stderr[:256]))
    need((0 < len(proc.stdout) <= 1048576) if not status else not proc.stdout, "output length")
    return proc.stdout


def main(h, runtime, extra, prior, ledger, exe, out):
    check(exe, IMAGE)
    listing = "".join(t+"\n" for t in TARGETS).encode()
    need(call(exe, b"targets\n") == listing, "target list")
    a, b = catalog(prior, ledger)
    need(len(a) == 796 and len(b) == 570, "source ledgers")
    out.mkdir(mode=0o700)

    def one(item):
        i, row = item
        route = "h" if i >= len(a) else "r"
        base = (h if route == "h" else runtime if i < 791 else extra)
        src = check(base/row["path"], row["source"])
        prefix = route == "r" and "object" not in row
        need(prefix == (i in (237, 241)), "prefix set")
        objects = [call(exe, t.encode()+b"\n"+src, 75 if prefix else 0) for t in TARGETS]
        if prefix:
            return
        hashes, sizes = list(map(digest, objects)), list(map(len, objects))
        if route == "r":
            need((hashes[0], sizes[0]) == (row["object"], row["bytes"]), ("Runtime ELF", i))
        else:
            need((hashes, sizes) == (row["objects"], row["sizes"]), ("Hepta", i-len(a)))
        desc = dict(path=row["path"], source=row["source"], objects=hashes, sizes=sizes)
        raw = json.dumps(desc, sort_keys=True, separators=(",", ":")).encode()+b"\n"
        (out/str(i)).write_bytes(zlib.compress(raw+b"".join(objects), 1))

    with ThreadPoolExecutor(max_workers=3) as pool:
        for count, _ in enumerate(pool.map(one, enumerate(a+b)), 1):
            if count % 100 == 0:
                print(count, flush=True)
    print("1364 complete programs, 2 prefixes rejected", flush=True)


if __name__ == "__main__":
    main(*(Path(path).resolve() for path in sys.argv[1:]))
