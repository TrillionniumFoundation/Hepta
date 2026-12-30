# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate the first trusted image from source, then self-rebuild on Darwin."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
from struct import pack_into
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
STREAM = "4ae1dc470ea00aa0c20fa2021965d9bc10d27adf015f1abc3342e94e1665f54e"
IMAGE = "bea70c42317bd1e6788c83fb4eddc94db4fc265203afc64abed2ba25ee58ba86"
SIGNED = "bb45396dedaa479fba0d901baa04ebdc059ff909807bbfe81adfe9f476fd7e8c"
FIRST = 16384+412*4
M = 1 << 20


def digest(data):
    return sha256(data).hexdigest()


def need(ok, what):
    if not ok:
        raise ValueError(what)


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp,path.name)
    return data


def split(raw):
    return re.split(rb"(?<=\n)(?=hia-asm\.v1 )",raw)


def seed_build(root, raw):
    read(root/"bootstrap.py","0b91166b52c70cac26f056f0f9724941af2da68e7200dedb531d974ac32cc790")
    sys.path.insert(0,str(root))
    import bootstrap
    seed = bootstrap.load(root)
    parts = split(raw)
    need(len(parts) == 11 and len(raw) <= 4*M and max(map(len,parts)) <= M,"source limits")
    units = list(map(seed.parse,parts))
    bodies = [bootstrap.safe_host_code(seed.encode(u)) for u in units]
    need(sum((len(b)+8192+65535) & -65536 for b in bodies) <= 4*M,"padded units")
    out, offsets = bytearray(4*M), bytearray(4*M)
    pos = FIRST
    for k, code in enumerate(bodies):
        pack_into("<Q",offsets,k*8,pos)
        out[pos:pos+len(code)] = code
        pos += len(code)
    need(pos <= 0x3c0000-64,"text capacity")
    n = seed.evaluator(units[8])("f6",[out,offsets,pos])
    need(pos < n <= len(out) and digest(out[:n]) == IMAGE,"cold result")
    return bytes(out[:n]),bodies


def invoke(exe, data, status=0):
    p = subprocess.run([exe],input=data,capture_output=True,timeout=90)
    need(p.returncode == status and not p.stderr and bool(p.stdout) == (status == 0),
         (exe.name,digest(data),p.returncode))
    return p.stdout


def build(root, final):
    need(platform.system() == "Darwin" and platform.machine() == "arm64","Apple Silicon")
    raw = read(root/"round.stream",STREAM)
    initial,_ = seed_build(root,raw)
    candidate = initial
    with TemporaryDirectory(dir=final.parent) as tmp:
        for i in range(4):
            host = final if i == 3 else Path(tmp)/("g"+str(i))
            need(candidate == initial,"bootstrap bytes")
            with host.open("xb") as fd:
                fd.write(candidate)
            host.chmod(0o700)
            subprocess.run(["/usr/bin/codesign","--sign","-","--identifier",
                            "foundation.hepta.hia-round",host],timeout=30,check=True)
            subprocess.run(["/usr/bin/codesign","--verify","--strict",host],timeout=30,check=True)
            signed = read(host,SIGNED)
            need(signed[16384:len(candidate)] == candidate[16384:],"payload")
            candidate = invoke(host,raw)
            need(candidate == initial,"successor")
    return dict(stream=STREAM,unsigned=IMAGE,signed=SIGNED,rebuilt=4,modules=11,
                source_bytes=len(raw),unsigned_bytes=len(initial),signed_bytes=len(signed))


if __name__ == "__main__":
    print(json.dumps(build(HERE,Path(sys.argv[1]).absolute()),indent=2,sort_keys=True))
