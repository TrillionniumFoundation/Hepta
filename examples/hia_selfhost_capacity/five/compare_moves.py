# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare the original four-result enumerator with its three-result spelling."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db"
NEW = "bc77b175d36434fd7662cb6e20e3a2136b0ac9c24658d3eb5e57ea397081b4d0"
THREE = "2979977cabec4e818f19666b228159f0289e269a0ba503f93c9925b43009da71"
FOUR = "4d8eefb106420621bedfc3c82a5087f9dcac77e0aa608ba3bbd1f4dfaa23fb3a"
PRODUCT = "ca486322a5c09b60fbea20a8ae29cbb089a40d3b44a5d185f95f42cd7f01baad"
OTHER = "6011e8f9c63e23902aea4f63d448780d198bf6833830f7931e88b5c341937715"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def need(ok,why):
    if not ok:
        raise ValueError(why)


def pinned(path,pin):
    data = path.read_bytes()
    need(sha(data)==pin,str(path))
    return data


def invoke(tool,src,status=0):
    r = subprocess.run([tool],env={"PATH":""},input=src,capture_output=True,timeout=180)
    need(r.returncode==status and not r.stderr and bool(r.stdout)==(status==0),tool.name)
    return r.stdout


def compare(root,plan,baseline,compiler,moves,d):
    pinned(baseline,BASE)
    pinned(compiler,NEW)
    rows = pinned(plan,"49c66f375deb96beb5d33ca37244558ac6984b31540d697300b16363d3e7effc")
    original = pinned(moves,THREE)
    tool = d/"moves"
    four = d/"four.hepta"
    subprocess.run(["/usr/bin/patch","--fuzz=0","--batch","--quiet","-o",four,moves,
                    HERE/"four.diff"],cwd=d,env={"PATH":"/usr/bin:/bin"},check=True)
    edited = pinned(four,FOUR)
    invoke(baseline,edited,2)
    reference = invoke(baseline,original)
    need(sha(reference)==OTHER and invoke(compiler,original)==reference,"unchanged baseline")
    product = invoke(compiler,edited)
    need(sha(product)==PRODUCT,"four result image")
    tool.write_bytes(product)
    tool.chmod(0o500)
    other = d/"previous"
    other.write_bytes(reference)
    other.chmod(0o500)
    checks = hashlib.sha256()
    sources = Counter()
    results = total = candidates = 0
    for row in rows.decode("ascii").splitlines():
        file,pin,kind,_,_,index,*_ = row.split()
        if index!="0" or kind=="json":
            continue
        src = b"moves\n"+pinned(root/file,pin)
        output = invoke(tool,src)
        need(output==invoke(other,src) and output[:8]==b"HIAMOV1\n",file)
        for n, in struct.iter_unpack("<Q",output[8:]):
            count = (n>>30)&65535
            results += 1
            total += count
            candidates += count>0
        checks.update((file+" "+sha(output)+"\n").encode())
        sources[kind] += 1
    need((results,candidates,total)==(1175063,166037,801920) and
         sources=={"hia-asm.v1":483,"hia-asm.v2":72},"coverage")
    return dict(schema="hepta.hia.five.moves.v1",compiler=NEW,baseline=BASE,three=THREE,four=FOUR,
                three_product=OTHER,four_product=PRODUCT,outputs=checks.hexdigest(),sources=sources,
                results=results,movable=candidates,destinations=total,source_executions=0)


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        result = compare(*(Path(v).resolve(strict=True) for v in sys.argv[1:]),Path(tmp))
    print(json.dumps(result,indent=2,sort_keys=True))
