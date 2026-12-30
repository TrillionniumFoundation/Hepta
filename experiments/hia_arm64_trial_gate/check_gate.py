# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run a pinned standalone checker on both target hosts. Do not load any trial objects."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from struct import pack
import subprocess
import sys

LINUX = "9a644fbe4fb831740720695e2c134e2e64946b7a45b94d213b9d4b7fc5d79005"
MACOS = "ab0f839b93df45fe55865101397234c2117a392159a8a455ad49df50f2977db0"
TABLES = ("3b76da1c1d129f70bcda20e25f2e93745c5ce84bf9621b1afe119878a769954c",
          "d3ce518112445ba900c68469ca75613cab30f43365194b4666eaa2ebf930879e")


def need(ok):
    if not ok:
        raise ValueError("trial gate discrepancy")


def read(path,stamp):
    data = path.read_bytes()
    need(sha256(data).hexdigest()==stamp)
    return data


def run(tool,primary,fresh):
    mac = sys.platform=="darwin"
    read(tool,MACOS if mac else LINUX)
    if mac:
        subprocess.run(["/usr/bin/codesign","--verify","--strict",tool],check=True)
    cmd = [tool] if mac else ["/usr/bin/qemu-aarch64",tool]
    log = sha256()
    counts = dict(valid=0,rejected=0)
    def check(wire,expected=None):
        p = subprocess.run(cmd,input=wire,capture_output=True,timeout=10)
        if p.stderr or (p.returncode,p.stdout)!=((75,b"") if expected is None else (0,expected)):
            raise ValueError((counts,p.returncode,p.stderr[:64],p.stdout.hex(),expected))
        log.update(pack("<II",len(wire),p.returncode)+wire+p.stdout)
        counts["rejected" if expected is None else "valid"] += 1

    def trial(margin,times):
        wire = pack("<8sQ",b"HIATRL01",margin)
        goal = Fraction(1000000-margin,1000000)
        wins = []
        for i,batch in enumerate(times):
            need(len(batch)==24)
            wins.append(sum(Fraction(a,b)<=goal for a,b in batch))
            wire += b"".join(pack("<QII",i%4,a,b) for a,b in batch)
        need(len(wins)==16 and len(wire)==6160)
        mask = sum(1<<i for i in range(4) if sum(wins[i*4:i*4+4])>=64 and min(wins[i*4:i*4+4])>=13)
        check(wire,pack("<8s18Q",b"HIAWIN01",margin,mask,*wins))
        return wire,mask

    groups = []
    for path,key in zip((primary,fresh),TABLES):
        rows = list(map(json.loads,read(path,key).splitlines()))
        need(len(rows)==192)
        for g in (rows[:96],rows[96:]):
            for link in range(4):
                groups.append([r[5] for r in g if r[2]==link])
    masks = []
    for i in range(16):
        times = [[(r[i][0],r[i][3]) for r in group] for group in groups]
        for m in [50000,50001,100000,125000,500000,999999]:
            _,mask = trial(m,times)
            if m==50000:
                masks.append(mask)
    # All 16 masks. 63 vs 64 total, and 12 vs 13 per link can change the result.
    for fail in [(16,16,16,15),(12,24,24,24)]:
        for bits in range(16):
            times = []
            for i in range(4):
                for w in ((13,13,14,24) if bits&(1<<i) else fail):
                    times.append([(19,20)]*w+[(20,20)]*(24-w))
            wire,mask = trial(50000,times)
            need(bits==mask)
    rng = Random(23999117)
    high = 2**32-1
    for i in range(112):
        m = [50000,999999,rng.randint(50000,999999)][i%3]
        times = []
        for _ in range(16):
            batch = [(high,high),(1,high),(1,1),(1,1000000),(1000000-m,1000000)]
            while len(batch)<24:
                b = rng.randint(1,high)
                a = b*(1000000-m)//1000000
                batch.append((max(1,a+rng.choice([-1,0,0,1])),b))
            times.append(batch)
        trial(m,times)
    for bad in [wire[:-1],wire+b"x",wire[:15],b"?",b"#"+wire[1:]]:
        check(bad)
    for bad in (0,49999,1000000,2**64-1):
        check(wire[:8]+pack("<Q",bad)+wire[16:])
    for row in [0,23,24,95,96,191,192,287,288,383]:
        at = 16+16*row
        for off,raw in [(0,pack("<Q",(row//24+1)%4)),(0,pack("<Q",2**32+row//24%4)),
                        (8,bytes(4)),(12,bytes(4))]:
            index = at+off
            check(wire[:index]+raw+wire[index+len(raw):])
    return dict(**counts,transcript_sha256=log.hexdigest(),masks=masks,observed_cases=96,
                boundaries=32,random_cases=112,tables=TABLES)


if __name__=="__main__":
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
