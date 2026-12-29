# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Six-result HIA source fixtures. Only the hosted parser and Python Core VM are used."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations, permutations, product
import json
import os
from pathlib import Path
import sys

WIDTH = {**{s + str(n): n for s in ("u", "i") for n in (8, 16, 32, 64)},
         "usize": 64, "isize": 64}
SCALARS = (*WIDTH, "bool", "unit")
MIX = ("u8", "i16", "bool", "u64", "unit", "isize")
IDENTITY = tuple(range(6))
ROTATE = (5, 3, 1, 4, 0, 2)
MASK = 2**64 - 1
VECTORS = (0, 3, 70, 127, 255, 338, 2**15, 2**31 - 1, 2**32,
           0x123456789abcdef, 2**63, MASK - 8, MASK)


def need(test, context):
    if not test:
        raise ValueError(context)


def digest(data):
    return sha256(data).hexdigest()


def reordered(row, order):
    need(tuple(sorted(order)) == tuple(range(len(row))), "invalid permutation")
    return tuple(row[i] for i in order)


def bindings(prefix, types):
    return ",".join(f"{prefix}{i}:{typ}" for i, typ in enumerate(types))


def generate(types=MIX, order=ROTATE):
    """Return v2 source. Main writes the reordered first call and the intact second call."""
    out = reordered(types, order)
    n = len(types)
    source = ["hia-asm.v2 hepta.hia.program.v9 selfhost_exec",
              "fn main(s:readbuf,d:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(begin)",
              "block begin(*)", "  zero:usize = const 0", "  x:u64 = buffer.load.u64.le(s,zero)",
              f"  {bindings('a', out)} = call permute(x)", "  nine:u64 = const 9",
              "  y:u64 = int.add.wrap(x,nine)", f"  {bindings('b', types)} = call values(y)"]
    for k, typ in enumerate((*out, *types)):
        src = ("a" if k < n else "b") + str(k % n)
        if typ == "unit":
            # Unit has one value and no observable bits. Also check None in the Core VM.
            source.append(f"  v{k}:u64 = const 0")
            src = f"v{k}"
        elif typ == "bool":
            source.extend([f"  yes{k}:u64 = const 1", f"  no{k}:u64 = const 0",
                           f"  v{k}:u64 = select({src},yes{k},no{k})"])
            src = f"v{k}"
        elif typ != "u64":
            source.append(f'  v{k}:u64 = int.cast({src}) {{"mode":"wrap"}}')
            src = f"v{k}"
        source.extend([f"  at{k}:usize = const {8*k}",
                       f"  _ = buffer.store.u64.le(d,at{k},{src})"])
    source.extend([f"  size:u32 = const {16*n}", "  ret(size)", "end",
                   f"fn permute(z:u64) -> ({','.join(out)}) effects() entry(p)",
                   "block p(*)", f"  {bindings('r', types)} = call values(z)",
                   "  ret(" + ",".join(f"r{i}" for i in order) + ")", "end",
                   f"fn values(c:u64) -> ({','.join(types)}) effects() entry(q)", "block q(*)"])
    for i, typ in enumerate(types):
        if typ == "unit":
            source.append(f"  t{i}:unit = const null")
            continue
        source.append(f"  k{i}:u64 = const {67*i+3}")
        if typ == "bool":
            source.append(f"  t{i}:bool = compare.lt(c,k{i})")
        else:
            name = f"t{i}" if typ == "u64" else f"wide{i}"
            source.append(f"  {name}:u64 = int.add.wrap(c,k{i})")
            if typ != "u64":
                source.append(f'  t{i}:{typ} = int.cast({name}) {{"mode":"wrap"}}')
    source.extend(["  ret(" + ",".join(f"t{i}" for i in range(n)) + ")", "end", ""])
    return "\n".join(source).encode("ascii")


def values(types, x):
    need(type(x) is int and 0 <= x <= MASK, "u64 required")
    def project(i, typ):
        k = 67*i + 3
        if typ == "bool":
            return x < k
        if typ == "unit":
            return None
        modulus = 1 << WIDTH[typ]
        value = (x + k) % modulus
        return value - modulus if typ.startswith("i") and value >= modulus//2 else value
    return tuple(project(i, typ) for i, typ in enumerate(types))


def expected(types, order, x):
    first = reordered(values(types, x), order)
    second = values(types, (x + 9) & MASK)
    return b"".join((0 if t is None else int(t) & MASK).to_bytes(8, "little")
                    for t in (*first, *second))


def pairs():
    # Over F_13, distinct i,j determine a,b from a+i*b and a+j*b.
    rows = {tuple(SCALARS[((a+i*b) % 13) % 12] for i in IDENTITY)
            for a, b in product(range(13), repeat=2)}
    for i, j in combinations(IDENTITY, 2):
        need({(row[i], row[j]) for row in rows} == set(product(SCALARS, repeat=2)), (i, j))
    return sorted(rows)


def cases():
    for n in (1, 2, 3, 4, 5, 7):
        yield "arity", ("u64",)*n, tuple(reversed(range(n))), VECTORS
    yield "mixed", MIX, ROTATE, VECTORS
    for types in pairs():
        yield "pair", types, ROTATE, VECTORS
    for order in permutations(IDENTITY):
        yield "order", ("u64",)*6, order, (0, MASK)


def negatives():
    source = generate(MIX, IDENTITY).decode("ascii")
    first = bindings("r", MIX)
    ret = "ret(r0,r1,r2,r3,r4,r5)"
    for i, j in combinations(IDENTITY, 2):
        p = list(IDENTITY)
        p[i], p[j] = p[j], p[i]
        yield "call-types", source.replace(first, bindings("r", reordered(MIX, p)))
        yield "return-types", source.replace(ret, "ret(" + ",".join(f"r{k}" for k in p) + ")")
    yield "call-count", source.replace(first, bindings("r", MIX[:-1]))
    yield "return-count", source.replace(ret, "ret(r0,r1,r2,r3,r4)")


def trial(root):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean reference environment")
    sys.path.insert(0, str(root.resolve()))
    from hepta.hia_agent_assembly import assemble_program, render_assembly, HIAAssemblyRejected
    from hepta.hia_agent_buffers import reference_observation
    from hepta.hia_opcodes import SCALARS as admitted, WIDTHS
    from hepta.hia_program_runtime import execute_program

    need(set(SCALARS) == admitted and WIDTH == WIDTHS, "scalar model drift")
    core_ids, ledger, suite = set(), sha256(), Counter()
    rejected, orders = Counter(), set()
    for label, types, order, vectors in cases():
        source = generate(types, order)
        checked = assemble_program(source)
        v1 = render_assembly(checked.as_dict())
        need(v1.startswith("hia-asm.v1 ") and
             assemble_program(v1).canonical_bytes == checked.canonical_bytes, "roundtrip")
        core_id = digest(checked.canonical_bytes)
        core_ids.add(core_id)
        suite[label] += 1
        ledger.update(bytes.fromhex(core_id))
        for x in vectors:
            predicted = reordered(values(types, x), order)
            got = execute_program(checked.canonical_bytes, "permute", [x])
            need(got["status"] == "returned" and tuple(got["values"]) == predicted
                 and tuple(map(type, got["values"])) == tuple(map(type, predicted)), (label, types, order, x))
            wanted = expected(types, order, x)
            case = {"function": "main", "arguments": [
                {"bytes_hex": x.to_bytes(8, "little").hex()},
                {"byte_length": len(wanted), "fill_byte": 165},
                {"byte_length": 8, "fill_byte": 90}]}
            record = reference_observation(checked.canonical_bytes, case, (("main", 128),),
                                           steps=4096, heap=65536)
            need(record["status"] == "returned" and record["values"] == [len(wanted)]
                 and record["buffers"][1]["sha256"] == digest(wanted)
                 and record["buffers"][2]["sha256"] == digest(b"Z"*8),
                 (label, types, order, x, record))
            if label == "order" and x == 0:
                orders.add(record["buffers"][1]["sha256"])
            suite["vectors"] += 1
            if len(types) == 6:
                suite["six_vectors"] += 1
            ledger.update(x.to_bytes(8, "little") + wanted)
    need(len(orders) == 720, "permutation distinction lost")
    for label, source in negatives():
        try:
            assemble_program(source)
        except HIAAssemblyRejected as e:
            need(e.phase == "core_verification", str(e))
            rejected[f"{label}/{e.code}"] += 1
        else:
            raise ValueError(f"unexpected acceptance: {label}")
    return {"schema": "hepta.six.cases.v1", "scope": "hosted v9 parser, renderer and Python Core VM",
            "distinct_core": len(core_ids), "distinct_order_outputs_at_zero": len(orders),
            "counts": suite, "rejected": rejected, "distinct_type_pair_positions": 15*12*12,
            "ordered_core_inputs_outputs_sha256": ledger.hexdigest(),
            "note": "Arity 7 is a positive Core case outside the six-result backend profile."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, default=Path.cwd())
    parser.add_argument("--sample", action="store_true", help="emit a v2 mixed-type HIA module")
    args = parser.parse_args()
    if args.sample:
        sys.stdout.buffer.write(generate())
    else:
        print(json.dumps(trial(args.hepta), sort_keys=True, indent=2))
