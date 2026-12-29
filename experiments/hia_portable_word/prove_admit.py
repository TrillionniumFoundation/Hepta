# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read-only proof and translation check for the pinned HIA admission experiment."""
import argparse
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import sys
from types import ModuleType, SimpleNamespace

import z3 as z


HERE = Path(__file__).resolve().parent
NAMES = "ffb3aaec6ba5c779e406bda7a647d288fbdf2a64c54d0260be4998da1ec78c3a"
LOCK = "263760d62c45bbbc50e6c5119413cbbba1923f7f0f1dbd56d2f51f7179cb88d5"
ORIGINAL = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
ADMIT = "97641987772ad2e017e3a815afb29912b081940d0795b2f0a0b851ee1c483acb"
CHECKED = "bf9a36263df5f69a0dd2e392af052fdae1ba328e455e56c0e1e5166f3dc58771"
ELF = {
    "admit": "356262b5fb0a34e369771350aee1681987035871c30fbab52653a046abd0db4d",
    "k3": "f7297cd68687f432b5a62e339fa725084631c5735e7e88d50882cb7417b76d43",
    "gray": "32a9e17dec568800da5c20b42ccd899700e2a8ee621a34d110fe018c0f279c7a",
    "pack": "890ef33ed73f475d7296b5db456f64dbce16624e8f6900bfeac0fa6bf5531da7",
    "unpack": "9ae57926e3f599c3ead058c52041ebc81466318e618324683ca217d1a4d3147b",
    "alternate": "c32b9433a82bf5cc578accd2a62312e2946285fac048a646a19d1a5d045624ac",
}
READBACK = {"admit": "audit/accepted-gate", "k3": "audit/arm-regated",
            "gray": "audit/returned-gray", "pack": "audit/returned-pack",
            "unpack": "audit/returned-unpack", "alternate": "audit/returned-alternate"}
ALTERNATE = dict(file="alternate.hepta",
    source="043edbb106e068698ae4f05733053a20934923dd0acda840f8f5a7543ec24902",
    symbolic="f974acef84c5a22d157e960cace4ad4b10c00709886e459ac720fcf3b79988c0",
    canonical="4f47d9b75fba4d5341bf1e4964a468b1f8b9cc947467142eb074e22624f609a7",
    x64="39667e3233bd2eb277c0dae48d2ecdfcd6341c6e15c2952b689c7ac559a2b506")
FILES = {
    "observer": ("hia_a64_cold", "a978d41742954303d82b327bf9cee8b49a3866b858362ca08e23b5c34c87de43"),
    "layout": ("hia_a64_cold", "595278255d1cb51109bd41145e6e7762c6e085bdd3be14732838ad5c828a943d"),
    "cli": ("hia_a64_cli", "8aa0a881d6e2d5d89d991e84dd8a48891a4843a8a9adfd98c7e0c14a680ed86a"),
    "encoding": ("hia_a64_native", "95be9d22ab60c1c274bf743d9e58289291265799a19e20430c0be0d579023588"),
}
CAST = '''            elif name == "int.cast":
                need(attrs in ({"mode": "wrap"}, {"mode": "checked"}), "cast mode")
                if attrs["mode"] == "checked" and BITS[ty] < 64:
                    need(ty in ("u8", "u32"), "unsigned narrowing")
                    emit(0xd340fd2a | (BITS[ty] << 16))
                    compare_imm(10, 0)
                    guard("e")'''


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def read(root, name, pin):
    path = root / name
    need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root), name)
    raw = path.read_bytes()
    need(digest(raw) == pin, name + " digest")
    return raw


def number(name):
    need(re.fullmatch(r"v(0|[1-9][0-9]{0,3})", name) and int(name[1:]) < 2240, "slot")
    return int(name[1:])


def references(root):
    read(root, "hepta/hia_machine_aarch64_direct.py",
         "3dc939414a1c69e5db69a818123e89389b4b3d51eb739443f05fd25f8c52ecf0")
    # Load only these four pinned comparison modules. Do not launch an image.
    def compare_module(name):
        directory, pin = FILES[name]
        path = f"experiments/{directory}/{name}.py"
        code = read(root, path, pin)
        if name == "encoding":
            old = b'            elif name == "int.cast":\n                pass'
            need(code.count(old) == 1, "cast context")
            code = code.replace(old, CAST.encode("ascii"))
            need(digest(code) == "14a094083f3e941d1d652a6b9944f56a7becb6c3a74e298e09672a8dd6c6e425",
                 "checked encoder identity")
        module = ModuleType("comparison_" + name)
        exec(compile(code, path, "exec"), module.__dict__)
        return module

    imports = ("packet", "wide", "observer", "layout", "plan", "cold", "compose")
    need(all(k not in sys.modules for k in imports), "clean imports")
    try:
        helpers = SimpleNamespace(need=need, pin=digest, r=None, number=number)
        sys.modules["packet"] = sys.modules["wide"] = sys.modules["plan"] = helpers
        sys.modules["compose"] = sys.modules["cold"] = SimpleNamespace()
        sys.modules["observer"] = compare_module("observer")
        sys.modules["layout"] = compare_module("layout")
        return compare_module("cli").standalone, compare_module("encoding").reference
    finally:
        for key in imports:
            sys.modules.pop(key, None)


def prove_gate(before, after):
    # Inspect the actual verified source change. Treat the original
    # compiler result length as symbolic at its final read (v561).
    doc = copy.deepcopy(before)
    need(doc["module"] == "selfhost" and after["module"] == "selfhost_exec", "profile")
    doc["module"] = after["module"]
    old = doc["functions"][0]["blocks"]
    new = after["functions"][0]["blocks"]
    need(old[-1]["id"] == "b65" and [b["id"] for b in new[-4:]] == ["b65","b66","b67","b68"]
         and old[-1]["ops"][:2] == new[-4]["ops"][:2] and
         old[-1]["params"] == new[-4]["params"], "same final read")
    old[-1:] = new[-4:]
    need(doc == after, "no changes on other paths")
    blocks = {b["id"]: b for b in new}
    n, cap, q, i, j = z.Ints("n cap compiled index witness")
    source = z.Array("input", z.IntSort(), z.BitVecSort(8))
    dest = z.Array("output", z.IntSort(), z.BitVecSort(8))
    domain = z.And(n >= 0, n <= 2**20, cap >= 0, cap <= 2**20, q >= 0, q < 2**64)
    results = {}

    def check(name, claim, answer="unsat"):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(domain, claim)
        result = str(solver.check())
        need(result == answer, name + " " + result)
        results[name] = result

    def execute(block, state, skip=0):
        env = dict(state)
        faults = []
        for ins in blocks[block]["ops"][skip:]:
            op = ins["op"]
            args = [env[a] for a in ins["args"]]
            if op == "buffer.store":
                buf, at, byte = args
                need(buf.eq(dest) and not ins["out"], "only destination written")
                faults.append(z.Or(at < 0, at >= cap))
                env[ins["args"][0]] = z.Store(buf, at, byte)
                continue
            result, = ins["out"]
            if op == "buffer.len":
                a, = args
                need(a.eq(source) or a.eq(dest), "known buffer")
                v = n if a.eq(source) else cap
            elif op == "buffer.load":
                buf, at = args
                need(buf.eq(source), "only input read")
                faults.append(z.Or(at < 0, at >= n))
                v = z.Select(buf, at)
            elif op == "const":
                v = z.IntVal(ins["attrs"]["value"])
            elif op == "int.cast":
                need(ins["attrs"] == {"mode":"wrap"}, "unsigned cast")
                v = args[0] % (2 ** {"u64":64, "usize":64, "u32":32}[result["type"]])
            else:
                x, y = args
                operations = {"compare.gt": lambda: x > y, "compare.le": lambda: x <= y,
                              "compare.lt": lambda: x < y, "bool.and": lambda: z.And(x, y),
                              "int.add.wrap": lambda: (x+y) % 2**64}
                v = operations[op]()
            env[result["name"]] = v
        return env, z.Or(*faults)

    def transfer(edge, target, env):
        need(edge["target"] == target, target)
        return {p["name"]: env[a] for p, a in zip(blocks[target]["params"], edge["args"], strict=True)}

    ok = z.And(q > 0, q <= cap, n <= cap)
    a, fault = execute("b65", dict(v553=source, v554=dest, v555="scratch", v561=q), 2)
    cond = blocks["b65"]["term"]
    check("gate", z.Or(fault, a[cond["cond"]] != ok))
    initial = transfer(cond["then"], "b66", a)
    need(initial["v572"].eq(source) and initial["v573"].eq(dest), "same input/output")
    check("start", z.And(ok, z.Or(initial["v574"] != n, initial["v575"] != 0)))
    rejected = transfer(cond["else"], "b56", a)
    failure, faults = execute("b56", rejected)
    code, = blocks["b56"]["term"]["values"]
    check("refusal", z.And(z.Not(ok), z.Or(faults, failure[code] != 0xfffffffe)))

    inv = z.And(ok, i >= 0, i <= n, z.Implies(z.And(j >= 0, j < i), dest[j] == source[j]))
    s, faults = execute("b66", dict(v572=source, v573=dest, v574=n, v575=i))
    test = blocks["b66"]["term"]
    more = s[test["cond"]]
    check("loop", z.And(inv, z.Or(faults, more != (i < n))))
    frame = transfer(test["then"], "b67", s)
    updated, faults = execute("b67", frame)
    step = transfer(blocks["b67"]["term"], "b66", updated)
    need(step["v572"].eq(source), "input stable")
    next_i = step["v575"]
    check("step", z.And(inv, more, z.Or(faults, next_i != i+1, next_i > n, step["v574"] != n)))
    check("prefix", z.And(inv, more, j >= 0, j < next_i, step["v573"][j] != source[j]))
    check("lost_write", z.And(inv, more, j == i, dest[j] != source[j]), "sat")
    final, faults = execute("b68", transfer(test["else"], "b68", s))
    length, = blocks["b68"]["term"]["values"]
    check("return", z.And(inv, z.Not(more), z.Or(faults, final[length] != n,
          z.And(j >= 0, j < n, dest[j] != source[j]))))
    return results


def prove_red(core, expected_weight):
    """Read the actual single-block color arithmetic in f2."""
    fn = core["functions"][2]
    block, = fn["blocks"]
    r, g, b = z.Ints("r g b")
    domain = z.And(*[z.And(x >= 0, x <= 255) for x in (r, g, b)])
    env = {p["name"]: v for p, v in zip(fn["params"], [r, g, b], strict=True)}
    faults = []
    for op in block["ops"]:
        name = op["op"]
        result, = op["out"]
        limit = {"u8":256, "u32":2**32}[result["type"]]
        args = [env[k] for k in op["args"]]
        if name == "const":
            value = z.IntVal(op["attrs"]["value"])
        elif name == "int.cast":
            value, = args
            if limit == 256:
                need(op["attrs"] == {"mode":"checked"}, "checked result")
        elif name == "int.add.wrap":
            value = args[0] + args[1]
        elif name == "int.mul.wrap":
            value = args[0] * args[1]
        else:
            need(name == "int.div.checked", "color operation")
            faults.append(args[1] == 0)
            value = args[0] / args[1]
        # Prove that *no* intermediate wraps. This keeps later terms
        # in exact integer arithmetic even for the wrapping operations.
        faults += [value < 0, value >= limit]
        env[result["name"]] = value
    key, = block["term"]["values"]
    value = env[key]
    expected = (expected_weight*r + 150*g + 29*b + 128) / 256
    q = z.Solver()
    q.set(timeout=10000)
    q.add(domain, z.Or(value != expected, *faults))
    need(q.check() == z.unsat, "color identity and domain")
    return value, (r, g, b)


def run(root, work):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, render_assembly

    standalone, reference = references(root)
    read(root, "tools/hia_selfhost_names.py", NAMES)
    names = SimpleNamespace(**runpy.run_path(str(root / "tools/hia_selfhost_names.py")))
    locks = json.loads(read(HERE, "symbols_expected.json", LOCK))
    locks["alternate"] = ALTERNATE
    stream = read(work, "receipts.txt", "1231364bd208c4f9afe1cfa24a2dc2b37cfb6f1b67b1ae30c31d10b33a9df143")
    need(len(stream.splitlines()) == 104, "invocations")
    manifest = read(work, "products.sha256", "d83bc10c2e791fabb5860e42fdea450d96b81039c7bf92321b7e9b5db98b21ad")
    products = {}
    for line in manifest.decode("ascii").splitlines():
        pin, path = line.split("  ", 1)
        need(path not in products, "unique path")
        products[path] = read(work, path, pin)

    def product(path, pin):
        raw = products[path]
        need(digest(raw) == pin, path)
        return raw

    prior = assemble_program(product("input/selfhost.hepta", ORIGINAL)).as_dict()
    units = {"admit": assemble_program(product("accepted/gate", ADMIT)),
             "k3": assemble_program(product("accepted/compiler", CHECKED))}
    gate = prove_gate(prior, units["admit"].as_dict())
    named = {}
    for key in ("gray", "pack", "unpack", "alternate"):
        row = locks[key]
        src = product("input/"+row["file"], row["source"])
        compact = product("accepted/"+key+".named", row["symbolic"])
        numbered = product("accepted/"+key+".checked", row["canonical"])
        need(compact == products[f"build/{key}.raw"] and numbered == products[f"build/{key}.v1"],
             "input and output identity")
        initial = assemble_program(src)
        need(initial.sha256 == assemble_program(compact).sha256, "author Core")
        doc = initial.as_dict()
        names._rename_function_document(doc, {fn["name"]: "f"+str(i)
                                               for i, fn in enumerate(doc["functions"])})
        names._rename_block_document(doc, ["b"+str(i) for i in range(256)])
        names._rename_value_document(doc, ["v"+str(i) for i in range(2240)])
        need(render_assembly(doc).encode("ascii") == numbered, "reconstructed source")
        units[key] = assemble_program(numbered)
        need(units[key].as_dict() == doc, "all fields")
        native = product("x64/"+key, row["x64"])
        need(native == products["x64/"+key+".renamed"], "x86-64 agreement")
        named[key] = initial.sha256

    results = {}
    for role, unit in units.items():
        # Read the independently verified Core. The comparison does not
        # consume a machine-code listing, object, SSA packet or relocation.
        text = reference(SimpleNamespace(doc=unit.as_dict()))
        expected = standalone(text)
        actual = product("arm/"+role, ELF[role])
        need(expected == actual, role + " complete ELF")
        read(work, READBACK[role]+".pre", digest(text))
        read(work, READBACK[role]+".post", digest(text))
        results[role] = dict(core=unit.sha256, text_bytes=len(text), text=digest(text),
                             image_bytes=len(actual), image=digest(actual))
    red, args = prove_red(units["gray"].as_dict(), 77)
    alternate, _ = prove_red(units["alternate"].as_dict(), 76)
    witness = z.Solver()
    witness.add(args[0] == 255, args[1] == args[2], args[1] == 0, red != alternate)
    need(witness.check() == z.sat, "alternate differs")
    values = [witness.model().eval(v).as_long() for v in (red, alternate)]
    need(values == [77, 76] and products["returned/original"]+products["returned/alternate"]
         == bytes(values), "red samples")
    return dict(schema="hia.admit_proof.v1", z3=z.get_version_string(), gate=gate,
                images=results, named_core=named, applications=4, observations=104,
                red_domain_disagreements=["unsat","unsat"], red_witness=values,
                products_checked=len(products), new_image_executions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--admitted", required=True, type=Path)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         z.get_version_string() == "4.15.4" and
         not any(k.startswith("HEPTA_") for k in os.environ), "clean Python -IB")
    report = run(args.hepta.resolve(strict=True), args.admitted.resolve(strict=True))
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
