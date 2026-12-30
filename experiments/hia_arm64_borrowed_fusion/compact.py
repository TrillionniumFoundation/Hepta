# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed HIA modules. Only transform direct v8 integer/buffer code."""
import json
import re
from wrapper import Wrapper

CASES = {1:(208,210,209),2:(211,213,212),3:(205,207,206),4:(497,496,498),5:(500,499,501)}
NAMES = re.compile(rb"\bv\d+\b")
ENTRY = re.compile(rb"(?m)^block (b\d+)\(([^)]*)\)\n")
EDGE = re.compile(rb"\b(b\d+)\(([^)]*)\)")
CLAUSE = re.compile(rb"(?m)^fn (f\d+)\(")


class Borrowed(Wrapper):
    def __init__(self,functions,profile,spec):
        super().__init__(functions)
        magic,name,argc,_ = spec.signature(profile)
        self.header = magic+spec.q(2,len(name),argc)+name

    def val(self,target,value,kind="usize"):
        if target == "header" and value == 50:
            value = 16+len(self.header)
        if target == "at" and value == 34:
            value = len(self.header)
        return super().val(target,value,kind)

    def store(self,key,offset,value):
        if key != "link_":
            return super().store(key,offset,value)
        # The first record immediately overwrites any padding in the last word.
        for pos in range(offset,len(self.header) if offset == 32 else offset+8,8):
            super().store(key,pos,int.from_bytes(self.header[pos:pos+8],"little"))


def shorten(c,fn):
    """Drop dead formals and merge alpha-equivalent blocks with the same exits in one function."""
    intro,*rest = ENTRY.split(fn)
    blocks,params,alias,seen = {},{},{},{}
    for k in range(0,len(rest),3):
        label,formals,body = rest[k:k+3]
        args = formals.split(b",") if formals else []
        names = [v.split(b":")[0] for v in args]
        uses = set(NAMES.findall(body))
        keep = [i for i,a in enumerate(names) if label == b"b0" or a in uses]
        params[label] = len(args),keep
        head = b"("+b",".join(args[i] for i in keep)+b")\n"
        if label != b"b0":
            renamed = {}
            def normalize(m):
                return renamed.setdefault(m[0],b"v"+str(len(renamed)).encode())
            key = NAMES.sub(normalize,head+body)
            if key in seen:
                alias[label] = seen[key]
                continue
            seen[key] = label
        blocks[label] = head,body
    def actual(m):
        name = m[1]
        n,keep = params[name]
        args = m[2].split(b",") if m[2] else []
        c.need(len(args) == n,"edge arity")
        return alias.get(name,name)+b"("+b",".join(args[i] for i in keep)+b")"
    return intro+b"".join(b"block "+label+head+EDGE.sub(actual,body)
                           for label,(head,body) in blocks.items())


def loop(c,fn,name):
    # This is the same tail call as h451. Give the loop a non-entry header.
    pos = fn.index(b"\n  v4:u64")
    close = fn.index(b"\nblock b1(")
    params = b"\n  jump b17(v0,v1,v2,v3)\nblock b17(v149:mutbuf,v150:mutbuf,v151:u64,v152:u64)"
    head = re.sub(rb"\bv([0-3])\b",lambda m:b"v"+str(149+int(m[1])).encode(),fn[pos:close])
    call = b'  v148:u64 = call(v79,v80,v145,v147) {"function":"'+name+b'"}\n  ret(v148)'
    c.need(fn.count(call) == 1 and b"block b17(" not in fn,"tail call")
    return fn[:pos]+params+head+fn[close:].replace(call,b"  jump b17(v79,v80,v145,v147)")


def compose(t,profile):
    c = t.c
    original,changed,entry = [],[],[]
    loops = 0
    for i in CASES[profile]:
        row = t.approved[i]
        src = c.pin(t.root/row["path"],row["source"])
        schema,text = src.split(b"\n",1)
        c.need(schema.startswith(b"hia-asm.v1 hepta.hia.program.v8 ") and not row["exports"],"private v8")
        names = CLAUSE.findall(text)
        mapping = {name:b"f"+str(1+len(original)+j).encode() for j,name in enumerate(names)}
        entry.append(mapping[b"f0"].decode())
        sections = text.split(b"end\n")
        c.need(len(names) == len(mapping) == len(sections)-1 and not sections[-1],"function table")
        for old,fn in zip(names,sections[:-1],strict=True):
            code = re.sub(rb'(?m)(^fn |"function":")(f\d+)',lambda m:m[1]+mapping[m[2]],fn)
            original.append(code)
            name = mapping[old]
            if b'"function":"'+name+b'"' in code:
                code = loop(c,code,name)
                loops += 1
            while True:
                shorter = shorten(c,code)
                if shorter == code:
                    break
                c.need(len(shorter) < len(code),"progress")
                code = shorter
            changed.append(code)
    c.need(loops == 1,"one cycle")
    body = Borrowed(entry,profile,t.spec).make()
    prefix = b"hia-asm.v1 hepta.hia.program.v9 selfhost_elf\n"+body
    return tuple(prefix+b"end\n".join(parts)+b"end\n" for parts in (original,changed))
