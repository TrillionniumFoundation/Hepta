"""Independent checker for the observed x86-64 wrappers."""
from hashlib import sha256
from itertools import combinations
from struct import unpack_from, pack
import z3 as z

if not __debug__:
    raise RuntimeError("assertions required")


def wrappers(obj):
    assert obj[:7] == b"\x7fELF\2\1\1" and obj[16:20] == b"\1\0\x3e\0"
    head = unpack_from("<Q", obj, 40)[0]
    assert unpack_from("<HH", obj, 58) == (64,7)
    def section(index):
        start, length = unpack_from("<QQ",obj,head + 64*index + 24)
        assert start + length <= len(obj)
        return obj[start:start+length]
    code, table, names = map(section,(1,2,3))
    assert len(table) >= 72 and len(table)%24 == 0 and section(6) == b''
    symbols = {}
    for pos in range(48,len(table),24):
        name, flags, visibility, target, offset, size = unpack_from("<IBBHQQ",table,pos)
        assert (flags,visibility,target)==(18,0,1) and 0 < offset < offset+size <= len(code)
        symbol = names[name:names.index(0,name)].decode("ascii")
        assert symbol and symbol not in symbols
        symbols[symbol] = offset, code[offset:offset+size]
    return symbols


def guard_result(code, stack):
    """Interpret observed guard opcodes, including the real jump targets.

    Zero denotes fall through. A rejection returns the full RAX at RET.
    No stores, calls or dereferences of caller memory are allowed here.
    """
    starts = set()
    covered = set()

    def path(pc, regs, cf=None, zf=None):
        if pc == len(code):
            return z.BitVecVal(0,64)
        assert 0 <= pc < len(code)
        regs = dict(regs)
        ins = code[pc:pc+3]
        def advance(n):
            assert pc + n <= len(code)
            if pc not in starts:
                span = set(range(pc,pc+n))
                assert not span & covered
                covered.update(span)
                starts.add(pc)
            return pc+n
        if ins[:2] == b'\x48\x8b' and ins[2] in (0x85,0x8d,0x95):
            disp = unpack_from('<i',code,pc+3)[0]
            regs[(ins[2] >> 3)&7] = stack[disp]
            return path(advance(7), regs, cf, zf)
        if ins == b'\x48\x81\xf9':
            other = z.BitVecVal(unpack_from('<i',code,pc+3)[0],64)
            return path(advance(7),regs,z.ULT(regs[1],other),regs[1]==other)
        if ins[:2] in (b'\x48\x85',b'\x48\x39',b'\x48\x01') and ins[2] >= 192:
            dst, src = ins[2]&7, (ins[2]>>3)&7
            x, y = regs[dst], regs[src]
            if ins[1] == 0x85:
                cf, zf = z.BoolVal(False), (x & y)==0
            elif ins[1] == 0x39:
                cf, zf = z.ULT(x,y), x==y
            else:
                regs[dst] = x+y
                cf, zf = z.ULT(x+y,x), x+y==0
            return path(advance(3),regs,cf,zf)
        if ins[0] in (0x73,0x74,0x75,0x76):
            assert cf is not None and zf is not None and 0 < ins[1] < 128
            jump = {0x73:z.Not(cf),0x74:zf,0x75:z.Not(zf),0x76:z.Or(cf,zf)}[ins[0]]
            fall = advance(2)
            return z.If(jump, path(fall+ins[1],regs,cf,zf), path(fall,regs,cf,zf))
        assert ins[:2] == b'\x48\xb8' and code[pc+10:pc+12] == b'\xc9\xc3'
        advance(12)
        value = unpack_from('<Q',code,pc+2)[0]
        assert value in {i<<32 for i in range(1,5)}
        return z.BitVecVal(value,64)

    result = path(0,{})
    assert covered == set(range(len(code)))
    return result


def prove(actual, expected, assumptions=()):
    solver = z.SolverFor('QF_BV')
    solver.set(timeout=8000)
    solver.add(*assumptions)
    solver.add(actual != expected)
    status = solver.check()
    assert status == z.unsat, (status, solver.model() if status == z.sat else solver.reason_unknown())


def word(x):
    return z.BitVecVal(x,64)


def wide(x):
    return z.ZeroExt(1,x)


REGS = [bytes.fromhex(k) for k in ("4889f8","4889f0","4889d0","4889c8","4c89c0","4c89c8")]
NORMAL = dict(u8="4825ff000000",u16="4825ffff0000",u32="89c0",i8="480fbec0",i16="480fbfc0",
              i32="4863c0",bool="4883e001",u64="",i64="",isize="",usize="",readbuf="",mutbuf="")


def disp(offset):
    return pack("<i",offset)


def verify(checked, obj, plan):
    found = wrappers(obj)
    assert sorted(found) == sorted(plan['exports'])
    start = min(val[0] for val in found.values())
    functions = {f['name']:f for f in checked.as_dict()['functions']}
    ranges = pairs = 0
    entrypoints = []
    for name, (address, code) in found.items():
        fn = functions[name]
        params = [p['type'] for p in fn['params']]
        frame = 16*(len(params)+4)
        expect = bytes.fromhex("55 48 89 e5 48 81 ec") + disp(frame)
        words = 0
        loans = []
        stack = {}
        for i, kind in enumerate(params):
            slot = 16*i-frame
            count = 1
            if kind in ('readbuf','mutbuf'):
                loans.append((slot,kind))
                stack[slot], stack[slot+8] = z.BitVecs(f'p{i} n{i}',64)
                count = 2
            for j in range(count):
                expect += REGS[words] if words<6 else bytes.fromhex('488b85') + disp(16+8*(words-6))
                expect += bytes.fromhex(NORMAL[kind]) + bytes.fromhex('488985') + disp(slot+8*j)
                words += 1
        assert code.startswith(expect),name
        assert bool(loans) == (name in plan['foreign'])
        pc = len(expect)
        if loans:
            assert fn['returns'] == ['u32'] and len(loans) <= 8
            entrypoints.append(name)
        valid = []
        for at, kind in loans:
            p, n = stack[at], stack[at+8]
            end = wide(p) + wide(n)
            wrap = z.UGE(end, 1 << 64)
            expected = z.If(z.UGT(n, plan['limit']), word(1<<32),
                            z.If(z.And(n != 0, p == 0), word(2<<32),
                                 z.If(wrap, word(3<<32), word(0))))
            prove(guard_result(code[pc:pc+74], stack), expected)
            valid.append(expected == 0)
            ranges += 1
            pc += 74
        for (a, ka), (b,kb) in combinations(loans,2):
            if ka == kb == 'readbuf':
                continue
            p, n, q, m = stack[a],stack[a+8],stack[b],stack[b+8]
            overlap = z.And(n!=0,m!=0,z.ULT(wide(q),wide(p)+wide(n)),z.ULT(wide(p),wide(q)+wide(m)))
            prove(guard_result(code[pc:pc+73],stack), z.If(overlap,word(4<<32),word(0)), valid)
            pairs += 1
            pc += 73
        prefix = bytes.fromhex('48 8d bd')+disp(-frame)+bytes.fromhex('48 8d b5')+disp(-64)+b'\xe8'
        assert code[pc:].startswith(prefix)
        pc += len(prefix)
        callee = address + pc + 4 + unpack_from('<i',code,pc)[0]
        assert 0 <= callee < start
        ret = bytes.fromhex('488b85')+disp(-64)+bytes.fromhex(NORMAL[fn['returns'][0]])
        assert code[pc+4:] == ret + b'\xc9\xc3'
    assert sorted(entrypoints)==sorted(plan['foreign'])
    return dict(range_proofs=ranges,alias_proofs=pairs,wrappers=len(found),
                wrapper_bytes=sum(len(data[1]) for data in found.values()),
                wrapper_sha256=sha256(b''.join(data[1] for data in found.values())).hexdigest())
