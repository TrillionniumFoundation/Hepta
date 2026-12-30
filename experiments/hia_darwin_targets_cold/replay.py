# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Verify actual Apple Silicon host output against every independent object fingerprint."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import lzma
from pathlib import Path
import platform
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bootstrap import checked, digest, need
TARGETS = (b"aarch64-unknown-linux-gnu", b"aarch64-linux-android", b"arm64-apple-macos13",
           b"arm64-apple-ios16.0", b"aarch64-pc-windows-msvc")

IMAGE = "366cd663e6ae64879cd505123af5c2605f70958452e7217942e3af87dc606700"
REFERENCE = "7cd412d6c589df415a059e95ff85dca2f4505f17c92e5c0e070229cb489eca0b"
RUNTIME = "4bde04506f3e132a6ac68c86eb22e3ae632b4f954ba96ebfc13db1276b9aa5f4"
BULK = "5c094bca85653be4ef145ee560764c7fc2a9d894ac224770fe4c817f911c0055"


def corpus(bundle, pin):
    dec = lzma.LZMADecompressor(memlimit=128 << 20)
    raw = dec.decompress(bundle.read_bytes(), max_length=128 << 20)
    need(dec.eof and not dec.unused_data and digest(raw) == pin, "uncompressed bundle")
    pos = 0
    items = []
    while pos < len(raw):
        n, = struct.unpack_from("<I", raw, pos)
        pos += 4
        items.append(raw[pos:pos+n])
        pos += n
    need(pos == len(raw), "source frames")
    return items


def request(tool, source, status=0):
    result = subprocess.run([tool], input=source, capture_output=True, timeout=65)
    need(result.returncode == status and not result.stderr, (digest(source), result.returncode))
    if status:
        need(not result.stdout, "unexpected output")
    return result.stdout


def main(tool, fixture, bulk, ledger):
    need(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    checked(tool, IMAGE)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", tool], check=True, timeout=30)
    ref = checked(fixture/"expected.bin", REFERENCE)
    duplicates = struct.unpack_from("<796H", ref)
    need(len(ref) == 1592+1364*212, "reference records")
    inventory = request(tool, b"targets\n")
    need(inventory == b"".join(tag+b"\n" for tag in TARGETS), "inventory")
    runtime = corpus(fixture/"runtime.xz", RUNTIME)
    need(len(runtime) == 641 and set(duplicates) == set(range(641)), "Runtime source map")
    programs = []
    for i, pos in enumerate(duplicates):
        if i in (237, 241):
            for t in TARGETS:
                request(tool, t+b"\n"+runtime[pos], 75)
        else:
            programs.append(runtime[pos])
    rows = checked(ledger, "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12")
    records = list(map(json.loads, rows.splitlines()))
    all_items = corpus(bulk, BULK)
    need(len(records) == len(all_items) == 604, "Hepta bulk")
    for row, src in zip(records, all_items):
        if row["group"] == "tree":
            need(digest(src) == row["source"], "Hepta source")
            programs.append(src)
    need(len(programs) == 1364, "program count")

    def compare(item):
        i, src = item
        fingerprint = bytes.fromhex(digest(src))
        start = 1592+i*212
        need(fingerprint == ref[start:start+32], ("source", i))
        result = bytearray(fingerprint)
        lengths = []
        for k, target in enumerate(TARGETS):
            data = request(tool, target+b"\n"+src)
            part = sha256(data).digest()+struct.pack("<I", len(data))
            offset = start+32+36*k
            need(part == ref[offset:offset+36], ("object", i, k, digest(data), len(data)))
            result.extend(part)
            lengths.append(len(data))
        return bytes(result), lengths

    with ThreadPoolExecutor(3) as pool:
        checked_rows = list(pool.map(compare, enumerate(programs)))
    actual = b"".join(row[0] for row in checked_rows)
    need(ref[1592:] == actual, "all digests and lengths")
    for src in (b"targets", b"auto\n"+programs[0], b"arm64-apple-ios16.0-simulator\n"+programs[0],
                b"aarch64-linux-android\r\n"+programs[0], TARGETS[2]+b"\n"):
        request(tool, src, 75)
    request(tool, b"x"*4194305, 74)
    counts = {}
    for key, sub in (("runtime", checked_rows[:794]), ("hepta", checked_rows[794:])):
        counts[key] = dict(inputs=len(sub), objects=5*len(sub),
                           bytes=[sum(lengths[k] for _, lengths in sub) for k in range(5)])
    print(json.dumps(dict(host="macOS arm64", os=platform.mac_ver()[0], tool=IMAGE, claims=counts,
                          source_and_object_records=digest(actual), reference=REFERENCE, inputs=1364,
                          distinct=len({digest(p) for p in programs}), objects=6820, fragments_rejected=10,
                          boundary_controls=6, corpus_executions=0, listing=digest(inventory)),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
