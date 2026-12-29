# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independently check a declared pure Core edit and its returned expression."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
LIMIT = 1 << 20
WORDS = {"u8": 8, "u32": 32, "u64": 64, "usize": 64}
OPS = {"int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.and", "bit.or", "bit.xor"}
MODES = ("schedule", "prune", "schedule_prune")
RESERVED = {"abort", "calloc", "malloc", "free", "memcpy", "memmove", "memset"}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "repeated key")
    return dict(pairs)


def read(raw, limit=LIMIT):
    require(type(raw) is bytes and 0 < len(raw) <= limit, "document size")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def fields(record, keys):
    require(type(record) is dict and set(record) == set(keys.split()), "unexpected fields")


def many(values, lo=1, hi=1):
    require(type(values) is list and lo <= len(values) <= hi, "arity")
    return values


def name(key):
    require(type(key) is str and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,127}", key)
            and not key.startswith("__hia_"), "name")
    return key


@dataclass(frozen=True)
class Graph:
    module: str
    export: str
    entry: str
    parameters: tuple
    word: str
    rows: tuple
    result: str

    def interface(self):
        return self.module, self.export, self.entry, self.parameters, self.word, self.result


def graph(raw):
    obj = read(raw)
    fields(obj, "schema module exports functions")
    require(obj["schema"] == "hepta.hia.program.v8", "version")
    fn, = many(obj["functions"])
    fields(fn, "name params returns effects entry blocks")
    export = name(fn["name"])
    require(obj["exports"] == [export] and export not in RESERVED, "export")
    require(fn["effects"] == [], "effects")
    word, = many(fn["returns"])
    require(type(word) is str and word in WORDS, "word")
    block, = many(fn["blocks"])
    fields(block, "id params ops term")
    require(fn["entry"] == block["id"] and fn["params"] == block["params"], "block signature")
    defined = set()

    def introduce(binding):
        fields(binding, "name type")
        key = name(binding["name"])
        require(binding["type"] == word and key not in defined, "SSA definition")
        defined.add(key)
        return key

    params = tuple(introduce(p) for p in many(fn["params"], 1, 6))
    rows = []
    for op in many(block["ops"], 0, 8192):
        fields(op, "op args attrs out")
        kind = op["op"]
        require(type(kind) is str and kind in OPS and op["attrs"] == {}, "total scalar operation")
        x, y = map(name, many(op["args"], 2, 2))
        require(x in defined and y in defined, "operand before definition")
        out, = many(op["out"])
        rows.append((introduce(out), kind, x, y))
    term = block["term"]
    fields(term, "op values")
    result, = many(term["values"])
    require(term["op"] == "ret" and name(result) in defined, "result")
    return Graph(name(obj["module"]), export, name(fn["entry"]), params, word, tuple(rows), result)


def live(g):
    # Peel unused sinks to a fixed point. Count repeated operands twice.
    edges = {out: (a, b) for out, _, a, b in g.rows}
    uses = Counter(key for pair in edges.values() for key in pair)
    uses[g.result] += 1
    pending = [key for key in edges if uses[key] == 0]
    while pending:
        for key in edges.pop(pending.pop()):
            uses[key] -= 1
            if key in edges and uses[key] == 0:
                pending.append(key)
    return set(edges)


def expression(g, table):
    # Intern exact terms with ordered arguments. Leaves are positional.
    slots = {p: -k-1 for k, p in enumerate(g.parameters)}
    for out, op, a, b in g.rows:
        term = (g.word, op, slots[a], slots[b])
        slots[out] = table.setdefault(term, len(table))
    return slots[g.result]


def check(before, after, mode, order=None):
    require(mode in MODES, "mode")
    a, b = graph(before), graph(after)
    n = len(a.rows)
    require(n > 0 and a.interface() == b.interface(), "interface or empty input")
    if mode == "prune":
        require(order is None, "unsolicited order")
        ids = list(range(n))
    else:
        ids = order
        require(type(ids) is list and len(ids) == n and all(type(i) is int and 0 <= i < n for i in ids)
                and len(set(ids)) == n, "permutation")
    rank = {a.rows[i][0]: j for j, i in enumerate(ids)}
    for out, _, x, y in a.rows:
        require(max(rank.get(x, -1), rank.get(y, -1)) < rank[out], "dependency")
    survivors = live(a) if mode != "schedule" else set(rank)
    kept = [i for i in ids if a.rows[i][0] in survivors]
    require(tuple(a.rows[i] for i in kept) == b.rows, "undeclared edit")
    terms = {}
    left = expression(a, terms)
    require(left == expression(b, terms), "returned expression")
    return dict(schema="hepta.hia.scalar-equivalence.v1", mode=mode, word=a.word,
                source=digest(before), target=digest(after), order=digest(wire(ids)),
                retained=digest(wire(kept)), before=n, after=len(kept), distinct_terms=len(terms),
                arguments=len(a.parameters), input_bits=len(a.parameters)*WORDS[a.word],
                checked_observation="returned_word_with_sufficient_resources")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--order", type=Path)
    extra = parser.add_mutually_exclusive_group()
    extra.add_argument("--z3", action="store_true")
    extra.add_argument("--smt2", action="store_true")
    args = parser.parse_args()
    require((args.mode == "prune") == (args.order is None), "order option")
    ids = read(args.order.read_bytes(), 65536) if args.order else None
    src, dst = args.before.read_bytes(), args.after.read_bytes()
    proof = check(src, dst, args.mode, ids)
    if args.smt2 or args.z3:
        sys.path.insert(0, str(HERE))
        from scalar_smt import miter, solve
        text = miter(graph(src), graph(dst))
        if args.smt2:
            sys.stdout.buffer.write(text)
            return
        answer = solve(text)
        require(answer == "unsat", "counterexample not excluded")
        proof.update(smt2=digest(text), counterexample=answer)
    print(wire(proof).decode("ascii"))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RecursionError, ImportError) as exc:
        raise SystemExit(f"scalar proof declined: {exc}")
