# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check one Darwin request path of the pinned unsigned tool with opaque HIA callees."""
from collections import Counter
import json
from pathlib import Path
from struct import unpack_from
import sys

import z3 as z

HERE = Path(__file__).resolve().parent
M = 1 << 20
BASE = 0x810000
OUT, AUX = BASE+0x410000, BASE+0x820000
LOWER, NORM = BASE+0x1640000, BASE+0x1750000
OBJECT, TABLE = BASE+0x1c70000, BASE+0x3c80000
RENDER, WORK = BASE+0x6200000, BASE+0x8200000
IMAGE = "dbe10aae2a714dac0d9be2d46cb4c4ddb0830b28da40232fd8556ef169bff9c9"


def require(ok, info):
    if not ok:
        raise ValueError(info)


def displacement(value, width):
    return value - (1 << width) if value >> (width-1) else value


def prove(words, entries):
    """Offsets use input address 0. The argument gives logical bytes after the 8-byte marker."""
    size,first,tag,a,b,admit,norm,obj,text = z.Ints("size first tag lower1 lower2 admit norm obj text")
    returns = {0:tag,1:a,2:b,3:admit,4:norm,5:obj,9:text}
    valid = z.And(size > 0, size+8 <= M, first >= 0, first < 256,
                  *[z.And(v >= 0,v < 1<<32) for v in returns.values()])
    lower = z.If(tag == 2,a,b)
    effective = z.If(tag == 1,size,lower)
    start = z.If(tag == 1,8,LOWER)
    success = z.And(first == 123,tag >= 1,tag <= 3,
                    z.Or(tag == 1,z.And(lower > 0,lower <= 262144)),
                    admit == 0,norm == effective,norm > 0,
                    obj > 0,obj <= M,obj % 8 == 0,text > 0,text <= M)
    args = {
        0:(8,size,OUT,4*M,AUX,4*M),
        1:(8,size,LOWER,M,AUX,4*M),
        2:(8,size,LOWER,M,AUX,4*M),
        3:(start,effective,OUT,4*M,AUX,4*M),
        4:(start,effective,NORM,M,AUX,4*M),
        5:(NORM,effective,OBJECT,32*M,TABLE,16*M),
        9:(NORM,effective,RENDER,32*M,WORK,64*M),
    }
    engine = z.Solver()
    engine.set(timeout=5000)
    engine.add(valid)
    counts = Counter()

    def feasible(expr):
        engine.push()
        engine.add(expr)
        result = engine.check()
        engine.pop()
        require(result != z.unknown,"undecided")
        return result == z.sat

    # Only these small loops and standard stack operations are summarized.
    require(words[438:443] == (0xd2a0080a,0xf800853f,0xf100214a,0x54ffffc1,0xd65f03c0),
            "clear exactly 4 MiB in eight-byte units")
    require(words[471:476] == (0x3840152c,0x3800154c,0xf100056b,0x54ffffa1,0x17ffffd8),
            "one-byte copy and return")
    require(words[434:438] == (0x12800020,0xa94453f3,0xa8c57bfd,0xd65f03c0),"epilogue")
    require(words[239] == 0x12800020 and words[216:218] == (0x9400001d,0x14000017),
            "reject and lift call")
    require(words[246:249] == (0xa9bb7bfd,0x910003fd,0xa90453f3),"new frame")
    require(words[83:86] == (0xf100203f,0x54000389,0xf9400008)
            and words[90:92] == (0xeb09011f,0x54000f00),"entry header")
    marker = 0
    for i,w in enumerate(words[86:90]):
        require(w & ~0x1fffe0 == (0xd2800009 if not i else 0xf2800009+(i<<21)),"header load")
        marker |= ((w >> 5) & 65535) << (16*i)
    require(marker.to_bytes(8,"little") == b"lift-v1\n","marker")

    todo = [(211,z.BoolVal(True),{0:0,1:size+8,2:OUT,3:4*M,4:AUX,5:4*M,28:BASE},{},(),None,0)]
    finished = []
    while todo:
        pc,path,r,stack,seen,flags,steps = todo.pop()
        while True:
            steps += 1
            require(steps < 145 and 0 <= pc < len(words),"finite lift path")
            if pc in (239,434,471):
                accepted = pc == 471
                if feasible(z.And(path,z.Xor(success,accepted))):
                    raise ValueError("result contract")
                if accepted:
                    routes = {(0,3,4,5,9):1,(0,1,3,4,5,9):2,(0,2,3,4,5,9):3}
                    require(seen in routes,"ordered HIA calls")
                    bad = z.Or(tag != routes[seen],r[0] != text,r[11] != text,
                               r[9] != RENDER,r[10] != OUT)
                    require(not feasible(z.And(path,bad)),"copy registers")
                    counts["accept"] += 1
                else:
                    counts["reject"] += 1
                finished.append(path)
                break
            w = words[pc]
            dest,src,other = w&31,(w>>5)&31,(w>>16)&31
            nxt = pc+1
            if pc == 216:
                nxt = 245
            elif pc == 246:
                nxt = 249
            elif w == 0x39400008:
                require(pc == 213 and r[0] == 8,"one payload byte")
                r[8] = first
            elif w >> 26 == 37:  # BL with a statically resolved target
                to = pc+displacement(w & 0x3ffffff,26)
                if to == 438:
                    require(r[9] in (OUT,AUX),"clear location")
                    r.pop(9,None)
                    r.pop(10,None)
                else:
                    index = entries.index(to)
                    need = [r[k] == v for k,v in enumerate(args[index])]
                    if index == 9:
                        need.append(stack["descriptor"] == (M,128))
                    require(not feasible(z.And(path,z.Not(z.And(*need)))),("ABI",pc,index))
                    seen += (index,)
                    counts["call_arguments"] += 1
                    r = {i:v for i,v in r.items() if i >= 19}
                    r[0] = returns[index]
                flags = None
            elif w >> 26 == 5:
                nxt = pc+displacement(w & 0x3ffffff,26)
            elif w & 0xff000010 == 0x54000000 or w & 0x7e000000 == 0x34000000:
                if w >> 24 == 0x54:
                    left,right = flags
                    take = {0:left == right,1:left != right,3:left < right,8:left > right,9:left <= right}[w&15]
                else:
                    # The touched values fit in 32 bits in either W or X form.
                    take = r[dest] != 0 if w & (1<<24) else r[dest] == 0
                branch = pc+displacement((w >> 5) & 0x7ffff,19)
                for outcome,target in ((take,branch),(z.Not(take),nxt)):
                    guard = z.And(path,outcome)
                    if feasible(guard):
                        todo.append((target,guard,r.copy(),stack.copy(),seen,flags,steps))
                break
            elif w & 0xff800000 in (0x91000000,0xd1000000,0x71000000,0xf1000000):
                imm = (w>>10)&4095
                if w>>22 & 1:
                    imm *= 4096
                if w & (1<<29):
                    require(dest == 31,"CMP immediate")
                    flags = (r[src],imm)
                else:
                    r[dest] = r[src] + (-imm if w & (1<<30) else imm)
            elif w & 0xffe0fc00 == 0x8b000000:
                r[dest] = r[src]+r[other]
            elif w & 0xff800000 == 0xd2800000:
                r[dest] = ((w>>5)&65535) << (16*((w>>21)&3))
            elif w & 0x7fe0ffe0 == 0x2a0003e0:
                r[dest] = r[other]
            elif w == 0x6b01001f:
                flags = (r[0],r[1])
            elif w == 0x7200081f:
                flags = (r[0]%8,0)
            elif w & 0xff800000 == 0xa9000000 and src == 31:
                at = ((w>>15)&127)*8
                right = (w>>10)&31
                require(at in (16,32,48),"local pair")
                if w & (1<<22):
                    r[dest],r[right] = stack[at],stack[at+8]
                else:
                    stack[at],stack[at+8] = r[dest],r[right]
            elif w & 0xbfc003e0 == 0xb94003e0:
                r[dest] = stack[((w>>10)&4095) * (8 if w & (1<<30) else 4)]
            elif w == 0xa9032889:
                require(r[4] == WORK,"renderer state")
                stack["descriptor"] = (r[9],r[10])
            else:
                raise ValueError(("unmodeled",pc,hex(w)))
            pc = nxt

    require(counts["accept"] == 3 and not feasible(z.Not(z.Or(*finished))),"coverage")
    return dict(counts)


def check(kit):
    sys.path.insert(0,str(kit))
    from cold import STREAM,read,seed_build,digest
    require(z.get_version_string() == "4.15.4","Z3 version")
    image,bodies = seed_build(kit,read(kit/"round.stream",STREAM))
    require(digest(image) == IMAGE,"pinned compiler")
    words = unpack_from("<532I",image,16384)
    entries = [532+sum(len(b)//4 for b in bodies[:i]) for i in range(11)]
    counts = prove(words,entries)
    # A changed length guard or admission branch must invalidate the contract.
    controls = []
    for pc,mask in ((302,1<<24),(316,1),(331,1),(466,1)):
        changed = list(words)
        changed[pc] ^= mask
        try:
            prove(tuple(changed),entries)
        except ValueError as error:
            controls.append([pc,str(error)])
        else:
            raise ValueError("undetected control")
    return dict(unsigned=IMAGE,solver=z.get_version_string(),paths=counts,
                offline_controls=controls,executed_outputs=0)


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
