"""A conditional equivalence check for the two frozen SSE2 matrix schedules.

No matrix code is run. The proof uses a narrow recognizer for the complete
current text and explicit mathematical models of its recognized operations.
It relies on the stated x86, ABI and existing scalar operation contracts.
"""
from __future__ import annotations

import argparse
from hashlib import sha1
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_ordered_gemm as emitted
from time_ordered_gemm import ref, need, wire, digest

SCHEMA = "hepta.hia.ordered-gemm-proof.v1"
MASK = (1 << 64)-1
FRAC = (1 << 52)-1
LIMIT = 60000
INPUTS = {
    "ordered-static.json": "c8d175c0af6135a9b2f411d73ac90bccbaa39a59",
    "time_ordered_gemm.py": "a7792be20848b6126d09baf29a395f3165b5d2d0",
    "ordered_gemm.s": "2929adc1c384cd5aafa39b787206ea9a486b01e5",
    "ordered_gemm.hepta": "9cec9f175971cef4e694531a85d98c682644b7c7",
    "check_binary64.py": "d2c6cbc0749b8ce7081f3f9307074ccfd96769a2",
}


class Reader:
    """Consume a fixed grammar. Check actual relative targets, including error paths."""
    def __init__(self, data):
        self.data, self.pc, self.labels, self.jumps = data, 0, {}, []

    def take(self, size):
        part = self.data[self.pc:self.pc+size]
        need(len(part) == size, "truncated text")
        self.pc += size
        return part

    def expect(self, pattern):
        raw = bytes.fromhex(pattern)
        need(self.take(len(raw)) == raw, f"unexpected instruction ending at {self.pc}")

    def number(self, size):
        return int.from_bytes(self.take(size), "little")

    def mark(self, label):
        need(label not in self.labels, "duplicate label")
        self.labels[label] = self.pc

    def jump(self, condition, label):
        code = self.number(1)
        if condition == "always":
            need(code in (0xeb, 0xe9), "unconditional branch")
            width = 1 if code == 0xeb else 4
        else:
            cc = dict(below=2, above_equal=3, equal=4, different=5, below_equal=6, above=7)[condition]
            if code == 0x0f:
                need(self.number(1) == 0x80+cc, "long condition")
                width = 4
            else:
                need(code == 0x70+cc, "short condition")
                width = 1
        displacement = int.from_bytes(self.take(width), "little", signed=True)
        self.jumps.append((self.pc+displacement, label))

    def complete(self):
        need(self.pc == len(self.data), "unexpected trailing instructions")
        for where, label in self.jumps:
            need(where == self.labels[label], "wrong branch destination "+label)
        return len(self.jumps)


def guards(r):
    r.jump("always", "begin")
    for status, label in enumerate(("extent", "null", "address", "alias"), 1):
        r.mark(label)
        r.expect("b8")
        need(r.number(4) == status, "ABI status")
        r.expect("48c1e020 c3")
    for status, label in enumerate(("shape", "domain"), 1):
        r.mark(label)
        r.expect("b8")
        need(r.number(4) == status, "Core status")
        r.expect("c3")
    r.mark("begin")
    # pointer, length register pairs are (RDI,RSI), (RDX,RCX), (R8,R9).
    for i, (cmp_, length, pointer, end) in enumerate((
        ("4881fe", "4885f6", "4885ff", "4889f8 4801f0"),
        ("4881f9", "4885c9", "4885d2", "4889d0 4801c8"),
        ("4981f9", "4d85c9", "4d85c0", "4c89c0 4c01c8"))):
        r.expect(cmp_)
        need(r.number(4) == 1 << 20, "borrow limit")
        r.jump("above", "extent")
        r.expect(length)
        r.jump("equal", "range"+str(i))
        r.expect(pointer)
        r.jump("equal", "null")
        r.expect(end)
        r.jump("below", "address")
        r.mark("range"+str(i))
    r.expect("4d85c9")
    r.jump("equal", "shape_checks")
    r.expect("4f8d1408")
    for i, (test, end, comparison) in enumerate((
        ("4885f6", "4889f8 4801f0", "4939fa"),
        ("4885c9", "4889d0 4801c8", "4939d2"))):
        r.expect(test)
        r.jump("equal", "disjoint"+str(i))
        r.expect(end+" 4c39c0")
        r.jump("below_equal", "disjoint"+str(i))
        r.expect(comparison)
        r.jump("above", "alias")
        r.mark("disjoint"+str(i))
    r.mark("shape_checks")
    r.expect("4c8b542408 4d85d2")
    r.jump("equal", "shape")
    r.expect("4981fa 00020000")
    r.jump("above", "shape")
    for size in ("4881fe 00080000", "4c89d0 48c1e00a 4839c1", "4c89d0 48c1e004 4939c1"):
        r.expect(size)
        r.jump("different", "shape")
    r.expect("4989fb 4801fe 4531c9")
    r.mark("word")
    r.expect("498b03 4801c0")             # RAX = 2 * word mod 2**64
    r.jump("equal", "valid")
    r.expect("4889c1 48c1e935 81f9")
    low = r.number(4)
    r.jump("below", "domain")
    r.expect("81f9")
    high = r.number(4)
    r.jump("above", "domain")
    r.expect("a9")
    mask = r.number(4)
    r.jump("different", "domain")
    r.expect("81f9")
    normal = r.number(4)
    r.jump("above_equal", "valid")
    r.expect("81e9")
    bias = r.number(4)
    r.expect("48d3e0")
    r.jump("different", "domain")
    r.mark("valid")
    r.expect("4983c308 4939f3")
    r.jump("below", "word")
    r.expect("4585c9")
    r.jump("different", "matrix")
    r.expect("41ffc1 4989d3 4c89d6 48c1e60a 4801d6")
    r.jump("always", "word")
    r.mark("matrix")
    # Save before setting RNE, all exceptions masked, gradual underflow.
    r.expect("4883ec10 0fae1c24 c7442404 801f0000 0fae542404 4f8d0cd0")
    return low, high, mask, normal, bias


def kernel(r, width):
    """Read packed lane definitions, return byte strides plus the per-lane offsets."""
    tag = str(width)+"_"
    r.mark(tag+"cols")
    r.expect("4983fa")
    need(r.number(1) == width, "block bound")
    r.jump("below", tag+"exit")
    for index in range(width):
        r.expect("660f57")
        need(r.number(1) == 0xc0+9*index, "accumulator initialized to +0")
    r.expect("31c9")                     # byte offset k starts at zero
    r.mark(tag+"k")
    r.expect("f20f10240f 660f16a40f")    # XMM4 = [H[k], H[128+k]]
    high = r.number(4)
    offsets = []
    for j in range(width):
        r.expect("f20f10")
        modrm = r.number(1)
        reg = (modrm >> 3) & 7
        need(reg >= 5 and modrm & 0xc7 in (4, 0x84) and r.number(1) == 0x0a, "weight addressing")
        disp = r.number(4) if modrm & 0x80 else 0
        r.expect("660f14")
        need(r.number(1) == 0xc0+reg*9, "broadcast low weight to both lanes")
        r.expect("660f59")
        need(r.number(1) == 0xc4+8*reg, "MULPD weight by H")
        r.expect("660f58")
        need(r.number(1) == 0xc0+8*j+reg, "ADDPD to matching accumulator")
        offsets.append(disp)
    r.expect("4883c1")
    delta = r.number(1)
    r.expect("4881f9")
    limit = r.number(4)
    r.jump("below", tag+"k")
    stores = []
    for j in range(width):
        for lane in (3, 7):
            r.expect("660fc5")
            need(r.number(1) == 0xc0+j and r.number(1) == lane, "top exponent word")
            r.expect("25 f07f0000 3d f07f0000")
            r.jump("equal", tag+"nonfinite")
        for row, op in enumerate(("66410f13", "66410f17")):
            r.expect(op)
            modrm = r.number(1)
            need(modrm & 0xbf == 8*j+row, "result register")
            disp = r.number(1) if modrm & 0x40 else 0
            need(disp < 128, "nonnegative disp8")
            stores.append(disp)
    strides = []
    for op, size in (("4983c0", 1), ("4983c1", 1), ("4881c2", 4), ("4983ea", 1)):
        r.expect(op)
        strides.append(r.number(size))
    r.jump("always", tag+"cols")
    r.mark(tag+"nonfinite")
    r.expect("0fae1424 4883c410 b803000000 c3")
    r.mark(tag+"exit")
    if width == 1:
        r.expect("0fae1424 4883c410 31c0 c3")
    need(high == limit == 1024 and delta == 8, "two ordered rows")
    need(offsets == [1024*j for j in range(width)], "one weight per column")
    need(stores == [8*j for j in range(width) for _ in range(2)], "one result per row and column")
    need(strides == [8*width, 8*width, 1024*width, width], "pointer and count changes")
    return dict(width=width, h=[0, high], weights=offsets, stores=stores, strides=strides,
                k_step=delta, k_limit=limit)


def prove(log, name, premise, statement):
    solver = z.Solver()
    solver.set(timeout=LIMIT)
    solver.add(premise)
    live = solver.check()
    need(live == z.sat, name+" infeasible or unknown premise "+str(live))
    solver.add(z.Not(statement))
    result = solver.check()
    if result == z.unknown:
        raise ValueError(name+" unknown: "+solver.reason_unknown())
    if result == z.sat:
        raise ValueError(name+" counterexample "+str(solver.model()))
    need(result == z.unsat, name+" failed")
    log[name] = dict(premise="sat", counterexample="unsat", query_sha256=digest(solver.sexpr().encode()))


def intervals(log):
    # Mathematical addresses model u64 after proving that guarded additions
    # cannot wrap. Lengths are in bytes; one-past addresses must fit as well.
    x, y, a, b = z.Ints("x y a b")
    bounds = z.And(x >= 0, y >= 0, a >= 0, b >= 0, x+a <= MASK, y+b <= MASK)
    overlap = z.And(a != 0, b != 0, x+a > y, y+b > x)
    prove(log, "overlap", bounds, overlap == (z.If(x > y, x, y) < z.If(x+a < y+b, x+a, y+b)))
    prove(log, "scan", z.And(x > 0, a > 0, a % 8 == 0, x+a <= MASK, b >= 0, 8*b < a),
          z.And(x+8*b >= x, x+8*b+8 <= x+a, x+8*b+8 <= MASK,
                (x+8*b+8 == x+a) == (b+1 == a/8)))
    n, c, j, k, h, w, out = z.Ints("n c j k h w out")
    def separated(left, size):
        return z.Or(left+size <= out, out+16*n <= left)
    base = z.And(n >= 1, n <= 512, h > 0, w > 0, out > 0, h+2048 <= MASK,
                 w+1024*n <= MASK, out+16*n <= MASK, separated(h, 2048), separated(w, 1024*n))
    prove(log, "sized_buffers", base, z.And(1024*n <= 1 << 20, 16*n <= 1 << 20,
                                           out+8*n <= MASK, w+1024*n <= MASK))
    for width in (1, 4):
        pre = z.And(base, c >= 0, c+width <= n, j >= 0, j < width, k >= 0, k < 128)
        for row in (0, 1):
            hp = h+1024*row+8*k
            wp = w+1024*c+8*k+1024*j
            yp = out+8*row*n+8*c+8*j
            prove(log, f"width_{width}_row_{row}", pre, z.And(
                hp == h+8*(row*128+k), wp == w+8*((c+j)*128+k), yp == out+8*(row*n+c+j),
                hp >= h, hp+8 <= h+2048, wp >= w, wp+8 <= w+1024*n,
                yp >= out, yp+8 <= out+16*n, hp+8 <= MASK, wp+8 <= MASK, yp+8 <= MASK,
                z.Or(yp+8 <= hp, hp+8 <= yp), z.Or(yp+8 <= wp, wp+8 <= yp),
                w+1024*(c+width) <= w+1024*n,
                out+8*row*n+8*(c+width) <= out+16*n, n-c-width >= 0,
                8*k+8 <= 1024, (8*k+8 == 1024) == (k == 127)))


def domain(constants):
    """Check exponent-indexed zero masks for every binary64 bit pattern.

    A fixed exponent leaves 52 free fraction bits. Equality of required-zero
    masks characterizes all those fractions at once, including both signs.
    """
    low, high, mask, normal, bias = constants
    need((low, high, mask, normal, bias) == (874, 1150, (1 << 30)-1, 897, 863), "guard constants")
    accepted = 0
    for e in range(2048):
        if e == 0:
            # The initial word doubling is zero exactly for the two signed
            # zeros. Every other exponent-zero input fails the lower bound.
            accepted += 2
            continue
        if not low <= e <= high:
            need(e-1023 < -149 or e-1023 > 127, "outside finite binary32")
            continue
        # Doubling modulo 2**64 removes the sign. TEST sees the low 30
        # doubled bits. The conditional SHL tests the remaining low bits.
        required = mask >> 1
        if e < normal:
            count = e-bias
            need(1 <= count < 64 and 1+count >= 12, "exponent disappears in SHL")
            required |= MASK >> (1+count)
        core = (1 << (926-e if e < 897 else 29))-1
        # For f32 subnormals the least quantum is 2**-149; for normals
        # retain 24 significant bits, including the leading one.
        unbiased = e-1023
        width = min(24, unbiased+150)
        dropped = 53-width
        need(1 <= width <= 24 and required == core == (1 << dropped)-1, "fraction precision")
        scale = unbiased-(width-1)
        need(-149 <= scale <= 104, "dyadic exponent")
        accepted += 2*(1 << (width-1))
    need(accepted == 2*255*(1 << 23), "all finite binary32 encodings")
    return dict(exponents=2048, accepted_bit_patterns=accepted, signed_zeros=2)


def arithmetic(log):
    # Every nonzero operand is ±C*2**e with C < 2**24, -149 <= e <= 104.
    # Hence every product uses at most 48 bits, is an exact multiple of
    # Q=2**-298, and its nonzero leading bit lies in [-298,255].
    coefficient = ((1 << 24)-1)**2
    need(coefficient.bit_length() == 48 and 48 <= 53, "exact product precision")
    need(-298 >= -1022 and 255 <= 1023, "product exponent range")
    # Sign of a zero product is XOR, also commutative when operands swap.
    p, q = z.Bools("p q")
    prove(log, "product_sign", z.BoolVal(True), z.Xor(p, q) == z.Xor(q, p))

    # Nearest-even on nonnegative integer magnitudes. For a truncated
    # quotient t and a remainder r in [0,d), choose t or t+1.
    t, r, d = z.Ints("t r d")
    up = z.Or(r+r > d, z.And(r+r == d, t % 2 == 1))
    result = z.If(up, t+1, t)
    error = z.If(up, d-r, r)
    prove(log, "nearest_even", z.And(t >= 0, r >= 0, d > 0, r < d), z.And(
        z.Or(result == t, result == t+1), error >= 0, error+error <= d,
        z.Implies(error+error == d, result % 2 == 0),
        z.Implies(r == 0, result == t), z.Implies(r+r < d, result == t),
        z.Implies(r+r > d, result == t+1)))
    prove(log, "carry_normalization", z.And(t >= 1 << 52, t < 1 << 53, r >= 0, d > 0, r < d),
          z.And(result >= 1 << 52, result <= 1 << 53,
                z.Implies(result == 1 << 53, z.And(t == (1 << 53)-1, up, result/2 == 1 << 52))))

    # Bound each signed partial sum in integer units Q. For m significant
    # positions D = 2**max(0,m-53) is the rounding interval in these units.
    # A rounding step increases the magnitude by at most floor(D/2).
    term = coefficient << (2*104+298)
    need(term < 1 << 554, "one finite product")
    limit, largest_shift = 0, 0
    for _ in range(128):
        exact_bound = limit + term
        shift = max(0, exact_bound.bit_length()-53)
        largest_shift = max(largest_shift, shift)
        limit = exact_bound + ((1 << shift)//2)
        need(limit < 1 << 562, "bounded accumulator")
    # Check the competing unit formulas for every possible bit length.
    # With <=53 bits the Q-scaled integer is exact. With >53 bits the
    # representable spacing is an integer multiple of Q, so rounding stays
    # on that lattice. Cancellation cannot create a smaller nonzero number.
    for size in range(1, 563):
        exponent = size-1-298
        quantum = exponent-52
        shift = max(0, size-53)
        need(-1022 <= exponent <= 1023 and -298+shift == max(-298, quantum), "normal spacing")
        need(exponent+1 <= 1023, "rounding carry finite")
    return dict(product_precision_bits=48, product_min_exponent=-298, product_max_exponent=255,
                unit_exponent=-298, steps=128, upper_bound_exclusive_exponent=264,
                max_discarded_bits=largest_shift, checked_bit_lengths=562)


def schedule(blocks):
    """Compare complete ordered expression trees at a symbolic starting column.

    The two operands of a multiply commute by the finite dyadic lemma. The
    order of every addition, including the initial +0, remains significant.
    """
    trees = []
    for block in blocks:
        live = [[("positive_zero",), ("positive_zero",)] for _ in range(block["width"])]
        for offset in range(0, block["k_limit"], block["k_step"]):
            for j, cbase in enumerate(block["weights"]):
                for lane, hbase in enumerate(block["h"]):
                    # The decoded MULPD multiplies W by H in these lanes.
                    mul = ("exact_mul", ("H", hbase+offset), ("W", cbase+offset))
                    live[j][lane] = ("add_rne", live[j][lane], mul)
        for j in range(block["width"]):
            for row in (0, 1):
                want = ("positive_zero",)
                for k in range(128):
                    mul = ("exact_mul", ("H", 8*(row*128+k)), ("W", 8*(j*128+k)))
                    want = ("add_rne", want, mul)
                need(want == live[j][row], "exact arithmetic tree")
                trees.append(digest(wire(want)))
    checked = 0
    for n in range(1, 513):
        emitted_rows = []
        c, remaining, w_offset, y_offset = 0, n, 0, [0, 8*n]
        for block in blocks:
            width = block["width"]
            while remaining >= width:
                need((remaining, w_offset, y_offset) == (n-c, 1024*c, [8*c, 8*(n+c)]), "column induction")
                for j in range(width):
                    for row in (0, 1):
                        address = y_offset[row]+block["stores"][2*j+row]
                        need(address == 8*(row*n+c+j), "row-major output")
                        emitted_rows.append(address)
                y_offset[0] += block["strides"][0]
                y_offset[1] += block["strides"][1]
                w_offset += block["strides"][2]
                remaining -= block["strides"][3]
                c += width
        need(remaining == 0 and c == n and sorted(emitted_rows) == list(range(0, 16*n, 8)),
             "output coverage, uniqueness, termination")
        checked += len(emitted_rows)
    return dict(sizes=512, output_positions=checked, arithmetic_trees=len(trees),
                tree_digest=digest(wire(trees)))


def decode(text, width):
    r = Reader(text)
    constants = guards(r)
    blocks = [kernel(r, w) for w in ([4, 1] if width == 4 else [1])]
    branches = r.complete()
    need(constants == (874, 1150, (1 << 30)-1, 897, 863), "domain constants")
    return constants, blocks, branches


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-root", required=True, type=Path)
    opts = cli.parse_args()
    for name, oid in INPUTS.items():
        raw = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == oid, name)
    previous = json.loads((HERE/"ordered-static.json").read_bytes())
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    core = gemm.classify(gemm.reference_program())
    need(previous["core"] == core.sha256 == emitted.CORE, "source graph identity")
    log = {}
    intervals(log)
    rounding = arithmetic(log)
    products = {}
    with TemporaryDirectory(prefix="matrix-evidence-") as root:
        for w in (1, 4):
            text = emitted.assemble_reference(w, Path(root))
            record = previous["ordered"][str(w)]
            need(digest(text) == record["text"] and len(text) == record["text_bytes"], "measured code")
            constants, blocks, branches = decode(text, w)
            # A static sensitivity check only. Never execute changed text.
            refused = 0
            for pos in range(len(text)):
                changed = text[:pos]+bytes([text[pos]^1])+text[pos+1:]
                try:
                    decode(changed, w)
                except ValueError:
                    refused += 1
            need(refused == len(text), "single low-bit perturbations")
            products[str(w)] = dict(text=record["text"], bytes=len(text), branches=branches, blocks=blocks,
                                    refused=refused, input_domain=domain(constants), schedule=schedule(blocks))
    result = dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), main=ref.MAIN,
                  core=core.sha256, inputs=INPUTS, products=products, rounding=rounding,
                  solver=z.get_version_string(), timeout_ms=LIMIT, queries=log,
                  scope="Conditional equivalence of complete recognized SSE2 schedules to the "
                        "strict ordered dot-product expression over admitted inputs. Trust SysV, "
                        "decoded instruction meanings, RNE binary64 and the frozen Core contract. "
                        "No universal compiler, reference software or hardware refinement.")
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
