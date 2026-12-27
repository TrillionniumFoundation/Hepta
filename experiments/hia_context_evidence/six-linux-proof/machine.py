"""Closed symbolic analysis for the two relocated weighted wrappers.

Use the checkout's instruction decoders. Extend A64 only for the precise extra
forms listed below. This model never maps, loads or runs an object.
"""
from collections import Counter
import struct

import z3 as z
from hepta.hia_arm64_object_machine import decode_arm64_scalar
from hepta.hia_safe_core_x64 import decode as decode_x64

BASE = 0x100000
ABORT = 0x180000


def need(ok, why):
    if not ok:
        raise ValueError(why)


def decode(text, x86):
    """Return each instruction as (op, operands, size). Targets are text offsets."""
    if x86:
        return {at: (i.op, i.args, i.size) for at, i in decode_x64(text).items()}
    code = {}
    for at in range(0, len(text), 4):
        w, = struct.unpack_from("<I", text, at)
        if w >> 26 in (0b000101, 0b100101):  # B or BL, signed imm26 scaled by four
            imm26 = w & 0x3ffffff
            delta = 4 * (imm26 - (1 << 26) if imm26 & (1 << 25) else imm26)
            op, args = "call" if w >> 31 else "jmp", (at + delta,)
        elif w == 0x9b4a7d2e:
            op, args = "smulh", (14, 9, 10)
        elif w == 0x937ffd2f:
            op, args = "asr", (15, 9, 63)
        elif w == 0xd4200000:
            op, args = "brk", ()
        else:
            i, = decode_arm64_scalar(text[at:at+4])
            op, args = i.operation, i.arguments
        code[at] = (op, args, 4)
    return code


def analyze(t, x86, code, entry, ref):
    """One deterministic trace, from public entry through nested return and RET.

    Reject conditional instructions. Neither of these two texts consumes any
    flags, so arbitrary status bits (including undefined flags) cannot affect
    the trace. All memory operations must be complete aligned 8-byte words.
    """
    def var(name):
        return z.BitVec(name, 64, ctx=t.ctx)

    bv = t.bv
    sp, fp = (4, 5) if x86 else (31, 29)
    args = (7, 6, 2, 1) if x86 else (0, 1, 2, 3)
    keep = (3, 5, 12, 13, 14, 15) if x86 else tuple(range(18, 30))
    depth = 216 if x86 else 224
    home = -56 if x86 else -64
    outslot = home + 40
    s, retpc = var("entry_sp"), var("caller_return")
    r = {n: var("incoming_" + str(n)) for n in range(16 if x86 else 32)}
    r.update(zip(args, t.words))
    r[sp] = s
    if not x86:
        r[30] = retpc
    incoming = dict(r)
    # A valid mapped private stack and reachable instruction/return addresses
    # are environmental premises. Model numeric non-wrap, alignment and
    # disjointness from the resolved text and the abort sentinel separately.
    top = 8 if x86 else 0
    align = 8 if x86 else 0
    domain = z.And(s & 15 == align, z.UGE(s, depth), z.UGE(s + top, s),
                   z.Or(z.ULE(s + top, BASE), z.UGT(s - depth, ABORT)),
                   (retpc & (0 if x86 else 3)) == 0)
    stack = {0: retpc} if x86 else {}
    path, unseen, transfers, traffic = [], [], [], []
    checks = {key: [] for key in ("stack", "alignment", "params", "control", "preserved")}
    frames = []
    nested = []
    visits = set()
    floor = 0

    def offset(expr):
        v = z.simplify(expr - s)
        need(z.is_bv_value(v), "not a fixed SP displacement")
        return v.as_signed_long()

    def checked_sp():
        nonlocal floor
        delta = offset(r[sp])
        floor = min(floor, delta)
        checks["stack"].extend((z.UGE(r[sp], s - depth), z.ULE(r[sp], s)))
        checks["alignment"].append((r[sp] & (7 if x86 else 15)) == 0)
        return delta

    def mem(address, value=None):
        n = offset(address)
        need(n % 8 == 0 and -4096 <= n <= 8, "unsupported word address")
        write = value is not None
        traffic.append((pc, "W" if write else "R", n))
        # All bytes, including both words of register pair operations. Caller
        # return slot can be read, but cannot be changed, by the x86 wrapper.
        checks["stack"].extend((z.UGE(address, r[sp]), z.UGE(address + 8, address),
                                z.ULE(address + 8, s if write else s + top)))
        if frames and n >= home:
            transfers.append(("W" if write else "R", n))
        if write:
            stack[n] = value
        else:
            if n not in stack:
                # These are real stack probes, not initialized application data.
                unseen.append((pc, n))
                stack[n] = var("initial_private_slot_" + str(n).replace("-", "m"))
            return stack[n]

    def pop():
        val = mem(r[sp])
        r[sp] = r[sp] + 8
        return val

    pc = entry
    for _ in range(len(code)):
        need(pc in code and pc not in visits, "bad instruction boundary or cycle")
        visits.add(pc)
        path.append(pc)
        op, a, size = code[pc]
        follow = pc + size
        checked_sp()
        if op == "push" and x86:
            need(a == (fp,), "unexpected push")
            r[sp] = r[sp] - 8
            mem(r[sp], r[fp])
        elif op == "leave" and x86:
            r[sp] = r[fp]
            checked_sp()
            r[fp] = pop()
        elif op == "stp_pre" and not x86:
            need(a == (29, 30, 31, -16), "unexpected frame save")
            r[sp] = r[sp] + a[3]
            checked_sp()
            mem(r[sp], r[29])
            mem(r[sp] + 8, r[30])
        elif op == "ldp_post" and not x86:
            need(a == (29, 30, 31, 16), "unexpected frame restore")
            r[29] = mem(r[sp])
            r[30] = mem(r[sp] + 8)
            r[sp] = r[sp] + a[3]
        elif op == "mov":
            d, n = a
            need(x86 or max(d, n) < 31, "unmodeled XZR move")
            r[d] = r[n]
        elif op == "immediate_alu" and x86:
            kind, d, imm = a
            need(kind == "sub" and d == sp, "unexpected immediate")
            r[d] = r[d] - imm
        elif op in ("add_imm", "sub_imm") and not x86:
            d, n, imm = a
            r[d] = r[n] + (imm if op == "add_imm" else -imm)
        elif op in ("load", "ldr", "lea"):
            d, n, imm = a
            need(x86 or d < 31, "unmodeled XZR load")
            address = r[n] + imm
            r[d] = address if op == "lea" else mem(address)
        elif op in ("store", "str"):
            if x86:
                n, imm, d = a
            else:
                d, n, imm = a
                need(d < 31, "unmodeled XZR store")
            mem(r[n] + imm, r[d])
        elif op in ("imul", "add", "sub") and x86:
            d, n = a
            left, right = r[d], r[n]
            # Two-operand IMUL keeps the low half, independent of signedness.
            r[d] = left * right if op == "imul" else left + right if op == "add" else left - right
        elif op in ("smulh", "mul", "asr", "adds", "subs") and not x86:
            d, n, m = a
            need(n < 31 and (op == "asr" or m < 31), "unexpected XZR operand")
            if op == "smulh":
                result = z.Extract(127, 64, z.SignExt(64, r[n]) * z.SignExt(64, r[m]))
            elif op == "asr":
                result = r[n] >> m
            elif op == "mul":
                result = r[n] * r[m]
            else:
                result = r[n] + r[m] if op == "adds" else r[n] - r[m]
            if d == 31:
                need(op == "subs" and a == (31, 14, 15), "unexpected flag-only operation")
                # CMP writes NZCV only. No instruction in the profile reads it.
            else:
                r[d] = result
        elif op == "jmp":
            follow, = a
        elif op == "call":
            target, = a
            need(target != ABORT - BASE, "reachable abort")
            need(target == 0 and not frames and pc >= entry, "wrong call destination")
            checks["alignment"].append(r[sp] & 15 == 0)
            checks["params"].extend((r[sp] == s + home, r[args[0]] == s + home,
                                     r[args[1]] == s + outslot))
            for i, word in enumerate(t.words):
                where = home + 8 * i
                need(where in stack, "argument not placed")
                checks["params"].append(stack[where] == word)
            frames.append((follow, dict(r)))
            if x86:
                r[sp] = r[sp] - 8
                mem(r[sp], bv(BASE + follow))
            else:
                r[30] = bv(BASE + follow)
            nested.append((pc, target, follow))
            follow = target
        elif op == "ret":
            if x86:
                actual = pop()
            else:
                need(a[0] < 31, "invalid RET register")
                actual = r[a[0]]
            if frames:
                follow, before = frames.pop()
                # Proof obligation for this edge precedes use of its fixed
                # continuation. No assumption of a correct return is asserted.
                checks["control"].append(actual == bv(BASE + follow))
                checks["preserved"].extend(r[i] == before[i] for i in (*keep, sp))
                need(outslot in stack, "helper produced no result")
                checks["params"].append(stack[outslot] == ref)
            else:
                checks["control"].append(actual == retpc)
                checks["preserved"].extend(r[i] == incoming[i] for i in keep)
                checks["preserved"].append(r[sp] == s + top)
                if not x86:
                    checks["preserved"].append(r[30] == retpc)
                break
        else:
            raise ValueError("unsupported reachable operation: " + op)
        pc = follow
    else:
        raise ValueError("no final return")

    need(len(nested) == 1 and len(checks["control"]) == 2, "missing nested return")
    bad = {key: z.Not(z.And(*vs)) for key, vs in checks.items()}
    bad["result"] = r[0] != ref
    bad["short_stack"] = z.Or(*(z.ULT(s + n, s - (depth - 16)) for _, _, n in traffic))
    consumes = [pc for pc,(op,_,_) in code.items() if op in ("cmovne","setcc","jcc")]
    need(not consumes, "unmodeled flag read")
    writes = [pc for pc,(op,_,_) in code.items()
              if op in ("immediate_alu", "imul", "add", "sub", "adds", "subs")]
    inventory = dict(decoded=len(code), visited=len(path), unreachable=sorted(set(code) - visits),
                     flag_consumers=consumes, flag_writers=writes, visited_offsets=path, nested_call=nested[0],
                     callee_preserved=list(keep), entry_sp_mod16=align,
                     active_stack_bytes=-floor, sp_after_ret_delta=offset(r[sp]),
                     argument_slots=[home + i*8 for i in range(4)], result_slot=outslot,
                     caller_frame_transfers=transfers, initial_stack_probes=unseen,
                     stack_word_operations=dict(Counter(mode for _, mode, _ in traffic)),
                     stack_checks=len(checks["stack"]), alignment_checks=len(checks["alignment"]))
    return domain, bad, inventory
