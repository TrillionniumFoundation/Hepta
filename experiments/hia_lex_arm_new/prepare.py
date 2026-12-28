# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Build a second workload with frozen lexer objects. Never compile or execute input text."""
import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/"hia_read_arm/android"))
import pack

HEAD = "ad61c55263e033cf19234b91b07d6ec60f0ba11a"
KIT = "f529f8a157ae9ffeab85e51702bd450574d59421ac0483be88bad83fde4c8cef"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def corpus():
    old = pack.inventory()
    seen = {row["sha256"] for row in old.values()}
    tree = subprocess.check_output(["git", "ls-tree", "-rz", "--name-only", HEAD], cwd=ROOT)
    paths = sorted(p for p in tree.decode().split("\0") if p.endswith(".hepta") and p not in old)
    require(len(paths) == 74, "unexpected new path set")
    blob = bytearray(struct.pack("<I", len(paths)))
    inventory = []
    crc = 0
    for path in paths:
        raw = subprocess.check_output(["git", "show", HEAD+":"+path], cwd=ROOT)
        pin = digest(raw)
        require(pin not in seen and 0 < len(raw) <= pack.LIMIT//12, "nonunique or not short")
        seen.add(pin)
        pos = count = 0
        rows = bytearray()
        while pos < len(raw):
            match = pack.SPACE.match(raw, pos)
            if match:
                pos = match.end()
                continue
            match = pack.TOKEN.match(raw, pos)
            require(match is not None, "nonlexical input")
            ch = raw[pos]
            kind = 1 if chr(ch).isalpha() or ch == 95 else 2 if 48 <= ch <= 57 else 3 if ch == 34 else 128 + ch
            rows.extend(struct.pack("<III", kind, pos, match.end()))
            count += 1
            pos = match.end()
        require(count == pack.count(raw), "token count")
        crc = zlib.crc32(rows, crc)
        blob.extend(struct.pack("<II", len(raw), count))
        blob.extend(raw)
        inventory.append(dict(path=path, bytes=len(raw), sha256=pin, tokens=count, rows_sha256=digest(rows)))
    checksum = 14695981039346656037
    for octet in blob:
        checksum = (checksum ^ octet)*1099511628211 & ((1 << 64)-1)
    return bytes(blob), dict(revision=HEAD, original_revision=pack.REV, files=len(paths),
        bytes=sum(x["bytes"] for x in inventory), tokens=sum(x["tokens"] for x in inventory),
        stream_sha256=digest(blob), rows_crc32=f"{crc:08x}", input_checksum=f"{checksum:016x}",
        sources=inventory)


def edit(files, key, changes):
    raw = files[key].decode()
    for old, new in changes:
        require(old in raw, "unrecognized fixture "+old)
        raw = raw.replace(old, str(new))
    files[key] = raw.encode()


def adapt(original, info):
    require(digest(original.read_bytes()) == KIT, "original measured fixture")
    with zipfile.ZipFile(original) as z:
        files = {name.removeprefix("android/"):z.read(name) for name in z.namelist()}
    checksum = [("d7720d9830abf5e7",info["input_checksum"]), ("7117e30e",info["rows_crc32"])]
    edit(files, "runner.c", checksum + [
        ("FILES=411", "FILES=74"), ("SIZE=50109325", "SIZE="+str(info["bytes"])),
        ("TOKENS=16664705","TOKENS="+str(info["tokens"])),
        ("calls==630","calls==74"), ("retries==49","retries==0"), ("parts==219","parts==0"),
        ("extra==17099589","extra==0"), ("probes==3837","probes==0"), ("rebased==4335653","rebased==0")])
    edit(files, "analyze.py", checksum + [
        ("files=411","files=74"), ("199976460",12*info["tokens"]), ("abi_calls=630","abi_calls=74"),
        ("retry_files=49","retry_files=0"), ("chunks=219","chunks=0"), ("extra_input_bytes=17099589","extra_input_bytes=0"),
        ("lf_probes=3837","lf_probes=0"), ("rebased=4335653","rebased=0")])
    files["pack.py"] = ("BYTE_COUNT=%d\nTOKENS=%d\nSTREAM=%r\n" %
                        (info["bytes"],info["tokens"],info["stream_sha256"])).encode()
    del files["sources.json"]
    del files["README.md"]
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data, info = corpus()
    parts = adapt(args.kit, info)
    args.out.mkdir(mode=0o700)
    with zipfile.ZipFile(args.out/"android.zip", "x") as z:
        for name, raw in sorted(parts.items()):
            entry = zipfile.ZipInfo("android/"+name)
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    (args.out/"corpus.gz").write_bytes(gzip.compress(data, compresslevel=6, mtime=0))
    info["files_sha256"] = {k:digest(v) for k,v in parts.items()}
    print(json.dumps(info, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
