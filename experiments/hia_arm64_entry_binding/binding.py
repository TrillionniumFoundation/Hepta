# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""One explicit f0 binding. Match source AND object against a trusted ledger."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack, unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import aapcs
import runtime_index

TOOL = "a0b0a1e5963e65c1946572588e9b9da3653bb52b8e1aafffc9fd7f781045a445"
PROBE = "e2496e5b8704e2de18674c537dd0e1d9a8b599c273316da9b205e4153626db8a"
TEST_OBJECT = "f5a97843ac639e9ac7f94bf8c41ea44c90faa438b9feb70b3dcca7a3a42e0ef2"
STACK = 8 << 20
NAMES = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"


def need(ok,label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def profile(src):
    if not src.startswith(b"hia-asm.v1 ") or b"\nexports(" in src:
        return None
    signature = src.split(b"\n",2)[1]
    match = re.fullmatch(rb"fn f0\(v\d+:readbuf,v\d+:mutbuf,v\d+:mutbuf\) -> \(u32\) "
                         rb"effects\((read,write,trap|alloc,read,write,trap|read,write,alloc,trap)\) entry\(b\d+\)",signature)
    if match:
        return "owned" if b"alloc" in match[1] else "direct"
    return None


def layout(text,locals_,alias=None):
    # Independent reconstruction. The original local entries keep their
    # indices. The new alias is the sole STB_GLOBAL and has identical extent.
    out = bytearray(64)+text+bytes(-len(text)%8)
    sym = len(out)
    out.extend(bytes(24))
    strings = bytearray(1)
    entries = list(locals_)
    if alias:
        entries.append((alias,0,locals_[0][2]))
    for i,(name,off,n) in enumerate(entries):
        out.extend(pack("<IBBHQQ",len(strings),2 if i < len(locals_) else 18,0,1,off,n))
        strings.extend(name+b"\0")
    s = len(out)
    out.extend(strings)
    names = len(out)
    out.extend(NAMES)
    out.extend(bytes(-len(out)%8))
    table = len(out)
    out[:64] = pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",1,183,1,0,0,table,0,64,0,0,64,5,4)
    out.extend(bytes(64))
    for fields in [(1,1,6,0,64,len(text),0,0,4,0),(7,2,0,0,sym,s-sym,3,len(locals_)+1,8,24),
                   (15,3,0,0,s,len(strings),0,0,1,0),(23,3,0,0,names,len(NAMES),0,0,1,0)]:
        out.extend(pack("<IIQQQQIIQQ",*fields))
    return bytes(out)


def entry_shape(text,kind):
    # Scope: only the independently checked compiler profiles and the fixed
    # synthetic probe. ELF function type alone carries no HIA types.
    if kind == "direct":
        prologue = unpack_from("<4I",text)
        pages = (prologue[2] >> 10) & 4095
        need(8 <= pages <= 14 and prologue == (0xa9bf7bfd,0x910003fd,0xd14003ff | pages<<10,0xd2800ff0),
             "ordinary A64 entry")
        p = 16
        exits = [m.start() for m in re.finditer(pack("<I",0xd65f03c0),text) if not m.start()%4]
        need(exits and all(text[i-8:i] == pack("<II",0x910003bf,0xa8c17bfd) for i in exits),"return")
    else:
        wrapper = (0xd280800c,0xd14007ff,0xf90003fe,0xf100058c,0x54ffffa1,0x910043ea,
                   0x915003eb,0x94000004,0xf94003fe,0x915003ff,0xd65f03c0)
        need(unpack_from("<11I",text) == wrapper,"arena entry")
        p = 44
        while text[p:p+8] == pack("<II",0xd14007ff,0xf90003fe):
            p += 8
        need(52 <= p <= 44+20*8,"arena frame")
    # x0..x5 are spilled in order, starting at SP+1024.
    need(unpack_from("<6I",text,p) == tuple(0xf90003e0 | (128+i)<<10 | i for i in range(6)),"six arguments")


def proposal(src,obj,alias,entry,stack):
    kind = profile(src)
    need(kind and entry == "f0" and STACK <= stack < 1<<64,"three-buffer f0 and stack")
    need(re.fullmatch(rb"hia_[a-z0-9_]{1,59}",alias),"alias")
    need(512 <= len(obj) <= 1048480,"object size")
    table = len(obj)-320
    size, = unpack_from("<Q",obj,table+96)
    sym = (size+71) & -8
    names = re.findall(rb"^fn (\w+)\(",src,re.M)
    need(names[0] == b"f0" and len(names) == len(set(names)) <= 192 and alias not in names,"locals")
    need(64+size <= table and sym+24*(len(names)+1) <= table,"sections")
    body = obj[64:64+size]
    loc = []
    cursor = 0
    for i,key in enumerate(names,1):
        offset,n = unpack_from("<QQ",obj,sym+24*i+8)
        need(offset == cursor and n > 0 and n%4 == 0,"function extent")
        cursor += n
        loc.append((key,offset,n))
    need(cursor == size and layout(body,loc) == obj,"original object bytes")
    entry_shape(body[:loc[0][2]],kind)
    demand = aapcs.local_frames(body,loc,kind)
    need(demand <= stack,"stack envelope")
    packet = pack("<8s8s8sQQ",b"HIAF0V01",b"f0",b"RWWU32LE",stack,len(alias))+alias+obj
    need(len(packet) <= 1<<20,"input budget")
    return packet,layout(body,loc,alias),demand


def trusted(cold,root,ledger):
    e = root/"experiments"
    result = {(PROBE,TEST_OBJECT)}
    table = json.loads(cold.pin(e/"hia_arm64_source_single/results.json",cold.TREE))["cases"]
    rows = cold.pin(e/"hia_arm64_regions/result.jsonl",cold.REGION)
    result.update((r["source"],table[r["path"]]["object"]) for r in map(json.loads,rows.splitlines())
                  if r["group"] == "tree")
    if ledger is not None:
        result.update((s,o) for _,s,o in runtime_index.checked(cold,root,read(ledger)) if o != "-")
    return result


def bind(cold,tool,approved,src,obj,alias,entry,stack):
    need((digest(src),digest(obj)) in approved,"unregistered source/object pair")
    packet,want,demand = proposal(src,obj,alias,entry,stack)
    got = cold.guest(tool,packet)
    need(got == want,"whole derived ELF")
    return got,demand


def read(path):
    with path.open("rb") as f:
        raw = f.read((1<<20)+1)
    need(len(raw) <= 1<<20,"file limit")
    return raw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("hepta","binder","source","object","out"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--runtime-ledger",type=Path)
    p.add_argument("--select",required=True,choices=["f0"])
    p.add_argument("--alias",required=True)
    p.add_argument("--available-stack",type=int,required=True)
    a = p.parse_args()
    sys.path.insert(0,str((a.hepta/"experiments/hia_arm64_cold_start").resolve()))
    import verify as cold
    tool = a.binder.resolve(strict=True)
    cold.pin(tool,TOOL)
    result,_ = bind(cold,tool,trusted(cold,a.hepta,a.runtime_ledger),read(a.source),read(a.object),
                  a.alias.encode("ascii"),a.select,a.available_stack)
    with a.out.open("xb") as f:
        f.write(result)
    print(digest(result))


if __name__ == "__main__":
    main()
