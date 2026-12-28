"""Check local transition contracts on the exact measured SWAR HIA Core."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import tempfile

import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hia_token_corpus"))
import run

WIDTH = {"u8": 8, "u32": 32, "u64": 64, "usize": 64}
P, N, C = z.BitVecs("position length count", 64)
B = z.BitVec("incoming", 8)
X = [z.BitVec("lane_" + str(j), 8) for j in range(8)]
F = z.Bool("flag")
READ = object()
ZERO = z.BitVecVal(0, 64)
ONE = z.BitVecVal(1, 64)


def among(b, options):
    return z.Or(*(b == x for x in options))


def between(b, a, c):
    return z.And(z.UGE(b, a), z.ULE(b, c))


def digit(b):
    return between(b, 48, 57)


def lower(b):
    return between(b, 97, 122)


def first(b):
    return z.Or(lower(b), between(b, 65, 90), b == 95)


def name(b):
    return z.Or(first(b), digit(b), b == 46)


def plain(b):
    return z.And(between(b, 32, 126), b != 34, b != 92)


def space(b):
    return among(b, b" \t\n\r")


def sign(b):
    return among(b, b"(){}[],:=->")


def first_stop(accept):
    # Byte seven is always left for an explicit decision.
    index, byte = z.BitVecVal(7, 64), X[7]
    for j in reversed(range(7)):
        ok = accept(X[j])
        index, byte = z.If(ok, index, j), z.If(ok, byte, X[j])
    return index, byte


def contracts():
    """Independent scalar predicates, reference offsets and outgoing arguments."""
    cur = (READ, P, C)
    nxt = (READ, P+1, C)
    a = X[0]
    simple = z.Or(lower(a), digit(a))
    identifier = z.Or(lower(B), digit(B))
    common = z.Or(space(B), sign(B))
    # The count argument of rare is unused on the non-sign path. Model its
    # transport independently from the count required on an accepted byte.
    carried = C + z.If(z.ULE(B, 32), ZERO, ONE)
    plus = C + z.If(space(B), ZERO, ONE)
    j, stop = first_stop(lambda b: z.Or(lower(b), digit(b)))
    k, end = first_stop(plain)
    more = z.ULT(P+1, N)
    eight = z.UGE(N-P, 8)
    return {
        # Input tuple, minimum remaining bytes, local premise, predicate and
        # two destination tuples. Return blocks have only the result.
        "entry": ((READ,), 0, P == 0, N != 0, ("step", READ, ZERO, ZERO), ("done", ZERO)),
        "step": (cur, 1, True, z.And(lower(a), eight), ("wide", READ, P, C+1),
                 ("symbol", *nxt, a)),
        "wide": (cur, 8, lower(a),
                 z.And(z.Or(space(stop), among(stop, b"(),:=->")), z.ULT(P+j+1, N)),
                 ("step", READ, P+j+1, C+z.If(space(stop), ZERO, ONE)), ("name", READ, P+j, C)),
        "name": (cur, 1, True, z.And(simple, more),
                 ("name", *nxt), ("finish_name", *nxt, a, simple)),
        "finish_name": ((*cur, B, F), 0, F == identifier, name(B),
                        ("check_name", *cur), ("symbol", *cur, B)),
        "symbol": ((*cur, B), 0, True, z.And(common, z.ULT(P, N)),
                   ("step", READ, P, plus), ("rare", *cur, B, common, carried)),
        "rare": ((*cur, B, F, carried), 0, F == common, common,
                 ("done", plus), ("classify", *cur, B)),
        "classify": ((*cur, B), 0, True, B == 34, ("string", *cur), ("alnum", *cur, B)),
        "alnum": ((*cur, B), 0, True, first(B),
                  ("check_name", READ, P, C+1), ("number", READ, P, C+1, B)),
        "check_name": (cur, 0, True, z.ULT(P, N), ("name", *cur), ("done", C)),
        "number": ((*cur, B), 0, True, digit(B), ("number_next", *cur), ("bad",)),
        "number_next": (cur, 0, True, z.ULT(P, N), ("number_look", *cur), ("done", C)),
        "number_look": (cur, 1, True, digit(a), ("number_next", *nxt), ("step", *cur)),
        "string": (cur, 0, True, eight, ("string_span", *cur), ("short_string", *cur)),
        "short_string": (cur, 0, True, z.ULT(P, N), ("string_read", *cur), ("bad",)),
        "string_span": (cur, 8, True, z.And(end == 34, z.ULT(P+k+1, N)),
                        ("step", READ, P+k+1, C+1), ("string_read", READ, P+k, C)),
        "string_read": (cur, 1, True, z.And(plain(a), more), ("string_read", *nxt),
                        ("content", *nxt, a, a != 34)),
        "content": ((*cur, B, F), 0, F == (B != 34), B != 34,
                    ("escaped", *cur, B), ("resume", READ, P, C+1)),
        "escaped": ((*cur, B), 0, True, z.And(B == 92, z.ULT(P, N)),
                    ("read_escape", *cur), ("bad",)),
        "read_escape": (cur, 1, True, among(a, b'\\"/bfnrt'), ("string", *nxt), ("bad",)),
        "resume": (cur, 0, True, z.ULT(P, N), ("step", *cur), ("done", C)),
        "done": ((C,), 0, True, z.Extract(31, 0, C)),
        "bad": ((), 0, True, z.BitVecVal(0xffffffff, 32)),
    }


def expression(op, args, attrs, typ, checks):
    if op == "const":
        return z.BitVecVal(attrs["value"], WIDTH[typ])
    if op == "buffer.len":
        run.require(args[0] is READ, "unknown buffer")
        return N
    if op in {"buffer.load", "buffer.load.u64.le"}:
        buf, pos = args
        run.require(buf is READ, "unknown buffer")
        if op == "buffer.load.u64.le":
            checks.extend([pos == P, z.ULE(pos, N), z.UGE(N-pos, 8)])
            return z.Concat(*reversed(X))
        checks.extend([z.ULT(pos, N), z.ULT(pos-P, 8)])
        value = X[7]
        for j in reversed(range(7)):
            value = z.If(pos-P == j, X[j], value)
        return value
    if op == "int.cast":
        run.require(attrs == {"mode": "wrap"}, "unsupported cast")
        a, = args
        size = WIDTH[typ]
        return z.ZeroExt(size - a.size(), a) if size >= a.size() else z.Extract(size-1, 0, a)
    if op == "select":
        return z.If(*args)
    if op == "bit.not":
        return ~args[0]
    a, b = args
    if op in {"int.shl.checked", "int.shr.checked"}:
        checks.append(z.ULT(b, a.size()))
        return a << b if op == "int.shl.checked" else z.LShR(a, b)
    return {
        "int.add.wrap": lambda: a+b, "int.sub.wrap": lambda: a-b, "int.mul.wrap": lambda: a*b,
        "bit.or": lambda: a | b, "bit.and": lambda: a & b, "bit.xor": lambda: a ^ b,
        "bool.or": lambda: z.Or(a, b), "bool.and": lambda: z.And(a, b),
        "compare.eq": lambda: a == b, "compare.ne": lambda: a != b,
        "compare.ge": lambda: z.UGE(a, b), "compare.gt": lambda: z.UGT(a, b),
        "compare.lt": lambda: z.ULT(a, b), "compare.le": lambda: z.ULE(a, b),
    }[op]()


RANK = ("entry", "finish_name", "symbol", "rare", "classify", "alnum", "number", "number_next",
        "number_look", "check_name", "name", "content", "escaped", "read_escape", "string",
        "short_string", "string_span", "string_read", "resume", "step", "wide")


def check_successor(checks, source, dest, args, taken, reference):
    """Show premises of each taken successor and progress on the bounded input."""
    if dest in {"bad", "done"}:
        return
    run.require(args[0] is READ, "expected the original read loan")
    pos = args[1]
    # Equal positions are permitted only along increasing rank. Every cycle
    # must therefore move forward and the pointer never exceeds the length.
    progress = z.ULE(P, pos) if RANK.index(source) < RANK.index(dest) else z.ULT(P, pos)
    checks.append(z.Implies(taken, z.And(progress, z.ULE(pos, N), z.UGE(N-pos, reference[dest][1]))))
    if dest == "wide":
        checks.append(z.Implies(taken, z.And(pos == P, lower(X[0]))))
    elif dest == "finish_name":
        checks.append(z.Implies(taken, args[4] == z.Or(lower(args[3]), digit(args[3]))))
    elif dest == "rare":
        byte = args[3]
        checks.append(z.Implies(taken, args[4] == z.Or(space(byte), sign(byte))))
        checks.append(z.Implies(taken, args[5] == args[2]+z.If(z.ULE(byte, 32), ZERO, ONE)))
    elif dest == "content":
        checks.append(z.Implies(taken, args[4] == (args[3] != 34)))
    else:
        run.require(reference[dest][2] is True, "unmodeled incoming premise")


def verify(block, reference):
    contract = reference[block["id"]]
    args, need, premise, condition, *edges = contract
    env = {p["name"]: v for p, v in zip(block["params"], args, strict=True)}
    assumed = z.And(z.ULE(N, run.LIMIT), z.ULE(P, N), z.UGE(N-P, need), premise)
    checks = []
    for op in block["ops"]:
        out, = op["out"]
        env[out["name"]] = expression(op["op"], [env[x] for x in op["args"]], op["attrs"],
                                      out["type"], checks)
    term = block["term"]
    if edges:
        run.require(term["op"] == "branch", "missing branch")
        checks.append(env[term["cond"]] == condition)
        for kind, spec in zip(("then", "else"), edges, strict=True):
            run.require(term[kind]["target"] == spec[0], "wrong destination")
            taken = condition if kind == "then" else z.Not(condition)
            check_successor(checks, block["id"], spec[0], [env[a] for a in term[kind]["args"]],
                            taken, reference)
            for arg, expected in zip(term[kind]["args"], spec[1:], strict=True):
                if expected is READ:
                    run.require(env[arg] is READ, "wrong read loan")
                else:
                    checks.append(z.Implies(taken, env[arg] == expected))
    else:
        run.require(term["op"] == "ret" and len(term["values"]) == 1, "missing return")
        checks.append(env[term["values"][0]] == condition)
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=30000)
    solver.add(assumed)
    run.require(solver.check() == z.sat, "empty premise")
    solver.add(z.Not(z.And(*checks)))
    query = solver.to_smt2()
    result = solver.check()
    if result != z.unsat:
        raise ValueError(f"{block['id']} {result} " + (str(solver.model()) if result == z.sat else ""))
    return {"block": block["id"], "checks": len(checks), "minimum_remaining": need,
            "premise": "sat", "disagreement": str(result), "query_sha256": run.digest(query.encode())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    report = json.loads((args.results / "measurements.json").read_bytes())
    measured = report["build"]["candidates"]["swar"]
    data = (HERE / "swar.hepta").read_bytes()
    run.require(run.digest(data) == measured["source_sha256"] and report["revision"] == run.REV,
                "expected the measured SWAR source")
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tree, _ = run.snapshot(Path(scratch))
        sys.path.insert(0, str(tree))
        from hepta.hia_agent_assembly import assemble_program
        program = assemble_program(data.decode())
        run.require(program.sha256 == measured["core_sha256"], "different Core")
        function, = program.as_dict()["functions"]
        reference = contracts()
        blocks = function["blocks"]
        run.require(function["entry"] == "entry" and set(reference) == {b["id"] for b in blocks},
                    "different block inventory")
        rows = [verify(b, reference) for b in blocks]
        print(json.dumps({"solver": z.get_version_string(), "core_sha256": program.sha256,
                          "checker_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                          "scope": "local Core block contracts, successor premises and cursor progress",
                          "whole_program_equivalence": False, "machine_refinement": False,
                          "obligations": rows}, indent=2))


if __name__ == "__main__":
    main()
