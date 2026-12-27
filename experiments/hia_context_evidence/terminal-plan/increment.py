"""One additional explicit AArch64 conditional increment, with independent decode."""
import re
from encoder import Leaf as Original, REGS, CONDITION
from core import Reject, need, z, bv
from decode import assembly, word, decode

MASK = (1 << 64) - 1


class Leaf(Original):
    def instruction(self, src, fields):
        if not fields[0].startswith("csinc."):
            return super().instruction(src, fields)
        need(len(fields) == 4 and all(r in REGS for r in fields[1:]), "register", "plan")
        cond = fields[0][6:]
        need(self.flags == "subtract" and cond in CONDITION, "condition", "plan")
        d, n, m = map(self._reg, fields[1:])
        self._word(0x9A800400 | (m << 16) | (self._condition(CONDITION[cond]) << 12)
                   | (n << 5) | d)
        return dict(form=fields, producer="csinc", constant=None)


def inspect(text, steps):
    need(0 < len(steps) <= 128 and len(text) == 4 * len(steps), "size")
    forms, names = [], []
    for i, step in enumerate(steps):
        raw = text[4*i:4*i+4]
        bits = int.from_bytes(raw, "little")
        if bits & 0xffe00c00 == 0x9a800400 and (bits >> 5) & 31 != 31:
            codes = {0:"eq", 1:"ne", 2:"hs", 3:"lo", 8:"hi", 9:"ls"}
            cc = (bits >> 12) & 15
            regs = [(bits >> k) & 31 for k in (0, 5, 16)]
            need(cc in codes and all(0 <= r < 8 or 9 <= r <= 13 for r in regs), "decode")
            d, n, m = ["x" + str(r) for r in regs]
            form = ["csinc." + codes[cc], d, n, m]
            symbol = (f"cinc {d}, {n}, {codes[cc ^ 1]}" if n == m else
                      f"csinc {d}, {n}, {m}, {codes[cc]}")
        else:
            form = word(raw)
            symbol = assembly(form)
        need(form == step["form"] and (form == ["ret"]) == (i + 1 == len(steps)), "decoded_form")
        forms.append(form)
        names.append(symbol)
    version, listing = decode(text)
    need(version == "19.1.7" and names == listing, "asm_disagrees")
    return forms, listing


# Parser and word accounting from v5-arm-leaf/encoder.py.
def emit(src, plan):
    need(
        type(plan) is str
        and 0 < len(plan) <= 16384
        and plan.endswith("\n")
        and re.fullmatch(r"[\x20-\x7e\n]+", plan),
        "ascii_lf",
        "plan",
    )
    lines = plan.splitlines()
    n = len(src.header)
    need(lines[:n] == src.header, "identity", "plan")
    need(n + 2 <= len(lines) <= n + 128 and lines[-1] == "ret", "terminal", "plan")
    code = Leaf()
    steps = []
    for i, line in enumerate(lines[n:], n + 1):
        try:
            if i == len(lines):
                form = ["ret"]
                anchor = None
            else:
                lhs, marker, anchor = line.partition(" => ")
                form = lhs.split(" ")
                need(
                    marker
                    and all(form)
                    and form[0] != "ret"
                    and (anchor == "-" or anchor in src.paths),
                    "anchor",
                    "plan",
                )
            before = code.offset()
            step = code.instruction(src, form)
            need(code.offset() == before + 4, "hidden_expansion", "plan")
            step.update(line=i, anchor=anchor)
            steps.append(step)
        except Reject as e:
            e.details["plan_line"] = i
            raise
    raw, relocs = code.finalize()
    need(not relocs and not code.fixups and len(raw) == 4 * len(steps), "relocation")
    return raw, steps


# Register semantics from v5-arm-leaf/machine.py with CSINC.
def evaluate(forms, args, *, symbolic=False):
    regs = {f"x{i}": v for i, v in enumerate(args)}
    zero = bv(0) if symbolic else 0
    regs["xzr"] = zero
    writers = {}
    flags = None
    flags_pc = None
    trace = []

    def get(name):
        need(name in regs, "uninitialized")
        if name in writers:
            deps.add(writers[name])
        elif name != "xzr":
            incoming.add(int(name[1:]))
        return regs[name]

    def put(name, result):
        nonlocal value
        value = result if symbolic else result & MASK
        regs[name] = value
        writers[name] = pc

    def choose(code, t, f):
        need(flags is not None and flags_pc is not None, "uninitialized_flags")
        deps.add(flags_pc)
        return z.If(flags[code], t, f) if symbolic else (t if flags[code] else f)

    for i, (op, *a) in enumerate(forms):
        pc = 4 * i
        deps = set()
        incoming = set()
        value = None
        if op == "ret":
            need(i == len(forms) - 1, "early_return")
            value = get("x0")
        elif op == "movz":
            put(a[0], bv(int(a[1])) if symbolic else int(a[1]))
        elif op in ("cmp", "cmp.i") or op.startswith("ccmp."):
            left = get(a[0])
            right = (
                get(a[1]) if op == "cmp" else (bv(int(a[1])) if symbolic else int(a[1]))
            )
            carry = z.UGE(left, right) if symbolic else left >= right
            equal = left == right
            if op.startswith("ccmp."):
                # CCMP substitutes an explicit NZCV literal when the old condition fails.
                # Only unsigned C/Z conditions can be consumed by this profile.
                carry = choose(op[5:], carry, bool(int(a[2]) & 2))
                equal = choose(op[5:], equal, bool(int(a[2]) & 4))
            neg = z.Not if symbolic else lambda v: not v
            conj = z.And if symbolic else lambda x, y: x and y
            hi = conj(carry, neg(equal))
            flags = dict(
                eq=equal, ne=neg(equal), lo=neg(carry), hs=carry, hi=hi, ls=neg(hi)
            )
            flags_pc = pc
            value = flags
        elif op.startswith("csinc."):
            put(a[0], choose(op[6:], get(a[1]), get(a[2]) + 1))
        elif op.startswith("csel."):
            put(a[0], choose(op[5:], get(a[1]), get(a[2])))
        elif op.startswith("cset."):
            put(a[0], choose(op[5:], bv(1) if symbolic else 1, zero))
        elif op == "sub.i":
            put(a[0], get(a[1]) - int(a[2]))
        elif op == "bic":
            put(a[0], get(a[1]) & ~get(a[2]))
        elif op == "orr":
            put(a[0], get(a[1]) | (get(a[2]) << int(a[3])))
        elif op == "madd":
            put(a[0], get(a[1]) * get(a[2]) + get(a[3]))
        elif op in ("ands", "subs"):
            lhs, rhs = get(a[0]), get(a[1])
            put(a[0], lhs & rhs if op == "ands" else lhs - rhs)
            # Deliberately reject any flag consumption until the next cmp.
            flags = flags_pc = None
        else:
            raise ValueError("outside register model")
        trace.append((value, sorted(deps), sorted(incoming)))
    need(forms[-1] == ["ret"], "return_missing")
    return trace[-1][0], trace
