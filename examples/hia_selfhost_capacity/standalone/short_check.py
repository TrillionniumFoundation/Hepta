# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare the retained m0 slice, both hosted Core trees and the numbered awk block file."""
import argparse
from collections import Counter
from copy import deepcopy
from graphlib import TopologicalSorter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
PINS = {
    "early.hepta": "f79d7ccc814ed63c2576645e6bd486ae7edf4a65550df65a79f70ba9bde6fcf8",
    "lower.awk": "ecd181601ae90e4338e1ebfdd83bba68fe274eee7e750db06217a5448e587f3e",
    "machine.awk": "8767ee9e9b4eeaa8c4b4c0821d23ef052dd0e6a85a5c160d70be19ed7ddfbdda",
    "machine16.awk": "318cb259dccdebb7584fee67383ad531e7c72591d3f4609f2d39d04390846a23",
}
ORIGIN = "26e54915b4be821b28b19ee23986969b101ed7701ca1c1f4ec27787dadae7125"
FUNCTIONS = {"m0": "f0", **{f"modulem0_f{i}": f"f{i}" for i in range(1, 126)}}
LOCAL = {"input_hi": "v2239", "output_hi": "v2238"}
B = 2**32
OPS = {"compare.eq": "==", "compare.ne": "!=", "compare.lt": "<", "compare.gt": ">",
       "compare.le": "<=", "compare.ge": ">="}
WIDTH = {"u8": 8, "u32": 32, "u64": 64, "usize": 64}


def need(test, why):
    if not test:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def tree_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def alpha(old, new):
    mapped = deepcopy(old)
    originals = mapped["functions"]
    need([f["name"] for f in originals] == list(FUNCTIONS), "original function order")
    need(len(set(FUNCTIONS.values())) == len(FUNCTIONS), "non-injective function names")
    changed = Counter()
    for fn in originals:
        fn["name"] = FUNCTIONS[fn["name"]]
        changed["declarations"] += 1
        locals_map = LOCAL if fn["name"] == "f107" else {}
        defs = {p["name"] for b in fn["blocks"] for p in b["params"]}
        defs.update(p["name"] for b in fn["blocks"] for op in b["ops"] for p in op["out"])
        need(set(locals_map) <= defs and not defs.intersection(locals_map.values()), "local capture")
        for block in fn["blocks"]:
            for ins in block["ops"]:
                if ins["op"] == "call":
                    attrs = ins["attrs"]
                    attrs["function"] = FUNCTIONS[attrs["function"]]
                    changed["call_targets"] += 1
                for p in ins["out"]:
                    name = p["name"]
                    if name in locals_map:
                        need(ins["op"] == "const" and p["type"] == "u64", "renamed constant")
                        p["name"] = locals_map[name]
                        changed["constant_definitions"] += 1
                for i, name in enumerate(ins["args"]):
                    if name in locals_map:
                        ins["args"][i] = locals_map[name]
                        changed["constant_uses"] += 1
    # The only changes allowed are these four classes of references. This also
    # compares field names, types, order of arrays, attributes and terminators.
    need(tree_bytes(mapped) == tree_bytes(new), "Core is not alpha-equivalent")
    need(changed["constant_definitions"] == changed["constant_uses"] == 2, "constant counts")
    return changed


def number(name, prefix, limit):
    need(re.fullmatch(prefix+r"(0|[1-9][0-9]*)", name), ("name", name))
    value = int(name[1:])
    need(value < limit, (name, limit))
    return value


def reference(fn, name):
    k = f"{fn}_{number(name,'v',2240)}"
    return "v"+k, "z"+k


def assign(pair, low, high="0"):
    return [f"{pair[0]} = {low}", f"{pair[1]} = {high}"]


def operation(fn, ins, types, functions):
    op, args, out, attrs = (ins[k] for k in ("op", "args", "out", "attrs"))
    signature = tuple(types[a] for a in args)
    outputs = tuple(p["type"] for p in out)
    data = [reference(fn, a) for a in args]
    if op in ("buffer.store", "buffer.store.u64.le", "buffer.fill_range"):
        primitive, shape = {
            "buffer.store": ("writebyte", ("mutbuf", "usize", "u8")),
            "buffer.store.u64.le": ("writeword", ("mutbuf", "usize", "u64")),
            "buffer.fill_range": ("fillbytes", ("mutbuf", "usize", "usize", "u8")),
        }[op]
        need(not outputs and not attrs and signature == shape, op)
        values = [data[0][0], *data[1]]
        for x, typ in zip(data[2:], shape[2:], strict=True):
            values.extend(x if typ != "u8" else x[:1])
        return [primitive+"("+",".join(values)+")"]
    need(len(outputs) == 1, (op, outputs))
    ty = outputs[0]
    dst = reference(fn, out[0]["name"])
    if op == "const":
        n = attrs["value"]
        need(not args and set(attrs) == {"value"} and type(n) is int and 0 <= n < 2**WIDTH[ty], ins)
        return assign(dst, str(n % B), str(n // B))
    if op == "call":
        target = number(attrs["function"], "f", 192)
        callee = functions[target]
        need(set(attrs) == {"function"} and tuple(callee["returns"]) == outputs, op)
        need(tuple(p["type"] for p in callee["params"]) == signature, op)
        rows = [f"if (active{target}) stop()"]
        for p, pair in zip(callee["params"], data, strict=True):
            rows.extend(assign(reference(target, p["name"]), *pair))
        return rows + [f"F{target}()"] + assign(dst, "lo", "hi")
    a, b = data[0]
    if op == "int.cast":
        need(attrs == {"mode": "wrap"} and len(args) == 1 and signature[0] in WIDTH, op)
        return assign(dst, a+"%256" if ty == "u8" else a, b if WIDTH[ty] == 64 else "0")
    need(not attrs, op)
    if op == "buffer.len":
        need(signature in (("readbuf",), ("mutbuf",)) and ty == "usize", op)
        return assign(dst, "extent["+a+"]")
    c, d = data[1]
    if op in ("buffer.load", "buffer.load.u64.le"):
        need(signature[0] in ("readbuf", "mutbuf") and signature[1:] == ("usize",), op)
        if op == "buffer.load":
            need(ty == "u8", op)
            return assign(dst, f"readbyte({a},{c},{d})")
        need(ty == "u64", op)
        return [f"readword({a},{c},{d})"] + assign(dst, "lo", "hi")
    if op == "select":
        need(signature == ("bool", "u64", "u64") and ty == "u64", op)
        e, f = data[2]
        return assign(dst, f"{a} ? {c} : {e}", f"{a} ? {d} : {f}")
    if op in ("bool.and", "bool.or"):
        need(signature == ("bool", "bool") and ty == "bool", op)
        return assign(dst, a+(" && " if op == "bool.and" else " || ")+c)
    if op in OPS:
        cmp = OPS[op]
        eq = cmp in ("==", "!=")
        need(ty == "bool" and (signature == ("u64", "u64") or eq and signature == ("bool", "bool")), op)
        if eq:
            return assign(dst, b+cmp+d+(" && " if cmp == "==" else " || ")+a+cmp+c)
        return assign(dst, f"{b} == {d} ? {a}{cmp}{c} : {b}{cmp}{d}")
    need(signature == ("u64", "u64") and ty == "u64", (op, signature))
    if op == "int.add.wrap":
        return [f"w = {a}+{c}"] + assign(dst, "w%base", f"({b}+{d}+(w>=base))%base")
    if op == "int.sub.wrap":
        return assign(dst, f"({a}+base-{c})%base", f"({b}+base-{d}-({a}<{c}))%base")
    if op in ("bit.and", "bit.or", "bit.xor"):
        def combine(x, y):
            value = f"both({x},{y})"
            if op == "bit.and":
                return value
            return x+"+"+y+"-"+("2*" if op == "bit.xor" else "")+value
        return assign(dst, combine(a, c), combine(b, d))
    primitive = {"int.mul.wrap": "product", "int.shl.checked": "left64", "int.shr.checked": "right64"}[op]
    return [f"{primitive}({a},{b},{c},{d})"] + assign(dst, "lo", "hi")


def blocks(fn, functions, stats, graph, sites):
    f = functions[fn]
    labels = {b["id"]: b["params"] for b in f["blocks"]}
    need(len(labels) == len(f["blocks"]) and next(iter(labels)) == f["entry"] == "b0", fn)
    need(labels["b0"] == f["params"] and len(f["returns"]) == 1, fn)
    seen = set()
    rows = [f"function F{fn}(pc) {{", f"active{fn} = 1", "pc = 0", "while (1) {"]
    for block in f["blocks"]:
        label, params, ops, term = (block[k] for k in ("id", "params", "ops", "term"))
        dest = number(label, "b", 256)
        need(len(params) <= 32, "block parameter limit")
        rows += [f"if (pc == {dest}) {{", f"steps += {len(ops)+1}", "if (steps > budget) stop()"]
        env = {}
        def define(p):
            key = p["name"]
            need(key not in seen, (fn, label, key))
            number(key, "v", 2240)
            env[key] = p["type"]
            seen.add(key)
        for p in params:
            define(p)
        for idx, op in enumerate(ops):
            stats["op"][op["op"]] += 1
            if op["op"] == "call":
                target = number(op["attrs"]["function"], "f", 192)
                graph[fn].add(target)
                if fn == target:
                    sites.append([fn, label, idx])
            rows += operation(fn, op, env, functions)
            for p in op["out"]:
                define(p)
        stats["term"][term["op"]] += 1
        def edge(e):
            target, args = e["target"], e["args"]
            need(target != label, "this retained subset has no one-block loop")
            target_params = labels[target]
            need(not set(args).intersection(p["name"] for p in target_params), "nonparallel copy")
            for arg, p in zip(args, target_params, strict=True):
                need(env[arg] == p["type"], "edge type")
                rows.extend(assign(reference(fn, p["name"]), *reference(fn, arg)))
            rows.append(f"pc = {number(target,'b',256)}")
            stats["edge_arity"][len(args)] += 1
        if term["op"] == "ret":
            [name] = term["values"]
            need(f["returns"] == [env[name]], "return type")
            a, b = reference(fn, name)
            rows += [f"lo = {a}", f"hi = {b}", f"active{fn} = 0", "return"]
        elif term["op"] == "jump":
            edge(term)
            rows.append("continue")
        else:
            need(term["op"] == "branch" and env[term["cond"]] == "bool", term)
            rows.append("if ("+reference(fn, term["cond"])[0]+") {")
            edge(term["then"])
            rows.append("} else {")
            edge(term["else"])
            rows.extend(["}", "continue"])
        rows.append("}")
    rows += ["stop()", "}", "}"]
    return ("\n".join(rows)+"\n").encode("ascii")


def machine_delta(original):
    before = original.decode("ascii")
    start = before.index("    extent[2] = extent[3]")
    end = before.index("\n}", start)
    modified = before[:start] + """    extent[2] = 1048576
    extent[3] = 16777216
    fillbytes(2,0,0,1048576,0,165)
    n = 0""" + before[end:]
    return modified.replace("    mem[8] = n-40\n", "").replace("extent[1]-40,steps", "extent[1],steps").encode()


def unnumber(new):
    old = new.replace(b"fn f0(", b"fn m0(")
    old = re.sub(rb'(?<=fn )f([1-9][0-9]*)\(', rb'modulem0_f\1(', old)
    old = re.sub(rb'(?<="function":")f([1-9][0-9]*)"', rb'modulem0_f\1"', old)
    for lhs, rhs in LOCAL.items():
        old = re.sub(rb"\b"+rhs.encode()+rb"\b", lhs.encode(), old)
    return old


def audit(stage, awk, wide, repo):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean reference environment")
    sys.path.insert(0, str(repo.resolve()))
    from hepta.hia_agent_assembly import assemble_program
    solo = (stage/"bootstrap.hepta").is_file()
    new = (stage/("bootstrap.hepta" if solo else "converted")).read_bytes()
    generated = (stage/("bootstrap.awk" if solo else "converted.awk")).read_bytes()
    old = unnumber(new) if solo else (stage/"early.hepta").read_bytes()
    inputs = {"early.hepta": old, "converted": new, "converted.awk": generated,
              "machine16.awk": (stage/"machine16.awk").read_bytes()}
    inputs.update({name: (awk/name).read_bytes() for name in ("lower.awk", "machine.awk")})
    for name, pin in PINS.items():
        need(digest(inputs[name]) == pin, ("review source before repinning", name))
    need(machine_delta(inputs["machine.awk"]) == inputs["machine16.awk"], "awk adapter changed")
    need(unnumber(new) == old, "inverse renaming")
    if wide is not None:
        full = wide.read_bytes()
        need(digest(full) == ORIGIN, "expected the historical FRAMES wide source")
        start = full.index(b"fn m0(")
        end = full.index(b"fn p0(", start)
        need((start, end) == (405538, 891053) and old == HEADER+full[start:end], "retained slice differs")
    expected = old.replace(b"fn m0(", b"fn f0(").replace(b"modulem0_f", b"f")
    for lhs, rhs in LOCAL.items():
        expected = expected.replace(lhs.encode(), rhs.encode())
    need(expected == new, "unexpected non-renaming text change")
    for text in (old, new):
        need(text.endswith(b"\n") and 40 < len(text) <= 1048576 and all(0 < x < 128 for x in text), "input")
    need(new.count(b"\n") <= 16000, "lower source limit")
    canonical = {name: assemble_program(inputs[name]).canonical_bytes for name in ("early.hepta", "converted")}
    before, after = (json.loads(x) for x in canonical.values())
    changed = alpha(before, after)
    functions = after["functions"]
    need([p["type"] for p in functions[0]["params"]] == ["readbuf", "mutbuf", "mutbuf"]
         and functions[0]["returns"] == ["u32"], "entry type")
    stats = {key: Counter() for key in ("op", "term", "edge_arity")}
    graph = {i: set() for i in range(len(functions))}
    sites, spans = [], []
    offset = 0
    for fn, f in enumerate(functions):
        need(number(f["name"], "f", 192) == fn, fn)
        rows = blocks(fn, functions, stats, graph, sites)
        need(generated[offset:offset+len(rows)] == rows, (f["name"], offset, "awk mismatch"))
        spans.append(dict(old=before["functions"][fn]["name"], new=f["name"],
                          blocks=len(f["blocks"]), awk_offset=offset, awk_bytes=len(rows),
                          awk_sha256=digest(rows), core_tree_sha256=digest(tree_bytes(f))))
        offset += len(rows)
    need(offset == len(generated), "awk remainder")
    need(sites == [[45, "b10", 7]], sites)
    graph[45].remove(45)
    depths, reachable = {}, set()
    for n in TopologicalSorter(graph).static_order():
        depths[n] = 1+max((depths[t] for t in graph[n]), default=0)
    todo = [0]
    while todo:
        n = todo.pop()
        if n not in reachable:
            reachable.add(n)
            todo.extend(graph[n])
    return dict(schema="hepta.short.static.v1",
                scope="retained m0 digest, hosted Core alpha-renaming and Core-to-awk template match",
                inputs={name: dict(bytes=len(x), sha256=digest(x)) for name, x in inputs.items()},
                expected_origin=dict(sha256=ORIGIN, slice_start=405538, slice_end=891053, prefix_bytes=len(HEADER)),
                verified_core={name: dict(bytes=len(x), sha256=digest(x)) for name, x in canonical.items()},
                changed=changed, constants=LOCAL, stats=stats, functions=spans,
                awk_lines=generated.count(b"\n"), numbered_lines=new.count(b"\n"),
                total_ops=sum(stats["op"].values()), total_blocks=sum(stats["term"].values()),
                total_edges=sum(stats["edge_arity"].values()),
                static_reachable=len(reachable), recursive_sites=sites,
                dag_depth_excluding_f45_self_edge=depths[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--awk", type=Path, help="historical lower.awk / machine.awk directory, defaults to stage")
    parser.add_argument("--wide", type=Path, help="also check extraction from the historical FRAMES wide source")
    parser.add_argument("--hepta", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(audit(args.stage, args.awk or args.stage, args.wide, args.hepta), sort_keys=True, indent=2))
