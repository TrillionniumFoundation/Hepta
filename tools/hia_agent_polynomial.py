"""Optional Agent-side interprocedural proposals and independent Core checks.

Use python -m tools.hia_agent_polynomial SOURCE --output DIR [--candidate CORE].
Only the selected primitive public entry is observable. A certificate is about
returns with sufficient resources, never an authorization to run machine code.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from hepta.hia_program import verify_program

ADD, SUB, MUL = "int.add.wrap", "int.sub.wrap", "int.mul.wrap"
WIDTHS = {"u8": 8, "u32": 32, "u64": 64}
STEPS = 65536


@dataclass
class Scope:
    module: str
    symbol: str
    dtype: str
    bodies: dict

    @property
    def public(self):
        return self.bodies[self.symbol]

    @property
    def signature(self):
        return self.module, self.symbol, self.dtype, len(self.public["params"])

    @property
    def modulus(self):
        return 1 << WIDTHS[self.dtype]


def scope(checked):
    d = checked.as_dict()
    if (checked.structured_bytes is not None or d["schema"] != "hepta.hia.program.v8"
            or len(d.get("exports", [])) != 1 or len(d["functions"]) > 128):
        raise ValueError("one explicit primitive v8 export required")
    entry, = d["exports"]
    functions = {f["name"]: f for f in d["functions"]}
    kind, = functions[entry]["returns"]
    if kind not in WIDTHS or not 1 <= len(functions[entry]["params"]) <= 6:
        raise ValueError("one unsigned scalar width, one to six public arguments required")
    for f in functions.values():
        block, = f["blocks"]
        if (f["effects"] or f.get("return_loans") or f["returns"] != [kind]
                or f["params"] != block["params"] or block["term"]["op"] != "ret"
                or any(p["type"] != kind for p in f["params"])):
            raise ValueError("requires pure single-block functions of one width")
        for op in block["ops"]:
            if (op["op"] not in (ADD, SUB, MUL, "const", "call")
                    or len(op["out"]) != 1 or op["out"][0]["type"] != kind):
                raise ValueError("outside unsigned modular polynomial domain")
    return Scope(d["module"], entry, kind, functions)


def propose(original):
    """A deterministic suggestion. A supplied Agent candidate bypasses this function."""
    s = scope(original)
    root = deepcopy(s.public)
    block, = root["blocks"]
    inputs = [p["name"] for p in root["params"]]
    steps = STEPS
    table, literals, operations, active = {}, {}, [], set()
    taken = set(inputs)

    def make(op, args=(), value=None):
        if op in (ADD, MUL):
            args = tuple(sorted(args, key=lambda a: (a in literals, a)))
        if op != "const":
            a, b = args
            x, y = literals.get(a), literals.get(b)
            if x is not None and y is not None:
                v = {ADD: x+y, SUB: x-y, MUL: x*y}[op] % s.modulus
                return make("const", value=v)
            if (op in (ADD, SUB) and y == 0) or (op == MUL and y == 1):
                return a
            if (op == SUB and a == b) or (op == MUL and y == 0):
                return make("const", value=0)
        key = op, args, value
        if key not in table:
            index = len(operations)
            name = f"w{index}"
            while name in taken:
                index += 1
                name = f"w{index}"
            taken.add(name)
            table[key] = name
            if op == "const":
                literals[name] = value
            operations.append({"op": op, "args": list(args), "out": [{"name": name, "type": s.dtype}],
                               "attrs": {} if value is None else {"value": value}})
        return table[key]

    def expand(name, actuals):
        nonlocal steps
        if name in active:
            raise ValueError("recursive candidate")
        active.add(name)
        f = s.bodies[name]
        frame = {p["name"]: v for p, v in zip(f["params"], actuals, strict=True)}
        body, = f["blocks"]
        steps -= 1 + len(body["ops"])
        if steps < 0:
            raise ValueError("expansion limit exceeded")
        for item in body["ops"]:
            args = tuple(frame[x] for x in item["args"])
            if item["op"] == "call":
                result = expand(item["attrs"]["function"], args)
            else:
                result = make(item["op"], args, item["attrs"].get("value"))
            frame[item["out"][0]["name"]] = result
        active.remove(name)
        return frame[body["term"]["values"][0]]

    result = expand(s.symbol, inputs)
    needed = {result}
    retained = []
    for op in reversed(operations):
        if op["out"][0]["name"] in needed:
            retained.append(op)
            needed.update(op["args"])
    block["ops"] = retained[::-1]
    block["term"]["values"] = [result]
    d = original.as_dict()
    d["functions"] = [root]
    return verify_program(d)


def polynomial(s):
    """Re-evaluate every application as a sparse polynomial, independent of propose.

    Monomials are sorted tuples of parameter positions. Addition/subtraction
    combine coefficients modulo 2^w. Multiplication concatenates and sorts
    the positions and distributes summands. Equality is sufficient but not
    necessary over this finite ring. Refuse excessive work and recursion.
    """
    modulus, terms_left, steps = s.modulus, 262144, STEPS

    def combine(op, left, right):
        nonlocal terms_left
        terms_left -= len(left)*len(right) if op == MUL else len(left)+len(right)
        if terms_left < 0:
            raise ValueError("polynomial work limit")
        acc = {}
        def insert(key, value):
            if len(key) > 64:
                raise ValueError("degree limit")
            c = (acc.get(key, 0) + value) % modulus
            if c:
                acc[key] = c
            else:
                acc.pop(key, None)
            if len(acc) > 2048:
                raise ValueError("term limit")
        if op == MUL:
            for a, x in left.items():
                for b, y in right.items():
                    insert(tuple(sorted(a+b)), x*y)
        else:
            for key, x in left.items():
                insert(key, x)
            for key, y in right.items():
                insert(key, y if op == ADD else -y)
        return acc

    def visit(fn, arguments, path):
        nonlocal steps
        if fn in path:
            raise ValueError("recursive input")
        block = s.bodies[fn]["blocks"][0]
        state = {p["name"]: value for p, value in zip(block["params"], arguments, strict=True)}
        steps -= len(block["ops"])+1
        if steps < 0:
            raise ValueError("evaluation limit")
        for stmt in block["ops"]:
            opcode = stmt["op"]
            args = [state[x] for x in stmt["args"]]
            if opcode == "const":
                value = stmt["attrs"]["value"]
                v = {(): value} if value else {}
            elif opcode == "call":
                v = visit(stmt["attrs"]["function"], args, path+(fn,))
            else:
                v = combine(opcode, *args)
            state[stmt["out"][0]["name"]] = v
        return state[block["term"]["values"][0]]

    poly = visit(s.symbol, [{(i,): 1} for i in range(len(s.public["params"]))], ())
    return [[list(key), value] for key, value in sorted(poly.items())], STEPS-steps


def compare(source, candidate):
    a, b = (verify_program(c.canonical_bytes) for c in (source, candidate))
    original, proposed = scope(a), scope(b)
    if original.signature != proposed.signature:
        raise ValueError("public contract differs")
    left, steps_a = polynomial(original)
    right, steps_b = polynomial(proposed)
    if left != right:
        raise ValueError("polynomial equality not established")
    return {"schema": "hepta.hia.experimental.polynomial.v1", "source": a.sha256,
            "candidate": b.sha256, "checker": sha256(Path(__file__).read_bytes()).hexdigest(),
            "signature": list(original.signature), "coefficients": left,
            "modulus": original.modulus, "expanded_units": [steps_a, steps_b],
            "scope": "public Core result for all typed inputs given sufficient call and evaluation resources",
            "machine_refinement_proved": False, "adoption_authorized": False}


def main():
    from hepta.cli import _admit_cli_input
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--candidate", type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    def read(path):
        with path.open("rb") as f:
            data = f.read((8 << 20)+1)
        if len(data) > 8 << 20:
            raise ValueError("input exceeds 8 MiB")
        return _admit_cli_input(data)
    original = read(args.source)
    candidate = read(args.candidate) if args.candidate else propose(original)
    receipt = compare(original, candidate)
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError(args.output)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp)/"result"
        stage.mkdir()
        (stage/"candidate.json").write_bytes(candidate.canonical_bytes)
        (stage/"comparison.json").write_text(json.dumps(receipt, indent=2)+"\n")
        stage.rename(args.output)
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
