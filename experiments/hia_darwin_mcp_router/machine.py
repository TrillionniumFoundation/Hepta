# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Path check of the actual Mac command between receipt of a request and its first HIA call."""
import json
from pathlib import Path
from struct import unpack_from
import sys

import z3 as z

M = 1048576
IMAGE = "0ab37e00ed82e626a7eab02f5d28e33b6bc969586f4dd3fa0eb90d50591f92f8"
ROUTES = {b"@front1\n":2,b"@m-reg1\n":19,b"@wcheck\n":20,b"@rpc-v1\n":21}
BOOT = int.from_bytes(b"HIAJSL08","little")


def need(ok,why):
    if not ok:
        raise ValueError(why)


def dispatch(words,entries,packet=False):
    n,head = z.Ints("length first_word")
    solver = z.Solver()
    solver.set(timeout=5000)
    solver.add(n >= 0,n <= 8*M,head >= 0,head < (1<<64))

    def sat(condition):
        solver.push()
        solver.add(condition)
        answer = solver.check()
        solver.pop()
        need(answer != z.unknown,"undecided")
        return answer == z.sat

    # Contracts are specified independently in bytes, relative to the start of the input.
    role = z.If(n <= M,0,-1)
    for name,index in ROUTES.items():
        hit = z.And(n >= 8,n <= M+8,head == int.from_bytes(name,"little"))
        role = z.If(hit,index,role)
    role = z.If(z.And(n > M+8,head == BOOT),18,role)
    args = {index:(8,n-8,0x110000,M,0x210000,M) for index in ROUTES.values()}
    args[21] = (8,n-8,0x1640000,M,0x1740000,M)
    args.update({0:(0,n,0x110000,14*M,0xf10000,6*M),
                 18:(0,n,0x810000,8*M,0x1020000,4*M)})
    todo = [(21,z.BoolVal(True),{19:n,28:0},None)]
    if packet:
        # Fresh symbolic values at return from the HIA parser. Preserve x21 and x28 per AAPCS64.
        result,kind,off,size = z.Ints("returned kind offset size")
        solver.add(result >= 0,result < (1<<32))
        for value in (kind,off,size):
            solver.add(value >= 0,value < (1<<64))
        good = z.And(88 <= result,result <= 262144,kind <= 5)
        valid = z.And(88 <= off,off < result,off+size == result)
        which = z.If(z.Or(kind == 2,kind == 4),0,2)
        role = z.If(good,z.If(kind < 2,-2,z.If(valid,which,-1)),-1)
        args = {0:(0x1640000+off,size,0x110000,14*M,0xf10000,6*M),
                2:(0x1640000+off,size,0x110000,M,0x210000,M)}
        todo = [(118,z.BoolVal(True),{0:result,21:0x1640000,28:0},None)]
    done = []
    endpoints = []
    while todo:
        pc,path,r,flags = todo.pop()
        for _ in range(64):
            need(0 <= pc < len(words),"control offset")
            w = words[pc]
            dst,src,other = w&31,(w>>5)&31,(w>>16)&31
            next_pc = pc+1
            if packet and pc in (80,160):
                need(w == (0x52800960 if pc == 80 else 0xaa1503f4),"control endpoint")
                target = -1 if pc == 80 else -2
                need(not sat(z.And(path,role != target)),"destination or arguments")
                done.append(path)
                endpoints.append([pc,target])
                break
            if pc == 19 or w>>26 == 37:
                if pc == 19:
                    need(w == 0x52800940,"exit 74")
                    target = -1
                    equal = role == -1
                else:
                    target = entries.index(pc+(w&0x3ffffff))
                    equal = z.And(role == target,*[r[i] == v for i,v in enumerate(args[target])])
                    regions = [(r[i],r[i+1]) for i in ((2,4,0) if packet else (0,2,4))]
                    bad = [a+b > c for (a,b),(c,_) in zip(regions,regions[1:])]
                    bad += [a+b > 30*M for a,b in regions]
                    need(not sat(z.And(path,z.Or(*bad))),"ranges")
                need(not sat(z.And(path,z.Not(equal))),"destination or arguments")
                done.append(path)
                endpoints.append([pc,target])
                break
            if w & 0xff000010 == 0x54000000:
                left,right = flags
                condition = {0:left == right,1:left != right,2:left >= right,3:left < right,
                             8:left > right,9:left <= right}[w&15]
                relative = (w >> 5) & 0x7ffff
                branch = pc+(relative if relative < 1<<18 else relative-(1<<19))
                for c,to in ((condition,branch),(z.Not(condition),next_pc)):
                    guard = z.And(path,c)
                    if sat(guard):
                        todo.append((to,guard,r.copy(),flags))
                break
            if packet and w == 0x360000c9:
                # tbz w9, #0, +24
                for guard,to in ((r[9]%2 == 0,pc+6),(r[9]%2 == 1,next_pc)):
                    branch = z.And(path,guard)
                    if sat(branch):
                        todo.append((to,branch,r.copy(),flags))
                break
            if packet and w == 0xf94006a9:
                need(r[21] == 0x1640000 and not sat(z.And(path,result < 16)),"kind read")
                r[9] = kind
            elif packet and w == 0xa94486a8:
                need(r[21] == 0x1640000 and not sat(z.And(path,result < 88)),"offset read")
                r[8],r[1] = off,size
            elif packet and w == 0x2a0003f3:
                r[19] = r[0]
            elif packet and w in (0xeb13011f,0xeb01015f):
                flags = (r[src],r[other])
            elif packet and w == 0xcb08026a:
                need(not sat(z.And(path,r[src] < r[other])),"command subtract")
                r[dst] = r[src]-r[other]
            elif w == 0xf9400008:
                need(not sat(z.And(path,z.Or(r[0] != 0,n < 8))),"word read")
                r[8] = head
            elif w == 0xeb09011f:
                flags = (r[8],r[9])
            elif w & 0xff800000 in (0x71000000,0x91000000,0xd1000000,0xf1000000):
                imm = (w>>10)&4095
                if (w>>22)&1:
                    imm *= 4096
                if w & (1<<29):
                    need(dst == 31,"compare")
                    flags = (r[src],imm)
                elif w & (1<<30):
                    need(not sat(z.And(path,r[src] < imm)),"subtract")
                    r[dst] = r[src]-imm
                else:
                    r[dst] = r[src]+imm
            elif w & 0xff800000 in (0xd2800000,0xf2800000):
                shift = 16*((w>>21)&3)
                old = r[dst] if w & (1<<29) else 0
                need(type(old) is int,"immediate")
                r[dst] = (old & ~(65535<<shift)) | (((w>>5)&65535)<<shift)
            elif w & 0xffe0ffe0 == 0xaa0003e0:
                r[dst] = r[other]
            elif w & 0xffe0fc00 == 0x8b000000:
                r[dst] = r[src]+r[other]
            else:
                raise ValueError(("instruction",pc,hex(w)))
            pc = next_pc
        else:
            raise ValueError("path limit")
    need(not sat(z.Not(z.Or(*done))),"path coverage")
    return sorted(endpoints)


def check(kit):
    sys.path.insert(0,str(kit))
    from build import FIRST,digest,frame,seed_build
    need(z.get_version_string() == "4.15.4","solver")
    image,codes = seed_build(kit,frame(kit),FIRST)
    need(digest(image) == IMAGE,"fixed program")
    words = unpack_from("<240I",image,16384)
    entries = [240+sum(len(c)//4 for c in codes[:i]) for i in range(22)]
    expected = dispatch(words,entries)
    packets = dispatch(words,entries,True)
    controls = []
    for pc,mask in ((29,32),(40,1),(87,1024),(111,32),(114,32),(137,1024),(139,32),(145,1024)):
        variant = list(words)
        variant[pc] ^= mask
        try:
            dispatch(variant,entries,pc >= 118)
        except ValueError as error:
            need(str(error) in ("destination or arguments","ranges"),"mutation")
            controls.append([pc,str(error)])
        else:
            raise ValueError("undetected variation")
    return dict(compiler=IMAGE,solver=z.get_version_string(),feasible_endpoints=expected,packet_endpoints=packets,
                offline_controls=controls,applications_executed=0)


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
