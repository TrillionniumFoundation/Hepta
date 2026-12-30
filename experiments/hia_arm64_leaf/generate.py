# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional authoring pass for the HIAREG02 leaf assembler."""
import importlib.util
from pathlib import Path
import re
import sys

TARGETS = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
           "arm64-apple-ios16.0","aarch64-pc-windows-msvc")
# Formats 1-10 determine operand count, definition and flag requirements.
OPS = {
    "lit":(1,0),"mov":(2,0x2a0003e0),"not":(2,0x2a2003e0),"neg":(2,0x4b0003e0),
    "add":(3,0x0b000000),"sub":(3,0x4b000000),"mul":(3,0x1b007c00),
    "and":(3,0x0a000000),"orr":(3,0x2a000000),"eor":(3,0x4a000000),
    "madd":(4,0x1b000000),"add.i":(5,0x11000000),"sub.i":(5,0x51000000),
    "add.lsl":(6,0x0b000000),"sub.lsl":(6,0x4b000000),
    "tst.1":(7,0x7200001f),"cmp":(8,0x6b00001f),
    "lsl":(10,0x53000000),
}
OPS.update({"sel."+s:(9,0x1a800000|(c<<12)) for s,c in
            [("eq",0),("ne",1),("hs",2),("lo",3),("hi",8),("ls",9)]})

MAIN = """
def assemble(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n < 36 or n > 4128 or length(o) < 4096:
        return BAD
    profile = target(s)
    if profile == 0:
        return BAD
    base = profile & 255
    platform = profile >> 8
    if n < base + 17 or n > base + 4096:
        return BAD
    if load_word(s,base) != HEADER or byte(s,base+8) != 32 or byte(s,base+10) != 32:
        return BAD
    arity = byte(s,base+9)
    if arity < 49 or arity > 54:
        return BAD
    i = base+11
    while i < n and byte(s,i) != 10:
        ch = byte(s,i)
        if (ch < 65 or ch > 90) and (ch < 97 or ch > 122):
            if i == base+11 or (ch != 95 and (ch < 48 or ch > 57)):
                return BAD
        i = i+1
    if i == base+11 or i > base+74 or i >= n:
        return BAD
    size = i-base-11
    i = i+1
    zero = 0
    while zero < 4096:
        store_word(o,zero,0)
        zero = zero+8
    pc = 64
    if platform == 2 or platform == 3:
        pc = 320
    result = body(s,o,i,arity-48,pc)
    if result == 0:
        return BAD
    if platform == 2:
        return macho(o,s,base,size,result,1,13)
    if platform == 3:
        return macho(o,s,base,size,result,2,16)
    if platform == 4:
        return coff(s,o,base,size,result)
    return wrap(s,o,base,size,result)

def body(s:readbuf,o:mutbuf,i:u64,arity:u64,pc:u64) -> u64:
    n = length(s)
    defined = (1 << arity) - 1
    flags = 0
    steps = 0
    while i+4 <= n:
        if i+4 == n:
            if byte(s,i) != 114 or byte(s,i+1) != 101 or byte(s,i+2) != 116 or byte(s,i+3) != 10:
                return 0
            store_word(o,pc,0xd65f03c0)
            return pc+4
        if steps >= 128:
            return 0
        steps = steps+1
        start = i
        token = 0
        while i < n and byte(s,i) != 32:
            ch = byte(s,i)
            if ch < 33 or ch > 126 or i-start >= 7:
                return 0
            token = (token << 8) | ch
            i = i+1
        spec = lookup(token)
        kind = spec >> 32
        if kind == 0:
            return 0
        opcode = spec & 4294967295
        count = 3
        if kind == 1 or kind == 7:
            count = 1
        elif kind == 2 or kind == 5 or kind == 8 or kind == 10:
            count = 2
        elif kind == 4:
            count = 4
        regs = 0
        k = 0
        while k < count:
            if i+3 > n or byte(s,i) != 32 or byte(s,i+1) != 119:
                return 0
            digit = byte(s,i+2)
            if digit < 48 or digit > 57:
                return 0
            r = digit-48
            if k != 0 or kind == 7 or kind == 8:
                if (defined & (1 << r)) == 0:
                    return 0
            regs = regs | (r << (k*4))
            k = k+1
            i = i+3
        rd = regs & 15
        rn = (regs >> 4) & 15
        rm = (regs >> 8) & 15
        ra = regs >> 12
        imm = 0
        if kind == 1 or kind == 5 or kind == 6 or kind == 10:
            if i+2 > n or byte(s,i) != 32:
                return 0
            i = i+1
            first = i
            while i < n and byte(s,i) != 10:
                digit = byte(s,i)
                if digit < 48 or digit > 57 or i-first >= 10:
                    return 0
                if i > first and byte(s,first) == 48:
                    return 0
                imm = imm*10+digit-48
                i = i+1
            if first == i or imm > 4294967295:
                return 0
        if i >= n or byte(s,i) != 10:
            return 0
        i = i+1
        if kind != 7 and kind != 8:
            defined = defined | (1 << rd)
        if kind == 1:
            pc = literal(o,pc,rd,imm)
        else:
            ins = opcode | rd | (rn << 5) | (rm << 16)
            if kind == 2:
                ins = opcode | rd | (rn << 16)
            elif kind == 4:
                ins = ins | (ra << 10)
            elif kind == 5:
                if imm > 4095:
                    return 0
                ins = ins | (imm << 10)
            elif kind == 6:
                if imm > 31:
                    return 0
                ins = ins | (imm << 10)
            elif kind == 7:
                ins = opcode | (rd << 5)
                flags = 1
            elif kind == 8:
                ins = opcode | (rd << 5) | (rn << 16)
                flags = 2
            elif kind == 9:
                if flags == 0 or (flags == 1 and (opcode & 61440) > 4096):
                    return 0
            elif kind == 10:
                if imm > 31:
                    return 0
                ins = ins | (((32-imm) & 31) << 16) | ((31-imm) << 10)
            store_word(o,pc,ins)
            pc = pc+4
    return 0

def coff(s:readbuf,o:mutbuf,base:u64,size:u64,end:u64) -> u32:
    store_word(o,0,0x1aa64)
    store_word(o,8,end | (1<<32))
    store_word(o,20,0x747865742e)
    store_word(o,36,(end-64) | (64<<32))
    store_word(o,56,0x60500020)
    store_word(o,end+12,1 | (32<<16) | (2<<32))
    dst = end
    extra = 4
    if size > 8:
        store_word(o,end,4<<32)
        dst = end+22
        extra = size+5
    store_word(o,end+18,extra)
    i = 0
    while i < size:
        store(o,dst+i,byte(s,base+11+i))
        i = i+1
    return end+18+extra
"""


def generate(root):
    tree = root/'experiments'
    sys.path[:0] = [str(tree/'hia_a64_self'), str(root)]
    from author import source
    spec = importlib.util.spec_from_file_location("reg01",tree/"hia_register_arm64"/"generate.py")
    reg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reg)
    code = MAIN + "\ndef lookup(token:u64) -> u64:\n"
    for key,(kind,mask) in OPS.items():
        code += f"    if token == {int.from_bytes(key.encode(),'big')}:\n        return {(kind<<32)|mask}\n"
    code += "    return 0\n\ndef target(s:readbuf) -> u64:\n"
    for index,name in enumerate(TARGETS):
        tag = (name+"\n").encode()
        k = len(tag)//8*8
        tests = [f"load_word(s,{j}) == {int.from_bytes(tag[j:j+8],'little')}" for j in range(0,k,8)]
        tests += [f"byte(s,{j}) == {tag[j]}" for j in range(k,len(tag))]
        code += "    if " + " and ".join(tests) + f":\n        return {index*256+len(tag)}\n"
    code += "    return 0\n\n"
    code += reg.BODY[reg.BODY.index("def literal("):reg.BODY.index("def binary(")]
    elf = reg.CONTAINER.replace("o:mutbuf, size:u64","o:mutbuf, base:u64, size:u64")
    elf = elf.replace("byte(s, 11 + i)","byte(s, base + 11 + i)")
    flow = (tree/"hia_portable_flow"/"author.py").read_text()
    mach = flow[flow.index("def macho("):].split("'''",1)[0]
    mach = mach.replace("w:mutbuf, name:u64","s:readbuf, base:u64, length_name:u64")
    mach = mach.replace("count(w, name)","length_name")
    mach = mach.replace("    write_name(o, w, name, strings + 2)",
                        "    i = 0\n    while i < length_name:\n"
                        "        store(o, strings + 2 + i, byte(s, base + 11 + i))\n        i = i + 1")
    code += "\n"+mach+elf
    labels = dict(TEXT=".text", SYMTAB=".symtab", STRTAB=".strtab",
                  SHSTRTAB=".shstrtab", STACK=".note.GNU-stack")
    raw = ('\0'+'\0'.join(labels.values())+'\0').encode()
    values = {k:raw.index(v.encode()+b'\0') for k,v in labels.items()}
    values.update(HEADER=int.from_bytes(b'HIAREG02','little'),BAD=4294967295,LABEL_SIZE=len(raw))
    values.update(APPLE_TEXT=int.from_bytes(b'__text','little'), APPLE_SEG=int.from_bytes(b'__TEXT','little'))
    text = code
    for i in range(0,len(raw),8):
        text += f'    store_word(o, at + {i}, {int.from_bytes(raw[i:i+8],"little")})\n'
    text = re.sub(r'\b[A-Z_]+\b', lambda m:str(values.get(m[0],m[0])), text)
    return source(text=text+'    return 0\n',module='selfhost_exec')


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
