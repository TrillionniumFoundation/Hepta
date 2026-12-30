# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Small source-only reference for a fixed, externally checked HIA v1 subset."""
import re
from struct import pack, pack_into, unpack_from

BITS = {"u8":8,"u32":32,"u64":64,"usize":64,"bool":1}
CC = {"compare.eq":0,"compare.ne":1,"compare.ge":2,"compare.lt":3,"compare.gt":8,"compare.le":9}
BINARY = {"int.add.wrap":0xab000000,"int.sub.wrap":0xeb000000,"int.mul.wrap":0x9b007c00,
          "bit.and":0xea000000,"bit.or":0xaa000000,"bit.xor":0xca000000,
          "bool.and":0xea000000,"bool.or":0xaa000000,"int.shl.checked":0x9ac02000,
          "int.shr.checked":0x9ac02400}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def parse(raw):
    # Assign names to physical slots. Ordinal fN modules retain their sparse vN IDs.
    header,*sections = raw.decode("ascii").split("\nfn ")
    need(re.fullmatch(r"hia-asm\.v1 hepta\.hia\.program\.v[89] \w+",header) and sections,"header")
    unit = {}
    for text in sections:
        text = text.removesuffix("\n")
        need(text.endswith("\nend"),"closure")
        signature,*rows = text[:-4].split("\nblock ")
        fn,args,entry = re.fullmatch(
            r"(\w+)\((.*?)\) -> \(u(?:32|64)\) effects\(read,write,trap\) entry\((\w+)\)",signature).groups()
        ids,blocks = {},{}

        def bind(name):
            name,typ = name.split(":")
            need(name not in ids and (typ in BITS or typ in ("readbuf","mutbuf")),"binding")
            if not re.fullmatch(r"f\d+",fn):
                number = len(ids)
            elif re.fullmatch(r"v\d+",name):
                number = int(name[1:])
            else:
                number = 3519-sum(not re.fullmatch(r"v\d+",v) for v in ids)
            need(0 <= number < 3520,"slot")
            ids[name] = number
            return number,typ

        def application(expr):
            op,s = expr.removesuffix(")").split("(")
            need(expr.endswith(")"),"arguments")
            return op,[ids[v] for v in s.split(",")] if s else []

        for row in rows:
            head,*lines,term = row.split("\n")
            label,params = head[:-1].split("(")
            need(head.endswith(")") and label not in blocks and
                 (blocks or (label == entry and params == args)),"block")
            params = [bind(v)[0] for v in params.split(",")] if params else []
            ops = []
            for line in lines:
                left,right = line.strip().split(" = ")
                expr,_,attrs = right.partition(" ")
                op,values = application(expr)
                out,typ = bind(left) if left != "_" else (None,None)
                imm = None
                if op == "const":
                    k = re.fullmatch(r'\{"value":(\d+|true|false)\}',attrs)[1]
                    imm = int(k) if k.isdigit() else int(k == "true")
                    need(imm < 1 << BITS[typ],"constant")
                elif op == "call":
                    imm = re.fullmatch(r'\{"function":"(\w+)"\}',attrs)[1]
                else:
                    need(attrs == ('{"mode":"wrap"}' if op == "int.cast" else ""),"attributes")
                ops.append((out,typ,op,values,imm))
            t = term.split()
            if t[0] == "branch":
                end = (ids[t[1]],application(t[2]),application(t[3]))
            elif t[0] == "jump":
                end = (None,application(t[1]),None)
            else:
                tag,(v,) = application(t[0])
                need(tag == "ret","return")
                end = (v,None,None)
            blocks[label] = (params,ops,end)
        need(fn not in unit and len(set(ids.values())) == len(ids),"identity")
        unit[fn] = blocks,max(8,(16*(65+max(ids.values()))+4095)//4096)
    return unit


def encode(unit):
    # Bind each local branch and call using the final word offsets.
    words,labels,fixups = [],{},{}
    emit = words.append

    def slot(i):
        return 128+2*i

    def mem(load,r,n,base=31):
        need(0 <= n < 7168,"frame")
        if n >= 4096:
            need(base == 31,"high load")
            emit(0x91400000 | 8<<10 | 31<<5 | 15)
            n,base = n-4096,15
        emit((0xf9400000 if load else 0xf9000000) | n<<10 | base<<5 | r)

    def copy(a,b,base=31):
        mem(True,9,a,base)
        mem(True,10,a+1,base)
        mem(False,9,b)
        mem(False,10,b+1)

    def arguments(args):
        need(len(args) <= 64,"edge capacity")
        for j,a in enumerate(args):
            copy(slot(a),2*j)

    def jump(edge):
        dest,args = edge
        arguments(args)
        params = blocks[dest][0]
        need(len(args) == len(params),"arity")
        for j,v in enumerate(params):
            copy(2*j,slot(v))
        fixups[len(words)] = (fn,dest)
        emit(0x14000000)

    def guard(cond):
        # Exit 86 on a violated bound, otherwise branch over three words.
        words.extend([0x54000000 | 4<<5 | cond,0xd2800000 | 86<<5,0xd2800008 | 94<<5,0xd4000001])

    def operation(out,typ,op,args,imm):
        if op == "const":
            emit(0xd2800009 | (imm & 65535)<<5)
            for i in (1,2,3):
                part = (imm >> (16*i)) & 65535
                if part:
                    emit(0xf2800009 | i<<21 | part<<5)
        elif op == "call":
            arguments(args)
            words.extend([0x910003e0,0xf1000610])
            guard(2)
            fixups[len(words)] = imm
            words.extend([0x94000000,0xaa0003e9,0x91000610])
        elif op == "buffer.len":
            mem(True,9,slot(args[0])+1)
        else:
            for j,v in enumerate(args):
                mem(True,9+j,slot(v))
            if op == "buffer.fill_range":
                mem(True,13,slot(args[0])+1)
                emit(0xeb0d015f)                 # start <= length
                guard(9)
                words.extend([0xcb0a01ad,0xeb0d017f])
                guard(9)                          # count <= length - start
                words.extend([0xab0a0129,0xb40000ab,0x3900012c,0x91000529,0xf100056b,0x54ffffa1])
                return
            if op in ("buffer.load","buffer.store","buffer.load.u64.le","buffer.store.u64.le"):
                mem(True,12,slot(args[0])+1)
                emit(0xeb0c015f)
                guard(3)
                wide = op.endswith(".le")
                if wide:
                    words.extend([0xcb0a018c,0xf100219f])
                    guard(2)
                emit(0xab0a0129)
                store = op.startswith("buffer.store")
                emit((0xf9000000 if wide else 0x39000000) | 9<<5 | (11 if store else 0x400009))
                if store:
                    return
            elif op == "select":
                words.extend([0xf100013f,0x9a8b1149])
            elif op in CC:
                words.extend([0xeb0a013f,0x9a9f07e9 | (CC[op]^1)<<12])
            elif op in BINARY:
                if op.endswith(".checked"):
                    emit(0xf100015f | BITS[typ]<<10)
                    guard(3)
                emit(BINARY[op] | 10<<16 | 9<<5 | 9)
            else:
                need(op == "int.cast","unsupported "+op)
        if typ == "u8":
            emit(0x53001d29)
        elif typ == "u32":
            emit(0x2a0903e9)
        mem(False,9,slot(out))
        mem(False,31,slot(out)+1)

    for fn,(blocks,pages) in unit.items():
        first = not labels
        labels[fn] = len(words)
        entry = next(iter(blocks))
        words.extend([0xa9bf7bfd,0x910003fd,0xd14003ff | pages<<10])
        if first:
            emit(0xd2800000 | 127<<5 | 16)
        for j,a in enumerate(blocks[entry][0]):
            if first:
                mem(False,2*j,slot(a))
                mem(False,2*j+1,slot(a)+1)
            else:
                copy(2*j,slot(a),0)
        for label,(_,ops,(v,yes,no)) in blocks.items():
            labels[(fn,label)] = len(words)
            if ops and not yes and ops[-1][2] == "call" and ops[-1][4] == fn and v == ops[-1][0]:
                yes = (entry,ops[-1][3])
                ops = ops[:-1]
            for op in ops:
                operation(*op)
            if yes is None:
                mem(True,0,slot(v))
                words.extend([0x910003bf,0xa8c17bfd,0xd65f03c0])
            elif no is None:
                jump(yes)
            else:
                mem(True,9,slot(v))
                emit(0xf100013f)
                mark = len(words)
                emit(0)
                jump(yes)
                need(len(words)-mark < 1<<18,"conditional range")
                words[mark] = 0x54000000 | (len(words)-mark)<<5
                jump(no)
    need(len(words) <= 786432//4,"module")
    for here,target in fixups.items():
        words[here] |= (labels[target]-here) & 0x3ffffff
    return pack(f"<{len(words)}I",*words)


def evaluator(unit):
    # Use the HIA assembler's own launcher and relocation routines and the
    # HIA writer's unmodified pack algorithm. No target instructions execute.
    import operator
    comparisons = {k:getattr(operator,k[8:]) for k in CC}
    binary = {"int.add.wrap":operator.add,"int.sub.wrap":operator.sub,"int.mul.wrap":operator.mul,
              "bit.or":operator.or_,"bit.and":operator.and_,"bit.xor":operator.xor,
              "bool.or":operator.or_,"bool.and":operator.and_,"int.shr.checked":operator.rshift,
              "int.shl.checked":operator.lshift,**comparisons}
    remaining = 12_000_000

    def run(name,values,depth=0):
        nonlocal remaining
        need(depth < 128,"call depth")
        blocks,_ = unit[name]
        label = next(iter(blocks))
        while True:
            params,ops,(cond,yes,no) = blocks[label]
            env = dict(zip(params,values,strict=True))
            remaining -= len(ops)+1
            need(remaining >= 0,"layout instruction limit")
            for out,typ,op,args,imm in ops:
                v = [env[k] for k in args]
                if op == "const":
                    z = imm
                elif op == "int.cast":
                    z = v[0]
                elif op == "call":
                    z = run(imm,v,depth+1)
                elif op in binary:
                    if op.endswith(".checked"):
                        need(v[1] < BITS[typ],"shift")
                    z = binary[op](*v)
                elif op == "select":
                    z = v[1] if v[0] else v[2]
                elif op == "buffer.len":
                    z = len(v[0])
                elif op == "buffer.load.u64.le":
                    z, = unpack_from("<Q",*v)
                elif op == "buffer.store.u64.le":
                    pack_into("<Q",*v)
                    continue
                elif op == "buffer.load":
                    z = v[0][v[1]]
                elif op == "buffer.store":
                    v[0][v[1]] = v[2]
                    continue
                else:
                    raise ValueError(op)
                env[out] = z & ((1 << BITS[typ])-1)
            if yes is None:
                return env[cond]
            label,keys = yes if no is None or env[cond] else no
            values = [env[k] for k in keys]
    return run


def link(parts,assembler,writer):
    # The assembler's f0 uses f50 to emit the startup, f34 to resolve its
    # labels, then f1 to lay out a sized module. Reuse only length-independent
    # startup bytes between the nine modules.
    launch = evaluator(assembler)
    scratch = bytearray(1 << 20)
    head = bytearray(8192)
    pack_into("<Q",scratch,858112,240)
    launch("f50",[head,scratch])
    end,error = unpack_from("<QQ",scratch,858112)
    need(240 < end <= 8192 and not error and launch("f34",[head,scratch]) == 1,"startup")
    objects = bytearray()
    for part in parts:
        used = len(head)+len(part)
        size = (used+65535) & -65536
        launch("f1",[head,used,size])
        objects.extend(head)
        objects.extend(part)
        objects.extend(bytes(size-used))
    need(len(objects) <= 4<<20,"module bundle")
    out = bytearray(4<<20)
    length = evaluator(writer)("f0",[bytes(objects),out,bytearray(4<<20)])
    need(0 < length <= 3<<20 and length % 65536 == 0,"HIA pack")
    return bytes(out[:length])


def split(raw):
    need(len(raw) <= 4<<20 and raw.endswith(b"\n"),"stream")
    programs = re.split(rb"(?<=\n)(?=hia-asm\.v1 )",raw)
    need(len(programs) == 9 and max(map(len,programs)) <= 1<<20,"modules")
    return programs


def build(raw):
    units = [parse(p) for p in split(raw)]
    return link([encode(u) for u in units],units[7],units[8])


if __name__ == "__main__":
    # The tiny parser only targets the externally reviewed bootstrap text.
    # Build output to stdout. There is no input path for any previous ELF.
    from hashlib import sha256
    import sys
    text = sys.stdin.buffer.read((4 << 20)+1)
    need(sha256(text).hexdigest() == "6b3ad47a5b29f09e631378eb501c1185c132f5c8f9df2fe0dc7617bba68a443a","input pin")
    sys.stdout.buffer.write(build(text))
