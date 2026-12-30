# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild one changed source at a time. No variants are signed, saved or run."""
import json
from pathlib import Path
import re
from struct import unpack_from,pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import SELF,MAKER,SIX,SIGNED,invoke,pack_sources
from layout import ROLES,TAG,digest,need,frame,model,split,compiler_layout
from session import checked,EXPECTED

HOST = "route nominal task admission version emit frontend assembler writer driver windows".split()
CROSS_NAMES = ["controller"]+ROLES


def unpack(raw):
    need(raw.startswith(TAG),"frame")
    cursor = 8
    pieces = []
    while cursor < len(raw):
        length, = unpack_from("<Q",raw,cursor)
        start = cursor+8
        cursor = start+length
        pieces.append(raw[start:cursor])
    need(frame(pieces) == raw and cursor == len(raw),"complete frame")
    return pieces


def mutate(module):
    needle = rb'^  (\w+):(u(?:8|16|32|64)) = const\(\) \{"value":([0-9]+)\}\n'
    m = re.search(needle,module,re.M)
    need(m and b"cold_saved" not in module and b"cold_delta" not in module,"constant")
    var,typ,value = (token.decode() for token in m.groups())
    changed = (f'  cold_saved:{typ} = const() {{"value":{value}}}\n'
               f'  cold_delta:{typ} = const() {{"value":1}}\n'
               f'  {var}:{typ} = int.add.wrap(cold_saved,cold_delta)\n')
    return module[:m.start()]+changed.encode()+module[m.end():]


def calls(image, positions):
    records = {}
    for pc in positions:
        word, = unpack_from("<I",image,pc)
        if word >> 26 == 37:
            dest = pc+4*(((word & 0x3ffffff)^0x2000000)-0x2000000)
            records[pc] = (word,dest)
    return records


def audit(src, out, older, entry):
    sys.path[:0] = [str(older),str(entry)]
    import bootstrap
    import check_entries
    seed = bootstrap.load(src)
    compiler = out/"hia-maker"
    executable = out/"hia-cross"
    signed = checked(compiler,SIGNED)
    other = checked(executable,EXPECTED["hia-cross"])
    for file in (compiler,executable):
        subprocess.run(["/usr/bin/codesign","--verify","--strict",file],check=True,timeout=30)
    stream = checked(src/"maker.stream",SELF)
    bundle = pack_sources(src)
    entries = json.loads((HERE/"entry.json").read_bytes())
    asm = check_entries.assembled(check_entries.CROSS)
    need(digest(asm) == "27ce1fa973c8449ca6a05b437e6e92cc51ac906e0660fa374216904319a18118", "ABI slots")
    mx = compiler_layout(older)

    def encode(raw):
        return bootstrap.safe_host_code(seed.encode(seed.parse(raw)))

    def check(kind,programs,keys,reference,stamp):
        is_maker = kind == "maker"
        bodies = list(map(encode,programs))
        expected = (lambda parts:mx.image(entries,parts)) if is_maker else (lambda parts:model(older,parts,asm))
        initial = expected(bodies)
        need(digest(initial) == stamp and reference[16384:len(initial)] == initial[16384:],"baseline")
        first = 16384+4*(len(entries) if is_maker else 53)
        starts = [first]
        for part in bodies:
            starts.append(starts[-1]+len(part))
        positions = range(16384,first,4) if is_maker else range(starts[1]-2176+100,starts[1],136)
        old = calls(initial,positions)
        need(len(old) == (25 if is_maker else 16),"call count")
        result = {}
        for i,label in enumerate(keys):
            trial = programs.copy()
            trial[i] = mutate(trial[i])
            code = bodies.copy()
            code[i] = encode(trial[i])
            delta = len(code[i])-len(bodies[i])
            need(0 < delta <= 512 and delta % 4 == 0,"variable length")
            raw = b"".join(trial) if is_maker else frame(trial)
            actual = invoke(compiler,raw)
            need(actual == expected(code) and actual != initial, ("whole image",label))
            shifted = delta if not is_maker and i == 0 else 0
            revised = calls(actual,[pc+shifted for pc in positions])
            changed = []
            for pc,(word,to) in old.items():
                movement = delta if to in starts[i+1:-1] else 0
                if movement != shifted:
                    changed.append(pc)
                need(revised[pc+shifted] == (word+(movement-shifted)//4,to+movement),"relocation")
            result[label] = dict(delta=delta,word_changes=len(changed),image=digest(actual))
        need(len(set(row["image"] for row in result.values())) == len(keys),"distinct binaries")
        return dict(variants=result,starts=starts,code_bytes=sum(map(len,bodies)),
                    module_stream_bytes=sum((len(b)+8192+65535)&-65536 for b in bodies),
                    calls=[[pc,*pair] for pc,pair in old.items()])

    host = check("maker",split(stream),HOST,signed,MAKER)
    members = unpack(bundle)
    dispatch = check("cross",members,CROSS_NAMES,other,SIX)
    head = members[0]
    changed = head.replace(b'{"value":45056}',b'{"value":45057}',1)
    need(changed != head,"first ABI slot marker")
    invalid = {
        "tag": b"HIACRS04"+bundle[8:],
        "extra": bundle+b"\n",
        "missing": bundle[:-1],
        "length": TAG+pack("<Q",1048577)+bundle[16:],
        "empty": TAG+bytes(8)+bundle[16:],
        "entry_marker":frame([changed]+members[1:]),
        "no_header":frame([b"other"+head[5:]]+members[1:]),
        "no_terminator":frame([head[:-1]+b"x"]+members[1:]),
    }
    for data in invalid.values():
        invoke(compiler,data,75)
    invoke(compiler,b"x"*8388609,74)
    return dict(maker=host,cross=dispatch,executed_variants=0,rejected=sorted(invalid)+["over_8_mib"])


if __name__ == "__main__":
    print(json.dumps(audit(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),indent=2,sort_keys=True))
