"""Local x86-64 obligations for the exact instruction grammar in decode.py."""
import z3 as z
from decode import need


def extend(x, width):
    return z.ZeroExt(width-x.size(),x)


def bit(x,j):
    return z.Extract(0,0,z.LShR(x,extend(j,64))) == 1


def pop(x):
    return sum(extend(z.Extract(i,i,x),32) for i in range(64))


class Obligations:
    def __init__(self):
        self.passed = []
        self.controls = []

    def prove(self, label, pre, post, control=False, logic="QF_BV"):
        s = z.SolverFor(logic)
        s.set(timeout=20000)
        s.add(*pre)
        need(s.check() == z.sat, (label,"inconsistent assumptions"))
        s.add(z.Not(post))
        answer = s.check()
        need(answer == (z.sat if control else z.unsat), (label,answer,s.reason_unknown()))
        (self.controls if control else self.passed).append(label)

    def wrapper(self):
        p,n = z.BitVecs("base length",64)
        cap = z.ULE(n,65535)
        empty = z.Extract(31,0,n) == 0
        carry = z.ULT(p+n,p)
        full_end = extend(p,65)+extend(n,65)
        self.prove("length-test", [cap], z.And(empty == (n == 0),extend(z.Extract(31,0,n),64) == n))
        self.prove("pointer-test", [], carry == (z.Extract(64,64,full_end) == 1))
        # Exact pre-vector path. The sentinel denotes reaching the vector code.
        init = z.BitVecVal(1,64)
        status = lambda x: extend(z.BitVecVal(x,32),64) << 32
        path = z.If(cap, z.If(empty,0,z.If(p != 0,z.If(z.Not(carry),init,status(3)),status(2))),status(1))
        self.prove("over-cap", [z.UGT(n,65535)], path == (1<<32))
        self.prove("empty", [n == 0], path == 0)
        self.prove("null", [cap,n != 0,p == 0], path == (2<<32))
        self.prove("wrapping", [cap,p != 0,carry], path == (3<<32))
        self.prove("valid-nonempty", [cap,n != 0,p != 0,z.Not(carry)], path == init)

    def lanes(self):
        # Every 8-bit needle and input, every lane in a 512-bit byte vector.
        b,q = z.BitVecs("byte needle",8)
        j = z.BitVec("lane",6)
        r = z.BitVec("remaining",32)
        tail = [z.UGT(r,0),z.ULT(r,64)]
        shift = extend(z.Extract(5,0,r),64)
        mask = (z.BitVecVal(1,64) << shift)-1
        active = bit(mask,j)
        inside = z.ULT(extend(j,32),r)
        needle = z.Extract(7,0,extend(q,32))
        marker = z.Extract(7,0,z.BitVecVal(192,32))
        start = (b & 192) != 128
        # Z3 >= on two bit vectors is signed (VPCMPB predicate 5).
        self.prove("signed-threshold", [], z.And(marker == z.BitVecVal(-64,8), (b >= marker) == start))
        self.prove("full-byte-equality", [], (b == needle) == (b == q))
        self.prove("k3-active-iff-in-slice", tail, active == inside)
        self.prove("k3-cardinality", tail, pop(mask) == r)
        loaded = z.If(active,b,z.BitVecVal(0,8))
        self.prove("zero-masked-load", tail, loaded == z.If(inside,b,z.BitVecVal(0,8)))
        self.prove("k1-masked-eq", tail, z.And(active,loaded == needle) == z.And(inside,b == q))
        self.prove("k2-masked-nlt", tail, z.And(active,loaded >= marker) == z.And(inside,start))
        # A POPCNT is the sum of its 64 mask bits. Prove the bounded
        # prefix-count step for an arbitrary bit in either mask.
        seen, total = z.BitVecs("seen total",32)
        one = z.BitVec("mask_bit",1)
        self.prove("popcnt-bit-step", [z.ULT(seen,64), z.ULE(total,seen)],
                   z.And(z.ULE(total+extend(one,32),seen+1),
                         extend(total+extend(one,32),64) == extend(total,64)+extend(one,64)))
        k = z.BitVec("predicate_mask",64)
        self.prove("full-population", [], z.ULE(pop(k),64))
        self.prove("masked-population", tail, z.ULE(pop(k & mask),r))
        self.prove("wrong-unsigned-threshold", [], z.UGE(b,marker) == start, True)
        self.prove("missing-tail-load-mask", tail, z.BoolVal(True) == inside, True)
        self.prove("missing-equality-mask-zero", tail+[q == 0], (loaded == q) == z.And(inside,b == q), True)
        self.prove("missing-nlt-mask", tail, (loaded >= marker) == z.And(inside,start), True)
        self.prove("using-shift-at-64", [r == 64], active == inside, True)

    def tally(self, words):
        # A single counter suffices for each independent EAX/EDX update.
        # Correct lanes imply a POPCNT no larger than the active extent.
        name = f"words-{words}" if words else "tail"
        n,r,a = z.BitVecs("n r acc",32)
        index = n-r
        pre = [z.ULE(n,65535),z.ULE(r,n),z.ULE(a,index)]
        if words:
            pre.append(z.UGE(r,64*words))
        else:
            pre.extend([z.UGT(r,0),z.ULT(r,64)])
        increment = z.BitVecVal(0,64)
        current = a
        for i in range(words or 1):
            amount = z.BitVec(f"pop{i}",32)
            pre.append(z.ULE(amount,64 if words else r))
            current = current+amount
            increment += extend(amount,64)
            consumed = (i+1)*64 if words else r
            self.prove(f"{name}-add-{i}", pre,
                       z.And(extend(current,64) == extend(a,64)+increment,
                             z.ULE(current,index+consumed),z.ULE(current,65535)))
        if words:
            width = words*64
            new = r-width
            self.prove(name+"-advance", pre, z.And(z.ULT(new,r), n-new == index+width,
                        z.ULE(current,n-new),z.ULE(index+width,n),
                        z.UGE(new,width) == z.UGE(r,width*2)))
            self.prove(name+"-exit", pre+[z.ULT(new,width)], z.ULT(r,width*2))
        else:
            self.prove("tail-final-bounds", pre,z.ULE(current,n))

    def address(self):
        # Unsigned integer interpretation after the wrapper ruled out carry.
        base,n,r,j = z.Ints("base n remaining lane")
        pre = [base > 0, 0 < n, n <= 65535, base+n < 2**64, 0 < r, r <= n, 0 <= j, j < 64]
        ptr = base+(n-r)
        for words in (1,2,4):
            offsets = [i*64 for i in range(words)]
            advance = 64*words
            self.prove(f"read-and-advance-{words}", pre+[r >= advance],
                       z.And(*[z.And(ptr <= ptr+d+j, ptr+d+j < base+n) for d in offsets],
                             ptr+advance == base+(n-(r-advance)), ptr+advance < 2**64),
                       logic="QF_LIA")
        self.prove("masked-address", pre+[r < 64],
                   z.And(ptr >= base, (ptr+j < base+n) == (j < r)),logic="QF_LIA")
        self.prove("wrong-full-tail-address",pre+[r < 64],ptr+j < base+n,True,logic="QF_LIA")

    def packing(self):
        a,b = z.BitVecs("hits starts",32)
        result = extend(a | (b << 16),64)
        pre = [z.ULE(a,65535),z.ULE(b,65535)]
        self.prove("returned-rax", pre, z.And(result == extend(a,64)+65536*extend(b,64),
                   extend(z.Extract(15,0,result),32) == a, extend(z.Extract(31,16,result),32) == b,
                   z.Extract(63,32,result) == 0))
        self.prove("wrong-65536-cap", [a == 65536,b == 0], extend(z.Extract(15,0,result),32) == a, True)

    def run(self):
        self.wrapper()
        self.lanes()
        for k in (1,2,4,0):
            self.tally(k)
        self.address()
        self.packing()
        return dict(unsat=self.passed, counterexamples=self.controls,z3=z.get_version_string())
