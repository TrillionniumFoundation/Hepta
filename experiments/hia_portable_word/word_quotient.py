# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Local step and inductive arithmetic checks for the pinned f25 quotient helper."""
from hashlib import sha256


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def prove(program):
    import z3 as z
    need(z.get_version_string() == "4.15.4", "pinned Z3 required")
    fn, = [x for x in program.as_dict()["functions"] if x["name"] == "f25"]
    start, reject, loop, end = fn["blocks"]
    need([b["id"] for b in fn["blocks"]] == ["b0", "b1", "b2", "b3"] and
         fn["entry"] == "b0" and [p["name"] for p in fn["params"]] == ["v0","v1","v2"] and
         [p["name"] for p in loop["params"]] == ["v6","v7","v8","v9","v10"] and
         [p["name"] for p in end["params"]] == ["v25"], "block inventory")
    need(not reject["ops"] and reject["term"] == {"op":"trap", "code":"division_by_zero"}
         and not end["ops"] and end["term"] == {"op":"ret","values":["v25"]}, "terminal blocks")
    need(start["term"] == dict(op="branch", cond="v4", then=dict(target="b1", args=[]),
                               **{"else":dict(target="b2", args=["v0","v1","v5","v3","v3"])}) and
         loop["term"] == dict(op="branch", cond="v24", then=dict(target="b3", args=["v22"]),
                              **{"else":dict(target="b2", args=["v6","v7","v12","v22","v19"])}),
         "control flow")
    checks = []

    def check(label, assumptions, failure):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(*assumptions, failure)
        query = solver.to_smt2().encode()
        result = str(solver.check())
        need(result == "unsat", (label, result))
        checks.append(dict(name=label, query_sha256=sha256(query).hexdigest(), result=result))

    def evaluate(block, env):
        faults = []
        for row in block["ops"]:
            op = row["op"]
            args = [env[key] for key in row["args"]]
            if op in ("int.shr.checked", "int.shl.checked"):
                faults.append(z.UGE(args[1], 64))
            if op == "const":
                value = z.BitVecVal(row["attrs"]["value"], 64)
            else:
                value = {
                    "compare.eq": lambda a,b: a == b, "compare.ge": z.UGE,
                    "int.sub.wrap": lambda a,b: a-b, "int.shr.checked": z.LShR,
                    "int.shl.checked": lambda a,b: a << b, "bit.and": lambda a,b: a & b,
                    "bit.or": lambda a,b: a | b, "select": z.If,
                }[op](*args)
            out, = row["out"]
            env[out["name"]] = value
        return env, faults

    n,d,i,q,r = z.BitVecs("n d i q r", 64)
    first, faults = evaluate(start, {"v0":n, "v1":d})
    check("entry_and_trap", [], z.Or(first["v4"] != (d == 0), first["v3"] != 0,
                                      first["v5"] != 64, *faults))
    env, faults = evaluate(loop, dict(zip(("v6","v7","v8","v9","v10"), (n,d,i,q,r), strict=True)))
    # Before step k, q and r are each below 2**k. k is at most 63 here.
    assumptions = [z.UGE(i,1), z.ULE(i,64), z.UGT(d,0), z.ULT(r,d),
                   z.ULT(q,1 << 63), z.ULT(r,1 << 63)]
    wide = lambda x: z.ZeroExt(1,x)
    bit = wide(z.LShR(n,i-1) & 1)
    t = 2*wide(r)+bit
    take = z.UGE(t, wide(d))
    digit = z.If(take, z.BitVecVal(1,65), z.BitVecVal(0,65))
    check("checked_shift_and_progress", assumptions, z.Or(*faults, env["v12"] != i-1,
                                                           env["v24"] != (i == 1)))
    check("next_numerator_bit", assumptions,
          wide(z.LShR(n, i-1)) != 2*wide(z.LShR(n, i))+bit)
    check("step_in_widened_arithmetic", assumptions, z.Or(
        wide(env["v22"]) != 2*wide(q)+digit,
        wide(env["v19"]) != z.If(take,t-wide(d),t), z.UGE(env["v19"],d)))
    # For an arbitrary radix bound B=2**k, establish the next local bounds.
    # Splitting the carry cases keeps the arithmetic queries linear.
    D,Q,R,B,b = z.Ints("D Q R B b")
    T = 2*R+b
    conditions = [B > 0, D > 0, 0 <= Q, Q < B, 0 <= R, R < B, R < D, 0 <= b, b <= 1]
    for carry in (0,1):
        p, residual = 2*Q+carry, T-carry*D
        # Cancel the two Q*D terms by polynomial normalization.
        identity = z.simplify(p*D + residual - (2*(Q*D+R)+b), som=True)
        need(z.is_int_value(identity) and identity.as_long() == 0, "prefix identity")
        check("induction_"+str(carry), conditions+[T >= D if carry else T < D],
              z.Or(p < 0, p >= 2*B, residual < 0, residual >= 2*B, residual >= D))
    return dict(symbol="f25", checks=checks, iterations=64, arithmetic="unsigned",
                scope="verified Core helper step, branch wiring and arithmetic induction",
                instruction_translation_proved=False)
