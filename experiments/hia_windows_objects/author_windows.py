# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Re-author only the fixed HIA writer. This is not in either object build path."""
import ast
from pathlib import Path
import sys

# The last five unreachable helpers reserve the five HIA Darwin binder records.
# The first seven functions require no imports. All address arithmetic is u64.
PROGRAM = """
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 400 or n > 1048576 or length(o) < 4194304 or length(w) < 4194304:
        return INVALID
    if load_word(s,0) != 0x10102464c457f or load_word(s,16) != 0x100b70001:
        return INVALID
    table = load_word(s,40)
    if table < 80 or table+320 != n or table > n:
        return INVALID
    size = load_word(s,table+96)
    sym = load_word(s,table+152)
    used = load_word(s,table+160)
    strings = load_word(s,table+216)
    if size < 16 or size > table-64 or (size & 3) != 0:
        return INVALID
    if load_word(s,table+88) != 64 or sym < 64+size or sym > table:
        return INVALID
    if used < 48 or used > 24576 or used > table-sym or strings < sym+used or strings >= table:
        return INVALID
    fill_range(o,0,4194304,0)
    count = convert(s,o,w,size)
    if count < 1 or count > 1024:
        return INVALID
    end = load_word(w,2097152+count*32)
    if fix_calls(s,o,w,size) != 1:
        return INVALID
    xstart = 140+end
    pstart = unwind(o,w,count,xstart)
    if pstart <= xstart or pstart > 3145728:
        return INVALID
    reloc = pstart+count*8
    names = reloc+count*20
    i = 0
    while i < count:
        slot = 2097152+i*32
        store_word(o,pstart+i*8,load_word(w,slot) | (load_word(w,slot+24) << 32))
        store_word(o,reloc+i*20,i*8)
        store_word(o,reloc+i*20+8,2 | ((i*8+4) << 16) | (1 << 48))
        store_word(o,reloc+i*20+16,2 << 16)
        i = i+1
    section(o,20,0x747865742e,140,end,0x60500020)
    section(o,60,0x61746164782e,xstart,pstart-xstart,0x40300040)
    section(o,100,0x61746164702e,pstart,count*8,0x40300040)
    store_word(o,124,reloc)
    word(o,132,count*2)
    return symbols(s,o,w,sym,used,strings,names,size)

def word(o:mutbuf,p:u64,v:u64) -> u64:
    store(o,p,v)
    store(o,p+1,v >> 8)
    store(o,p+2,v >> 16)
    store(o,p+3,v >> 24)
    return 1

def section(o:mutbuf,p:u64,name:u64,start:u64,size:u64,flags:u64) -> u64:
    store_word(o,p,name)
    store_word(o,p+16,size | (start << 32))
    word(o,p+36,flags)
    return 1

def convert(s:readbuf,o:mutbuf,w:mutbuf,size:u64) -> u64:
    mode = choose((load_word(s,64) & 4294967295) == 0xa9bf7bfd,1,2)
    pos = 0
    dest = 0
    count = 0
    ep = 2162688
    while pos < size:
        pair = load_word(s,pos+64)
        insn = pair & 4294967295
        store_word(w,pos*2,dest)
        if pair == 0x910003fda9bf7bfd or pair == 0xf90003fed14007ff:
            if count >= 1024:
                return 0
            pages = 0
            if mode == 1:
                sub = load_word(s,pos+72) & 4294967295
                if pair != 0x910003fda9bf7bfd or (sub & 0xffc003ff) != 0xd14003ff:
                    return 0
                pages = (sub >> 10) & 4095
                pos = pos+12
            else:
                while pos < size and load_word(s,pos+64) == 0xf90003fed14007ff:
                    pages = pages+1
                    pos = pos+8
            if pages < 1 or pages > 16:
                return 0
            slot = 2097152+32*count
            store_word(w,slot,dest)
            store_word(w,slot+8,pages)
            store_word(w,slot+16,ep)
            count = count+1
            store_word(o,140+dest,0x910003fda9bf7bfd)
            dest = dest+8
            j = 0
            while j < pages:
                store_word(o,140+dest,0xf90003ffd14007ff)
                dest = dest+8
                j = j+1
        elif insn == 0x910003bf or insn == 0xf94003fe:
            if count == 0 or ep >= 3145728 or (load_word(s,pos+72) & 4294967295) != 0xd65f03c0:
                return 0
            if mode == 1:
                if pair != 0xa8c17bfd910003bf:
                    return 0
            else:
                amount = load_word(w,2097128+32*count)
                if insn != 0xf94003fe or (pair >> 32) != (0x914003ff | (amount << 10)):
                    return 0
            store_word(w,ep,dest)
            ep = ep+8
            store_word(o,140+dest,0xa8c17bfd910003bf)
            store_word(o,148+dest,0xd65f03c0)
            dest = dest+12
            pos = pos+12
        elif pair == 0xd2800bc8d2800ac0:
            if mode != 1 or pos < 4 or (load_word(s,pos+72) & 4294967295) != 0xd4000001:
                return 0
            if (load_word(s,pos+60) & 0xfffffff0) != 0x54000080:
                return 0
            store_word(o,140+dest,0xd4200ac0d4200ac0)
            store_word(o,148+dest,0xd4200ac0)
            pos = pos+12
            dest = dest+12
        else:
            if (insn & 0xffe0001f) == 0xd4000001 or insn == 0xd65f03c0 or count == 0:
                return 0
            store_word(o,140+dest,insn)
            pos = pos+4
            dest = dest+4
    if pos != size:
        return 0
    store_word(w,2097152+32*count,dest)
    store_word(w,2097168+32*count,ep)
    return count

def fix_calls(s:readbuf,o:mutbuf,w:mutbuf,size:u64) -> u64:
    pos = 0
    while pos < size:
        insn = load_word(s,64+pos) & 4294967295
        if (insn >> 26) == 37:
            old = (pos+(insn << 2)) & 268435455
            if old >= size:
                return 0
            pair = load_word(s,64+old)
            if pair != 0x910003fda9bf7bfd and pair != 0xf90003fed14007ff:
                return 0
            at = load_word(w,pos*2)
            target = load_word(w,old*2)
            word(o,140+at,0x94000000 | (((target-at) >> 2) & 67108863))
        pos = pos+4
    return 1

def unwind(o:mutbuf,w:mutbuf,count:u64,xstart:u64) -> u64:
    i = 0
    at = xstart
    while i < count:
        slot = 2097152+32*i
        store_word(w,slot+24,at-xstart)
        start = load_word(w,slot)
        units = (load_word(w,slot+32)-start) >> 2
        pages = load_word(w,slot+8)
        ep = load_word(w,slot+16)
        limit = load_word(w,slot+48)
        number = (limit-ep) >> 3
        codewords = (3*pages+6) >> 2
        if units > 262143 or number > 65535:
            return 0
        if number <= 31:
            word(o,at,units | (number << 22) | (codewords << 27))
            at = at+4
        else:
            store_word(o,at,units | (number << 32) | (codewords << 48))
            at = at+8
        while ep < limit:
            offset = (load_word(w,ep)-start) >> 2
            word(o,at,offset | ((pages*3) << 22))
            at = at+4
            ep = ep+8
        pad = at+4*codewords
        j = 0
        while j < pages:
            store(o,at,227)
            store(o,at+1,193)
            store(o,at+2,0)
            at = at+3
            j = j+1
        store(o,at,225)
        store(o,at+1,129)
        store(o,at+2,228)
        at = at+3
        while at < pad:
            store(o,at,227)
            at = at+1
        i = i+1
    return at

def symbols(s:readbuf,o:mutbuf,w:mutbuf,sym:u64,used:u64,strings:u64,names:u64,size:u64) -> u64:
    end = sym+used
    src = sym+24
    dst = names+36
    store_word(o,names,0x747865742e)
    store(o,names+12,1)
    store(o,names+16,3)
    store_word(o,names+18,0x61746164782e)
    store(o,names+30,2)
    store(o,names+34,3)
    number = 2
    while src < end:
        info = byte(s,src+4)
        if info == 2 or info == 18:
            number = number+1
        elif info != 3:
            return INVALID
        src = src+24
    if src != end or number < 3:
        return INVALID
    first = names+number*18
    tail = first+4
    src = sym+24
    while src < end:
        info = byte(s,src+4)
        if info == 2 or info == 18:
            old = load_word(s,src+8)
            if old >= size or (old & 3) != 0:
                return INVALID
            entry = load_word(s,64+old)
            if entry != 0x910003fda9bf7bfd and entry != 0xf90003fed14007ff:
                return INVALID
            value = load_word(w,old*2)
            idx = strings+(load_word(s,src) & 4294967295)
            start = idx
            while idx < length(s) and byte(s,idx) != 0:
                if idx-start >= 255:
                    return INVALID
                idx = idx+1
            if idx == start or idx >= length(s):
                return INVALID
            place = dst
            if idx-start > 8:
                word(o,dst+4,tail-first)
                place = tail
                tail = tail+(idx-start)+1
            j = 0
            while j < idx-start:
                store(o,place+j,byte(s,start+j))
                j = j+1
            store_word(o,dst+8,value | (1 << 32) | (32 << 48))
            store(o,dst+16,choose(info == 2,3,2))
            dst = dst+18
        src = src+24
    store_word(o,0,0x3aa64)
    store_word(o,8,names | (number << 32))
    word(o,first,tail-first)
    return tail

def stub0(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, dest:u64) -> u64:
    return 45056

def stub1(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, dest:u64) -> u64:
    return 45057

def stub2(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, dest:u64) -> u64:
    return 45058

def stub3(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, dest:u64) -> u64:
    return 45059

def stub4(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, dest:u64) -> u64:
    return 45060
"""


def author(root):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_selfhost import Builder, total_scalar_functions
    nodes = ast.parse(PROGRAM.replace("INVALID", "4294967295")).body
    names = {node.name: f"f{i}" for i, node in enumerate(nodes)}
    sigs = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
            for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = Builder(node, names, sigs, total)
        b.statements(node.body)
        functions.append(dict(name=names[node.name], params=[b.param(v) for v in b.params],
                              returns=[b.returns], effects=["read", "write", "trap"],
                              entry="b0", blocks=b.blocks))
    doc = dict(schema="hepta.hia.program.v9", module="selfhost_exec", functions=functions)
    return render_assembly(doc).encode()


if __name__ == "__main__":
    sys.stdout.buffer.write(author(Path(sys.argv[1]).resolve(strict=True)))
