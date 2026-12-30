# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Acyclic calls with uniform integer widths; bool arguments can guard a select."""
from capture import need
from normal import args, constant, op, equal, select, linear


def expression(doc):
    need(doc["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9"), "version")
    funcs = {f["name"]: f for f in doc["functions"]}
    entry, = doc["exports"]
    result, = funcs[entry]["returns"]
    need(1 <= len(funcs) == len(doc["functions"]) <= 32 and result in ("u8", "u32"), "scope")
    params = [p["type"] for p in funcs[entry]["params"]]
    inp = []
    for v, t in zip(args(len(params)), params):
        if t == "bool":
            need(result == "u32", "boolean guard")
            v = equal(op("and", v, constant(1)), constant(1))
        else:
            need(t == result, "uniform width")
        inp.append((t, v))
    steps = 0

    def visit(name, actual, path):
        need(len(path) < 16 and name not in path, "acyclic calls")
        fn = funcs[name]
        blocks = {b["id"]: b for b in fn["blocks"]}
        need(not fn["effects"] and fn["returns"] == [result] and
             1 <= len(blocks) == len(fn["blocks"]) <= 32 and
             blocks[fn["entry"]]["params"] == fn["params"], "function")
        kinds = {"int.add.wrap": "add", "int.sub.wrap": "sub", "int.mul.wrap": "mul"}

        def block(label, values, seen):
            nonlocal steps
            need(label not in seen, "cyclic control")
            b = blocks[label]
            need(len(b["params"]) == len(values), "argument count")
            slots = {}
            for p, item in zip(b["params"], values):
                need(item[0] == p["type"] and p["name"] not in slots, "parameter")
                slots[p["name"]] = item
            steps += 1+len(b["ops"])
            need(steps <= 2048, "work limit")
            for a in b["ops"]:
                dst, = a["out"]
                cells = [slots[x] for x in a["args"]]
                need(dst["name"] not in slots and dst["type"] == result, "SSA")
                if a["op"] == "const":
                    need(not cells and set(a["attrs"]) == {"value"}, "constant")
                    number = a["attrs"]["value"]
                    need(result == "u32" or 0 <= number < 256, "u8 literal")
                    value = constant(number)
                elif a["op"] == "call":
                    need(set(a["attrs"]) == {"function"}, "call metadata")
                    value = visit(a["attrs"]["function"], cells, path+(name,))
                else:
                    need(not a["attrs"] and all(t == result for t, _ in cells), "integer operands")
                    value = op(kinds[a["op"]], *(x for _, x in cells))
                slots[dst["name"]] = result, value
            term = b["term"]
            if term["op"] == "ret":
                ref, = term["values"]
                ty, ret = slots[ref]
                need(ty == result, "return type")
                return ret
            need(term["op"] == "branch" and result == "u32", "branch scope")
            condition, test = slots[term["cond"]]
            need(condition == "bool", "guard")

            def arm(which):
                edge = term[which]
                args = [slots[x] for x in edge["args"]]
                return block(edge["target"], args, seen+(label,))

            return select(test, arm("then"), arm("else"))

        return block(fn["entry"], actual, ())

    value = visit(entry, inp, ())
    if result == "u8":
        # Reduction modulo 256 commutes with each permitted arithmetic operation.
        terms = linear(value)
        value = (op("and", value, constant(255)) if any(terms[1:]) else constant(terms[0] & 255))
    lifted = result == "u8" or "bool" in params
    return ("lift_" if lifted else "")+entry, len(params), value
