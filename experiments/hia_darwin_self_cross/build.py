# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the audited six-target compiler on Darwin from 19 HIA sources."""
from hashlib import sha256
from pathlib import Path
from struct import pack,pack_into,unpack_from
import json
import os
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
M = 1 << 20
FIRST = 16384+133*4
IMAGE = "e2d2112eb62ae100e438f0f36f03527ac70d162bc994d9d3298e05e092f454cd"
SIGNED = "cc3946039daf139310c630701a54832e23c2422b58cbf6226d1b910887074114"
FRAME = "128dc857b976918cfc8f22fcbdab4f1dd2e3e94c2c70c74d6cf4cd8fb208bf33"
BOOTSTRAP = "0b91166b52c70cac26f056f0f9724941af2da68e7200dedb531d974ac32cc790"


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def stages(raw):
    need(raw.startswith(b"HIASIX06") and 4*M < len(raw) <= 8*M,"framing")
    at,out = 8,[]
    while at < len(raw):
        n, = unpack_from("<Q",raw,at)
        at += 8
        item = raw[at:at+n]
        need(32 <= n <= M and len(item)==n and item.startswith(b"hia-asm.v1 ")
             and item.endswith(b"\n"),"source text")
        out.append(item)
        at += n
    need(at == len(raw) and len(out) == 19,"components")
    return out


def pack_frame(sources):
    return b"HIASIX06"+b"".join(pack("<Q",len(s))+s for s in sources)


def seed_build(root,stream,first):
    need(digest((root/"bootstrap.py").read_bytes()) == BOOTSTRAP,"bootstrap")
    sys.path.insert(0,str(root))
    import bootstrap
    seed = bootstrap.load(root)
    units = list(map(seed.parse,stages(stream)))
    codes = [bootstrap.safe_host_code(seed.encode(u)) for u in units]
    output,offsets = bytearray(8*M),bytearray(4*M)
    cursor = first
    for i,body in enumerate(codes):
        pack_into("<Q",offsets,i*8,cursor)
        output[cursor:cursor+len(body)] = body
        cursor += len(body)
    need(cursor <= 0x680000-64 and sum((len(b)+8192+65535)&-65536 for b in codes) <= 8*M,
         "storage")
    evaluate = seed.evaluator(units[18])
    need(evaluate("f4",[output,offsets]) == 1,"dispatch")
    n = evaluate("f2",[output,offsets,cursor])
    need(cursor < n <= 8*M,"header")
    return bytes(output[:n]),codes


def frame(root):
    raw = (root/"six.stream").read_bytes()
    parts = re.split(rb"(?<=\n)(?=hia-asm\.v1 )",raw)
    data = pack_frame(parts)
    need(digest(data) == FRAME,"source identity")
    return data


def invoke(exe,data,status=0):
    p = subprocess.run([exe],input=data,capture_output=True,timeout=105)
    need(p.returncode == status and not p.stderr and bool(p.stdout) == (status == 0),
         (exe.name,digest(data),p.returncode))
    return p.stdout


def checked(host):
    actual = host.read_bytes()
    need(digest(actual) == SIGNED,"signed compiler")
    subprocess.run(["/usr/bin/codesign","--verify","--strict",host],check=True,timeout=30)
    return actual


def build(root,final):
    need(platform.system() == "Darwin" and platform.machine() == "arm64","Apple Silicon")
    raw = frame(root)
    first,codes = seed_build(root,raw,FIRST)
    need(digest(first) == IMAGE,"unsigned compiler")
    candidate = first
    with TemporaryDirectory(dir=final.parent) as folder:
        for generation in range(4):
            host = final if generation == 3 else Path(folder)/("g"+str(generation))
            need(candidate == first,"generation")
            with host.open("xb") as fd:
                fd.write(candidate)
            host.chmod(0o700)
            subprocess.run(["/usr/bin/codesign","--sign","-","--identifier",
                            "foundation.hepta.hia-self-cross",host],check=True,timeout=30)
            signed = checked(host)
            need(signed[16384:len(first)] == first[16384:],"signed text")
            listing = invoke(host,b"targets")
            need(json.loads(listing)["host"] == "arm64-apple-macos13","inventory")
            candidate = invoke(host,raw)
            need(candidate == first,"successor")
    return dict(frame=FRAME,frame_bytes=len(raw),source_bytes=len(raw)-160,modules=len(codes),
                compiled_bytes=sum(map(len,codes)),padded_bytes=sum((len(c)+8192+65535)&-65536
                                                                  for c in codes),
                unsigned=IMAGE,unsigned_bytes=len(first),signed=SIGNED,signed_bytes=len(signed),
                rebuilds=4,inventory=digest(listing))


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["frame"]:
        sys.stdout.buffer.write(frame(HERE))
    else:
        need(len(sys.argv) == 2,"output file or frame")
        print(json.dumps(build(HERE,Path(sys.argv[1]).absolute()),indent=2,sort_keys=True))
