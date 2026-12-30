"""Concrete transition check and bit-vector obligations for the decoded entry."""
import z3 as z

from decode import TABLES, TEXT, need


def reference(byte, state):
    """Independent scalar translation of the pinned HIA string and outside arms."""
    need(type(state) is int and 0 <= state < 3 and type(byte) is int and 0 <= byte < 256,
         "outside scalar domain")
    if state == 2:
        return 0, 1
    if state == 1:
        if byte == 34:
            return 2, 0
        return 0, 2 if byte == 92 else 1
    if byte == 34:
        return 1, 1
    return (byte if byte in b"{}[]:," else 0), 0


def finite(text):
    """Each reachable table load must implement one or two scalar steps."""
    single, keys, rows = (text[a:b] for a,b in TABLES)
    need((len(single), len(keys), len(rows)) == (2048,65536,2592), "table lengths")
    for b in range(256):
        for state in range(3):
            mark, after = reference(b,state)
            # Independent expression of the bit.or and select instructions in HIA.
            inside, fresh = state != 0, state != 2
            folded = b | 32
            punct = folded in (123,125) or b in (58,44)
            close = fresh and b == 34
            advance = 0 if close else 2 if fresh and b == 92 else 1
            label = (2 if close else 0) if inside else (1 if b == 34 else b if punct else 0)
            carry = advance if inside else (1 if b == 34 else 0)
            need((mark,after) == (label,carry) and after < 3, "source arm")
            off = 8*b + 2*state
            need(single[off:off+2] == bytes((mark,after)), f"scalar table {b}/{state}")
    need(set(keys) == set(range(81)), "class domain")
    for word, group in enumerate(keys):
        for state in range(3):
            lo,mid = reference(word & 255, state)
            hi,after = reference(word >> 8, mid)
            offset = group*32 + state*8
            # Actual entry reads the low dword only, including its zero high byte.
            need(rows[offset:offset+4] == bytes((lo,hi,after,0)),
                 f"pair table {word}/{state}")
    return dict(single=256*3, pairs=65536*3, classes=81, reachable_dwords=81*3)


def obligation(name, assumptions, conclusion, queries=None):
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(assumptions)
    premise = solver.sexpr() if queries is not None else None
    need(solver.check() == z.sat, name+" premise")
    solver.add(z.Not(conclusion))
    if queries is not None:
        queries.append("; "+name+"\n"+premise+"\n(check-sat)\n(reset)\n"
                       +solver.sexpr()+"\n(check-sat)\n")
    result = solver.check()
    if result == z.sat:
        raise ValueError(name+" counterexample "+str(solver.model()))
    need(result == z.unsat, name+" inconclusive")
    return name


def guard(entry, queries=None):
    p,n,q,m,s = z.BitVecs("rdi rsi rdx rcx r8",64)
    r9, r10 = p+n, q+n
    # JA/JNE/JE/JB mirror the decoded flags. Each failing test jumps to
    # SLOW. After JBE takes FAST the second comparison is skipped.
    slow = z.Or(z.UGT(n,entry.limit), n != m, z.UGT(s,entry.state_limit),
                p == 0, z.ULT(r9,p), q == 0, z.ULT(r10,q),
                z.And(z.Not(z.ULE(r9,q)),z.UGT(r10,p)))
    # A separate 65-bit interval formulation includes equal zero lengths.
    a, b, count = (z.ZeroExt(1,w) for w in (p,q,n))
    spec = z.And(z.ULT(n,16), m == n, z.ULT(s,3), p != 0, q != 0,
                 z.ULT(a+count,1<<64), z.ULT(b+count,1<<64),
                 z.Or(z.ULE(a+count,b),z.ULE(b+count,a)))
    return obligation("fast iff the interval contract holds", z.BoolVal(True),
                      z.Not(slow)==spec, queries)


def addresses(entry, queries=None):
    base, state, b, word, group = z.BitVecs("base state byte word group",64)
    # The loader maps this RX range contiguously without wrapping.
    pre = z.And(z.ULE(base,base+TEXT),z.ULT(state,3),z.ULT(b,256),
                z.ULT(word,65536),z.ULT(group,81))
    scalar, keys, rows = (base+a for a,_ in TABLES)
    src = scalar + 8*b + 2*state
    key = keys + word
    checks = [z.ULE(scalar,src),z.ULE(src+2,keys),z.ULE(keys,key),z.ULT(key,rows)]
    for lane in entry.lanes:
        # Zero-extending MOVZX into EAX, 32-bit shift, 64-bit ADD and indexed load.
        disp = z.ZeroExt(32,z.Extract(31,0,group) << lane.scale)
        row = rows + disp + 8*state
        checks.extend((row == rows + group*32 + state*8,
                       z.ULE(rows,row),z.ULE(row+4,base+TEXT)))
    return obligation("RIP tables and dword row addressing", pre, z.And(*checks), queries)


def buffers(queries=None):
    p,q,n,k,sp,j = z.BitVecs("p q n k rsp j",64)
    nonwrap = lambda addr, size: z.ULE(addr, addr+size)
    separate = lambda a, size, b, count: z.Or(z.ULE(a+size,b),z.ULE(b+count,a))
    pre = z.And(z.ULT(n,16),z.ULT(k,n),nonwrap(p,n),nonwrap(q,n),separate(p,n,q,n),
                nonwrap(sp,8),separate(q,n,sp,8),z.ULT(j,8))
    post = z.And(z.ULE(p,p+k),z.ULT(p+k,p+n),z.ULE(q,q+k),z.ULT(q+k,q+n),
                 z.Or(z.ULT(p+k,q),z.UGE(p+k,q+n)),
                 z.Or(z.ULT(q+k,p),z.UGE(q+k,p+n)),q+k != sp+j,
                 z.ULE(sp,sp+j),z.ULT(sp+j,sp+8))
    return obligation("every touched byte in bounds and outside return slot on write",
                      pre, post, queries)


def wide_store(queries=None):
    delta, word, old = z.BitVec("delta",64), z.BitVec("word",16), z.BitVec("old",8)
    actual = z.If(z.ULT(delta,2),
                  z.Extract(7,0,z.LShR(word,z.Extract(15,0,delta)*8)), old)
    bytes_out = z.If(delta == 0,z.Extract(7,0,word),
                     z.If(delta == 1,z.Extract(15,8,word),old))
    return obligation("16-bit write equals two ordered bytes at an arbitrary address",
                      z.BoolVal(True), actual == bytes_out, queries)


def path(entry,n,queries=None):
    odd, lanes, nodes = entry.trace(n)
    # Arithmetic here is in mathematical integers. Each exact relative
    # offset then also agrees modulo 2^64, and buffers() rules out wrap.
    reads, writes = ([0],[0]) if odd else ([],[])
    for lane in lanes:
        reads.extend((n+lane.read,n+lane.read+1))
        writes.extend((n+lane.write,n+lane.write+1))
    need(reads == list(range(n)), f"read footprint n={n}")
    need(writes == list(range(n)), f"write footprint n={n}")

    # Prove composition for ANY closed three-state transducer. The concrete
    # finite check instantiates this relation for the pinned little-endian rows.
    mark = z.Function("mark",z.BitVecSort(2),z.BitVecSort(8),z.BitVecSort(8))
    succ = z.Function("succ",z.BitVecSort(2),z.BitVecSort(8),z.BitVecSort(2))

    def step(state,b):
        at = z.Extract(1,0,state)
        nxt = succ(at,b)
        # A total representation of arbitrary functions into {0,1,2}.
        return mark(at,b), z.ZeroExt(62,z.If(nxt==3,z.BitVecVal(0,2),nxt))

    seed,probe = z.BitVecs("seed probe_relative_to_q",64)
    before = z.BitVec("original_byte_at_probe",8)
    data = [z.BitVec(f"input_{i}",8) for i in range(n)]
    source, result = seed,before
    for i,b in enumerate(data):
        value,source = step(source,b)
        result = z.If(probe==i,value,result)
    state, observed = seed,before
    checks = []
    if odd:
        value,carry = step(state,data[0])
        # MOVZX r8d,word followed by an 8-bit store and SHR r8d.
        packed = z.ZeroExt(16,z.Concat(z.Extract(7,0,carry),value))
        observed = z.If(probe == 0,z.Extract(7,0,packed),observed)
        state = z.ZeroExt(32,z.LShR(packed,entry.scalar_shift))
        checks.append(z.ULT(state,3))
    for lane in lanes:
        i = n+lane.read
        little = z.Concat(data[i+1],data[i])
        lo,mid = step(state,z.Extract(7,0,little))
        hi,nxt = step(mid,z.Extract(15,8,little))
        # The verified dword consists of the marks, successor and a zero byte.
        packed = z.Concat(z.Extract(15,0,nxt),hi,lo)
        delta = probe-(n+lane.write)
        observed = z.If(delta == 0,z.Extract(7,0,packed),
                        z.If(delta == 1,z.Extract(15,8,packed),observed))
        state = z.ZeroExt(32,z.LShR(packed,lane.shift))
        checks.append(z.ULT(state,3))
    # MOV RAX,R8 copies the whole return register. RET uses the caller's
    # unmodified 8-byte return slot. For n=0 there are no data accesses.
    checks.extend((state == source, observed == result,
                   z.Implies(z.UGE(probe,n),observed==before)))
    name = f"n={n} all output bytes, other addresses and full return"
    return obligation(name, z.ULT(seed,3), z.And(*checks), queries), nodes


def prove(entry, queries=None):
    names = [guard(entry,queries), addresses(entry,queries), buffers(queries), wide_store(queries)]
    reached = set()
    for n in range(16):
        name,nodes = path(entry,n,queries)
        names.append(name)
        reached.update(nodes)
    need(reached == set(entry.branches), "unvisited dispatch node")
    return names
