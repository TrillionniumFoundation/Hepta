"""Pure AAPCS64 semantic model for a previously decoded, closed register subset."""

from core import need, bv, z, RET, FLAGS, query, core, spec

MASK = (1 << 64) - 1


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
                get(a[1]) if a[1].startswith("x") else (bv(int(a[1])) if symbolic else int(a[1]))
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


def prove(src, forms, steps, listing):
    params = src.fn["params"]
    x = [z.BitVec(f"arg_{i}", 64) for i in range(len(params))]
    expected, values = core(src.fn, x)
    actual, trace = evaluate(forms, x, symbolic=True)
    checks = []
    ledger = []
    for i, (step, form, asm, (value, deps, incoming)) in enumerate(
        zip(steps, forms, listing, trace, strict=True)
    ):
        name = step["anchor"]
        path = None
        if form == ["ret"]:
            relation = actual != expected
            checks.extend(
                [
                    (step["line"], relation),
                    (step["line"], actual != spec(src.fn["name"], x)),
                ]
            )
            path = RET
        elif name != "-":
            target = values[name]
            path = src.paths[name]
            if form[0] in ("cmp", "cmp.i") or form[0].startswith("ccmp."):
                need(src.operations.get(name) in FLAGS, "predicate_anchor")
                value = value[FLAGS[src.operations[name]]]
            elif z.is_bool(target):
                target = z.If(target, bv(1), bv(0))
            checks.append((step["line"], value != target))
        ledger.append(
            dict(
                pc=i * 4,
                asm=asm,
                line=step["line"],
                producer=step["producer"],
                direct=path,
                consumers=[],
                depends_on=deps,
                constant=src.paths.get(step["constant"]),
                parameters=[src.paths[params[j]["name"]] for j in incoming],
            )
        )
    for row in reversed(ledger):
        paths = {row["direct"]} if row["direct"] else set(row["consumers"])
        need(paths, "unused_support")
        for pc in row["depends_on"]:
            need(0 <= pc < row["pc"] and pc % 4 == 0, "dependency")
            parent = ledger[pc // 4]
            parent["consumers"] = sorted(set(parent["consumers"]) | paths)
    proof = query(checks, "a64_values_core_and_rule")
    return proof, ledger
