# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prove the f22 projection used by reverse_cold.sh on the retained sources.

Local induction, restricted to the HIA operations in the changed region.
Single-threaded, fixed 1 MiB workspace and 64-bit usize. The source byte
checks, solver and executable comparisons have distinct scopes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

import z3 as z


ORIGINAL = "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6"
REDUCED = "9f14578bc54558f85dd5ed33072d5e7a42cd7dbd25703f65e1a821589b74b000"
REGION = (5, 6, 7, 9, 10, 11, 12, 14)
DROP = {7: {15}, 10: {10, 15}, 11: {10, 15}, 12: {10, 15}, 14: {10, 15}}
MEMORY = z.Array("workspace", z.BitVecSort(64), z.BitVecSort(8))


def require(condition, why):
    if not condition:
        raise ValueError(why)


def locked(path, pin):
    require(path.is_file() and not path.is_symlink(), "missing ordinary file")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == pin, "source digest changed")
    return raw.decode("ascii")


def graph(source):
    before, rest = source.split("\nfn f22(")
    function, after = rest.split("\nend\n", 1)
    module, other = before.split("\n", 1)
    signature, *chunks = function.split("\nblock b")
    blocks = {}
    for chunk in chunks:
        header, *body = chunk.splitlines()
        name, args = header[:-1].split("(")
        index = int(name)
        require(header.endswith(")") and index not in blocks and body, "block shape")
        params = tuple(tuple(v.split(":")) for v in args.split(","))
        blocks[index] = params, tuple(body)
    # The module name selects an ABI and is compared separately.
    return module, (other, signature, after), blocks


def projection(block, values):
    return tuple(v for i, v in enumerate(values) if i not in DROP.get(block, ()))


def well_formed(left, right):
    lm, ls, old = graph(left)
    rm, rs, new = graph(right)
    require(lm == "hia-asm.v1 hepta.hia.program.v9 native64_cold", "A64 entry")
    require(rm == "hia-asm.v1 hepta.hia.program.v9 selfhost_exec", "x64 entry")
    require(ls == rs and old.keys() == new.keys(), "unrelated source changed")
    changed = {b for b in old if old[b] != new[b]}
    require(changed == set(DROP) | {5, 6, 9}, "unexpected block changes")
    for b, (params, body) in old.items():
        require(new[b][0] == projection(b, params), "wrong parameter deletion")
        if b not in REGION:
            # Check that only b5 can be entered from outside the region.
            for target in re.findall(r"\bb(\d+)\(", body[-1]):
                require(int(target) not in REGION or int(target) == 5, "other entry")
    widths = []
    for source in (left, right):
        sizes = [len(args.split(",")) for args in re.findall(
            r"^block b\d+\((.*)\)$", source, re.M)]
        widths.append((len(sizes), max(sizes), sum(n > 16 for n in sizes)))
    require(widths == [(552, 18, 5), (552, 16, 0)], "parameter widths")
    return old, new


def readable(at):
    # Workspace length is checked by f0. A valid eight-byte read cannot wrap.
    return z.ULE(at, 1048576 - 8)


def load(at):
    return z.Concat(*(z.Select(MEMORY, at + i) for i in reversed(range(8))))


def invariant(b, values):
    if b not in REGION or b == 5:
        return z.BoolVal(True)
    cursor = values[3]
    return z.And(readable(cursor), values[10] == load(cursor),
                 values[15] == cursor + 40)


def symbols(b, params):
    values = []
    for name, typ in params:
        key = f"b{b}_{name}"
        if typ == "mutbuf":
            require(not values, "unexpected buffer alias")
            value = MEMORY
        elif typ == "u64":
            value = z.BitVec(key, 64)
        elif typ == "bool":
            value = z.Bool(key)
        else:
            raise ValueError(typ)
        values.append(value)
    require(params[0][1] == "mutbuf", "missing workspace")
    return tuple(values)


def evaluate(blocks, b, values):
    params, body = blocks[b]
    require(len(params) == len(values), "argument count")
    regs = {n: (t, x) for (n, t), x in zip(params, values)}
    guards = []
    arithmetic = {
        "int.add.wrap": lambda x, y: x + y,
        "int.sub.wrap": lambda x, y: x - y,
        "int.mul.wrap": lambda x, y: x * y,
    }
    tests = {
        "compare.ge": z.UGE, "compare.gt": z.UGT, "compare.lt": z.ULT,
        "compare.eq": lambda x, y: x == y, "compare.ne": lambda x, y: x != y,
    }
    for statement in body[:-1]:
        match = re.fullmatch(
            r"  (v\d+):(\w+) = ([\w.]+)\(([^)]*)\)(?: (\{.*\}))?", statement)
        require(match, statement)
        dst, typ, op, operands, attrs = match.groups()
        args = [regs[v] for v in operands.split(",")] if operands else []
        ts = [t for t, _ in args]
        vs = [x for _, x in args]
        expected = ("u64", ["u64", "u64"])
        if op == "const":
            expected = ("u64", [])
            require(attrs and re.fullmatch(r'\{"value":\d+\}', attrs), "constant")
            result = z.BitVecVal(json.loads(attrs)["value"], 64)
        elif op == "int.cast":
            expected = ("usize", ["u64"])
            require(attrs == '{"mode":"wrap"}', "64-bit word cast")
            result = vs[0]
        elif op == "buffer.load.u64.le":
            expected = ("u64", ["mutbuf", "usize"])
            require(vs[0] is MEMORY, "workspace")
            guards.append(readable(vs[1]))
            result = load(vs[1])
        elif op in arithmetic:
            result = arithmetic[op](*vs)
        elif op in tests:
            expected = ("bool", ["u64", "u64"])
            result = tests[op](*vs)
        elif op == "select":
            expected = ("u64", ["bool", "u64", "u64"])
            result = z.If(*vs)
        elif op == "bool.and":
            expected = ("bool", ["bool", "bool"])
            result = z.And(*vs)
        else:
            # In particular there is no write or call in this region.
            raise ValueError(op)
        require(op in ("const", "int.cast") or attrs is None, "attributes")
        require(dst not in regs and expected == (typ, ts), statement)
        regs[dst] = typ, result
    tail = body[-1].split()
    if tail[0] == "branch":
        ty, cond = regs[tail[1]]
        require(ty == "bool" and len(tail) == 4, "branch")
        targets = tail[2:]
    else:
        require(tail[0] == "jump" and len(tail) == 2, "jump")
        cond, targets = z.BoolVal(True), tail[1:]
    edges = []
    for target in targets:
        match = re.fullmatch(r"b(\d+)\(([\w,]+)\)", target)
        require(match, "edge")
        number, names = match.groups()
        number = int(number)
        args = [regs[n] for n in names.split(",")]
        require([t for t, _ in args] == [t for _, t in blocks[number][0]], target)
        edges.append((number, tuple(x for _, x in args)))
    return z.And(*guards), cond, edges


def obligations(old, new):
    for b in REGION:
        before = symbols(b, old[b][0])
        pre = invariant(b, before)
        ok1, c1, e1 = evaluate(old, b, before)
        ok2, c2, e2 = evaluate(new, b, projection(b, before))
        require([a for a, _ in e1] == [a for a, _ in e2], "branch targets")
        yield f"b{b}.access", z.And(pre, ok1 != ok2), z.unsat
        yield f"b{b}.branch", z.And(pre, ok1, ok2, c1 != c2), z.unsat
        for i, ((dest, out), (_, actual)) in enumerate(zip(e1, e2)):
            on_path = z.And(pre, ok1, ok2, c1 if i == 0 else z.Not(c1))
            expected = projection(dest, out)
            require(len(expected) == len(actual), "projection width")
            post = z.And(invariant(dest, out),
                         *(a == bval for a, bval in zip(expected, actual)))
            key = f"b{b}.b{dest}"
            # Feasibility is local under the invariant, not global reachability.
            yield key + ".local", on_path, z.sat
            yield key + ".step", z.And(on_path, z.Not(post)), z.unsat


def check(query, want, label):
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(query)
    got = solver.check()
    require(got == want, f"{label} expected {want}, got {got}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    left = locked(root / "input/cold.hepta", ORIGINAL)
    right = locked(root / "generated/reverse.hepta", REDUCED)
    old, new = well_formed(left, right)
    results = {"unsat": [], "sat": [], "mutation_sat": []}
    for label, query, want in obligations(old, new):
        check(query, want, label)
        results[str(want)].append(label)
    require(len(results["unsat"]) == 29 and len(results["sat"]) == 13, "coverage")
    for needle, wrong, label in (
        ('v1673:u64 = const() {"value":40}', 'v1673:u64 = const() {"value":41}',
         "b7.b9.step"),
        ("v1675:usize = int.cast(v203)", "v1675:usize = int.cast(v211)",
         "b12.access"),
    ):
        require(right.count(needle) == 1, "mutation location")
        _, bad = well_formed(left, right.replace(needle, wrong))
        (query,) = [q for name, q, _ in obligations(old, bad) if name == label]
        check(query, z.sat, label)
        results["mutation_sat"].append(label)
    print(json.dumps({
        "schema": "hia.reverse_cold.f22.v1", "original_sha256": ORIGINAL,
        "reduced_sha256": REDUCED, "z3": z.get_version_string(),
        "region": REGION, "removed_slots": {b: sorted(v) for b, v in DROP.items()},
        "max_block_parameters": [18, 16], "checks": results,
    }, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
