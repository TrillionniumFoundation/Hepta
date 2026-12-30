# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compose only the four numeric source-to-object stages. Skip executable linking."""
import json
import re
import compact
from fuse import Fused

TOOLS = (201,198,197,196)


class Object(Fused):
    def envelope(self,item,n,tag):
        if (item,n,tag) != ("obj","n",0):
            raise ValueError("object stage")
        size = self.binary("body","int.sub.wrap","n",self.val("header",8))
        self.copy("o",self.borrow("obj",False),self.val("pos",0),"header",size)
        self.close("obj")
        self.drop("obj")
        self.emit("int.cast",[size],("rc","u32"),mode="wrap")

    def finish(self):
        self.body += [f"  ret({self.before(['rc'])})","end"]
        return ("\n".join(self.body)+"\n").encode()


def raw(t):
    import native
    import fuse
    table = list(map(json.loads,t.c.pin(t.root/"experiments/hia_arm64_runtime_targets/hepta.jsonl",
                                       native.TREE).splitlines()))
    entries,parts = [],[]
    offset = 1
    for i in TOOLS:
        r = table[i]
        src = t.c.pin(t.root/r["path"],r["source"])
        body = src.split(b"\n",1)[1]
        names = compact.CLAUSE.findall(body)
        mapping = {name:b"f"+str(offset+j).encode() for j,name in enumerate(names)}
        t.c.need(names[0] == b"f0" and len(mapping) == len(names) and not r["exports"],"fixed private names")
        offset += len(names)
        entries.append(mapping[b"f0"].decode())
        parts.append(re.sub(rb'(?m)(^fn |"function":")(\w+)',lambda m:m[1]+mapping[m[2]],body))
    return (b"hia-asm.v1 hepta.hia.program.v9 selfhost_elf\n"+Object(entries).scalar(offset)+
            b"".join(parts)+fuse.scan(offset))


VALUE = re.compile(rb"  (v[0-9]+):([a-z0-9]+) = ([a-z.]+)\(([^)]*)\)(.*)")
SAFE = {b"const",b"int.cast",b"int.add.wrap",b"int.mul.wrap",b"int.sub.wrap",b"buffer.len",
        b"compare.eq",b"compare.ne",b"compare.lt",b"compare.gt",b"compare.ge",b"compare.le",
        b"bit.and",b"bit.or",b"bit.xor",b"bool.and",b"bool.or"}


def reuse(fn):
    seen,alias = {},{}
    out = []
    for line in fn.splitlines(True):
        if line.startswith(b"block "):
            seen,alias = {},{}
        if alias:
            line = compact.NAMES.sub(lambda m:alias.get(m[0],m[0]),line)
        m = VALUE.fullmatch(line.rstrip(b"\n"))
        if m and m[3] in SAFE:
            key = m.groups()[1:]
            if key in seen:
                alias[m[1]] = seen[key]
                continue
            seen[key] = m[1]
        out.append(line)
    return b"".join(out)


def fold(fn):
    """For AArch64 scalar constants only, fold local unsigned truncations and extensions."""
    out,known = [],{}
    for line in fn.splitlines(True):
        if line.startswith(b"block "):
            known = {}
        m = VALUE.fullmatch(line.rstrip(b"\n"))
        if m and m[2] in (b"u8",b"u16",b"u32",b"u64",b"usize"):
            if m[3] == b"const":
                known[m[1]] = json.loads(m[5])["value"]
            elif m[3] == b"int.cast" and m[4] in known and json.loads(m[5]) == {"mode":"wrap"}:
                bits = 64 if m[2] == b"usize" else int(m[2][1:])
                value = known[m[4]] % (1<<bits)
                known[m[1]] = value
                line = b"  "+m[1]+b":"+m[2]+b' = const() {"value":'+str(value).encode()+b"}\n"
        out.append(line)
    used = set()
    for line in out:
        if line.startswith(b"  "):
            used.update(compact.NAMES.findall(line.split(b" = ",1)[-1]))
    kept = []
    for line in out:
        m = VALUE.fullmatch(line.rstrip(b"\n"))
        if not (m and m[3] == b"const" and m[1] not in used):
            kept.append(line)
    return b"".join(kept)


BRANCH = re.compile(rb"  branch (v[0-9]+) (b[0-9]+\([^)]*\)) (b[0-9]+\([^)]*\))\n")


def thread(c,fn):
    """Eliminate an empty conditional join only if every predecessor can decide it."""
    header,*rest = compact.ENTRY.split(fn)
    blocks = {rest[i]:(rest[i+1],rest[i+2]) for i in range(0,len(rest),3)}
    for key in list(blocks):
        if key == b"b0":
            continue
        params,body = blocks[key]
        branch = BRANCH.fullmatch(body)
        if not branch or key+b"(" in body:
            continue
        names = [p.split(b":")[0] for p in params.split(b",")]
        rewrites = {}
        for src,(args,code) in blocks.items():
            if key+b"(" not in code:
                continue
            start = code.rfind(b"\n",0,len(code)-1)+1
            tail = code[start:]
            edges = list(compact.EDGE.finditer(tail))
            if len(edges) == 1 and tail.startswith(b"  jump "):
                mapping = dict(zip(names,edges[0][2].split(b","),strict=True))
                result = compact.NAMES.sub(lambda m:mapping[m[0]],body)
            else:
                pred = BRANCH.fullmatch(tail)
                c.need(pred and len(edges) == 2,"conditional edge")
                arms = []
                for j,edge in enumerate(edges):
                    if edge[1] != key:
                        arms.append(edge[0])
                        continue
                    mapping = dict(zip(names,edge[2].split(b","),strict=True))
                    if mapping[branch[1]] != pred[1]:
                        break
                    arms.append(compact.NAMES.sub(lambda m:mapping[m[0]],branch[j+2]))
                if len(arms) != 2:
                    break
                result = b"  branch "+pred[1]+b" "+b" ".join(arms)+b"\n"
            rewrites[src] = args,code[:start]+result
        else:
            change = sum(len(body)-len(blocks[b][1]) for b,(_,body) in rewrites.items())
            if change < len(params)+len(body):
                blocks.update(rewrites)
                del blocks[key]
    return header+b"".join(b"block "+label+b"("+params+b")\n"+body for label,(params,body) in blocks.items())


def reduce(t,src,stage=4):
    header,body = src.split(b"\n",1)
    functions = body.split(b"end\n")
    t.c.need(not functions[-1],"trailing program bytes")
    for i in range(1,len(functions)-1):
        fn = functions[i]
        while True:
            opt = thread(t.c,fn) if stage >= 4 else fn
            if stage >= 3:
                opt = fold(opt)
            if stage >= 2:
                opt = reuse(opt)
            opt = compact.shorten(t.c,opt)
            if opt == fn:
                break
            t.c.need(len(opt)<len(fn),"convergence")
            fn = opt
        functions[i] = fn
    return header+b"\n"+b"end\n".join(functions)
