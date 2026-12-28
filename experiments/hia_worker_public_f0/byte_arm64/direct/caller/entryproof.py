# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Decode and validate the direct ELF entry against an abstract u8 body and write result."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import sys

import z3 as z

BASE = 0x400000
ENTRY = 176
BODY = 256
BODY_VALIDATOR = "6a80ac14a2577ea97af436668a6afe783710e4569c86bcf97bd8819299d535f8"
DIRECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DIRECT))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def header(image):
    """Consume the actual ELF64 header and both complete program headers."""
    need(type(image) is bytes and 284 <= len(image) <= 8320 and len(image) % 4 == 0, "image extent")
    ident, kind, arch, version, pc, phoff, shoff, flags, eh, ph, n, sh, m, names = unpack_from(
        "<16sHHIQQQIHHHHHH", image)
    need(ident == b"\x7fELF\x02\x01\x01" + bytes(9) and (kind, arch, version) == (2, 183, 1), "ELF identity")
    need((phoff, shoff, flags, eh, ph, n, sh, m, names) == (64, 0, 0, 64, 56, 2, 0, 0, 0), "ELF tables")
    load, mode, start, va, pa, filesz, memsz, align = unpack_from("<IIQQQQQQ", image, phoff)
    need((load, mode, start, va, pa, align) == (1, 5, 0, BASE, BASE, 65536), "RX load segment")
    need(filesz == memsz == len(image) and va % align == start % align and va+memsz <= BASE+align, "segment size")
    need(pc % 4 == 0 and pc == va + phoff + n*ph == BASE+ENTRY and pc+80 < va+memsz, "entry location")
    stack = unpack_from("<IIQQQQQQ", image, phoff + ph)
    need(stack == (0x6474e551, 6, 0, 0, 0, 0, 0, 16), "GNU stack segment")
    return unpack_from("<20I", image, pc-va)


def b64(value):
    return z.BitVecVal(value, 64)


def pc(index):
    return b64(BASE+ENTRY+4*index)


def _condition(left, right, cond):
    # SUBS XZR. EQ and NE consume the Z flag.
    need(cond in (0, 1), "unsupported flag condition")
    zero = left - right == 0
    return zero if cond == 0 else z.Not(zero)


def _prove(lemmas, witnesses):
    """Check reachability separately so inconsistent assumptions cannot pass."""
    engine = z.SolverFor("QF_UFBV")
    engine.set(timeout=10000)
    for condition in witnesses:
        engine.push()
        engine.add(condition)
        need(engine.check() == z.sat, "unwitnessed premise")
        engine.pop()
    engine.add(z.Or(*(z.Not(prop) for _, prop in lemmas)))
    result = engine.check()
    if result == z.sat:
        model = engine.model()
        for label, prop in lemmas:
            if z.is_false(model.eval(prop, model_completion=True)):
                raise ValueError("caller counterexample: " + label)
    need(result == z.unsat, "unresolved caller proof")


@lru_cache(maxsize=4)
def _prove_words(words):
    """One symbolic induction step for every input, output position and callee depth."""
    need(len(words) == 20, "caller extent")

    def fields(index, mask, pattern):
        value = words[index]
        need(value & mask == pattern, f"instruction form {index}")
        return value

    def imm(index, pattern):
        return b64((fields(index, 0xffc003ff, pattern) >> 10) & 4095)

    def mov(index, reg):
        return b64((fields(index, 0xffe0001f, 0xd2800000 | reg) >> 5) & 65535)

    def svc(index):
        return b64((fields(index, 0xffe0001f, 0xd4000001) >> 5) & 65535)

    def target(index, opcode):
        disp = fields(index, 0xfc000000, opcode) & 0x3ffffff
        return pc(index) + (z.SignExt(38, z.BitVecVal(disp, 26)) << 2)

    top, depth, result = z.BitVecs("incoming_sp callee_depth write_return", 64)
    byte_index, watched, old = z.BitVecs("iteration output_position unwritten", 8)
    n, j = z.ZeroExt(56, byte_index), z.ZeroExt(56, watched)
    callee = z.Function("verified_u8_body", z.BitVecSort(8), z.BitVecSort(8))
    stack_need = 256 + (depth << 7)
    low = top - stack_need
    valid = z.And(z.UGE(depth, 1), z.ULE(depth, 4), top & 15 == 0, z.UGE(top, stack_need),
                  z.Or(z.ULE(top, BASE), z.UGE(low, BASE+65536)))
    lemmas = []

    def check(label, *claims):
        lemmas.append((label, z.Implies(valid, z.And(*claims))))

    # SUB SP. MOVZ X19. ADD X20,SP. No incoming register values are assumed.
    sp = top - imm(0, 0xd10003ff)
    initial_index = mov(1, 19)
    initial_cursor = sp + imm(2, 0x910003f4)
    check("initialize", sp == top-256, sp & 15 == 0, initial_index == 0, initial_cursor == sp)
    check("stack separation", sp - (depth << 7) == low, z.ULT(low, sp), z.ULT(sp, top),
          z.UGE(sp, depth << 7), z.ULE(stack_need, 768),
          z.Or(z.ULE(top, BASE), z.UGE(low, BASE+65536)))

    # Inductive state X19=n and X20=SP+n. The verified BL returns an
    # arbitrary deterministic byte for each of the 256 canonical arguments.
    fields(3, 0xffffffff, 0xaa1303e0)  # ORR X0,XZR,X19
    argument = n
    cursor = sp+n
    destination = target(4, 0x94000000)
    link = pc(4)+4
    check("body call", destination == BASE+BODY, link == pc(5), z.ULE(argument, 255),
          z.UGE(cursor, sp), z.ULT(cursor, top))
    returned = z.ZeroExt(56, callee(z.Extract(7, 0, argument)))
    store = fields(5, 0xffe00fff, 0x38000680)  # STRB W0,[X20],#simm9
    step = z.SignExt(55, z.BitVecVal((store >> 12) & 511, 9))
    next_cursor = cursor + step
    next_n = n + imm(6, 0x91000273)
    check("advance", next_n == n + 1, next_cursor == sp+next_n, z.ULE(next_cursor, top),
          z.ULT(256-next_n, 256-n))
    # Check an arbitrary byte of the caller's buffer, with unconstrained
    # previous contents outside the already initialized prefix.
    before = z.If(z.ULT(j, n), callee(watched), old)
    after = z.If(sp+j == cursor, z.Extract(7, 0, returned), before)
    check("prefix", z.Implies(n == 0, before == old),
          after == z.If(z.ULT(j, next_n), callee(watched), old),
          z.Implies(n == 255, z.And(next_cursor == top, after == callee(watched))))
    bound = imm(7, 0xf100027f)
    branch = fields(8, 0xff000010, 0x54000000)
    displacement = z.SignExt(45, z.BitVecVal((branch >> 5) & 0x7ffff, 19))
    taken = _condition(next_n, bound, branch & 15)
    successor = z.If(taken, pc(8)+(displacement << 2), pc(8)+4)
    check("loop edge", successor == z.If(n == 255, pc(9), pc(3)))

    # Write is modeled as a returning boundary. X0 may hold ANY 64-bit
    # result. Only nonnegative counts up to the requested length are used
    # for a prefix-delivery interpretation.
    descriptor = mov(9, 0)
    buffer = sp + imm(10, 0x910003e1)
    count = mov(11, 2)
    check("write ABI", descriptor == 1, buffer == sp, count == 256,
          buffer+count == top, z.UGE(buffer+j, sp), z.ULT(buffer+j, top), mov(12, 8) == 64, svc(13) == 0)
    compare = imm(14, 0xf100001f)
    select = fields(15, 0xffff0fff, 0x9a9f07e0)  # CSINC X0,XZR,XZR,cond
    status = z.If(_condition(result, compare, (select >> 12) & 15), b64(0), b64(1))
    check("exit ABI", mov(16, 8) == 93, svc(17) == 0, status == z.If(result == 256, b64(0), b64(1)))
    check("short write", z.Implies(z.ULT(result, 256), z.And(status == 1, z.ULT(buffer+result, top))))
    check("negative errno", z.Implies(z.And(result >= -4095, result < 0), status == 1))
    check("write prefix", z.Implies(z.And(n == 255, z.ULE(result, count), z.ULT(j, result)),
          z.And(after == callee(watched), z.ULT(buffer+j, buffer+result))))
    # An exit SVC is assumed not to return. The two trailing instructions are
    # validated separately as a dormant abort path into the same exit block.
    check("abort edge", mov(18, 0) == 2, target(19, 0x14000000) == pc(16))
    witnesses = [z.And(valid, depth == d, n == i, j == pos, result == r)
                 for d, i, pos, r in ((1,0,0,256), (4,255,255,255), (4,255,0,0),
                                      (2,3,2,-1), (3,1,2,-4095), (4,255,3,257))]
    _prove(lemmas, witnesses)
    return len(lemmas), len(witnesses)


def check_caller(image):
    """Conditional only. No claim about the function body without verify_program()."""
    need(z.get_version_string() == "4.15.4", "unqualified solver")
    words = header(image)
    obligations, witnesses = _prove_words(words)
    return dict(stub_sha256=digest(image[ENTRY:BODY]), caller_obligations=obligations,
                premise_witnesses=witnesses, loop_iterations=256, output_bytes=256,
                write_requests=1, exit_sp_below_initial_bytes=256, stack_drift_per_call=0)


def verify_program(program, image):
    """Compose the conditional caller proof with fresh verification of this exact body's words."""
    caller = check_caller(image)
    import a64proof
    need(digest(Path(a64proof.__file__).read_bytes()) == BODY_VALIDATOR, "body verifier identity")
    checked = a64proof.verify_program(program, image)
    need(checked["elf"] == digest(image) and checked["counterexamples"] == "unsat" and
         checked["entry_stack_bound"] in (128,256,384,512), "body proof")
    # The proved body starts at byte 256. Its admitted instruction subset
    # only writes W0..W2, SP and X30. Explicitly check the load destinations
    # and reject any future decoder extensions before importing its summary.
    fixed = {"add", "sub", "mul", "mvn", "eor", "and", "orr", "eor_one", "cmp", "cmp_zero",
             "ret", "decr", "incr", "movz", "ubfm", "csinc", "csel", "bl", "b", "cbz"}
    for ins in a64proof.decode(image):
        need(ins.op in fixed or (ins.op in ("strw","ldrw") and ins.arg in (0,1,2))
             or (ins.op in ("strx","ldrx") and ins.arg == 30), "callee register preservation")
    return dict(schema="hia.a64.direct-entry-integrated.v1", core_sha256=checked["core"],
                wire_sha256=checked["wire"], elf_sha256=checked["elf"], caller=caller,
                body_words=checked["words"], body_obligations=checked["obligations"],
                body_stack_bytes=checked["entry_stack_bound"], total_stack_bound_bytes=256+checked["entry_stack_bound"],
                caller_checked_under_model=True, kernel_verified=False, hardware_verified=False, release_authority=False)
