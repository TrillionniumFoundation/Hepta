"""Independent Core checks for the bounded forward-call / forward-edge HIA profile."""
import json

LIMITS = {"max_allocator_interactions": 0, "max_vm_ticks": 1240, "max_call_depth": 4}
ALLOWED = {"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.not", "bit.xor",
           "bit.and", "bit.or", "compare.eq", "compare.ne", "compare.lt", "compare.le",
           "compare.gt", "compare.ge", "bool.and", "bool.or", "bool.not", "select", "call"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bounds(checked):
    """Bound the original user function and callees. Excludes the fixed external buffer loop."""
    from hepta.hia_static_budget import analyze_static_budget
    from hepta.hia_heap_bound import qualify_entry_live_heap_budget
    document = checked.as_dict()
    functions = document["functions"]
    require(document["module"] == "byte_map" and 1 <= len(functions) <= 4
            and functions[0]["name"] == "transform"
            and functions[0]["params"] == [{"name": "x", "type": "u8"}]
            and functions[0]["returns"] == ["u8"], "invalid entry")
    costs = {}
    counts = {"functions": len(functions), "blocks": 0, "call_sites": 0, "branches": 0, "jumps": 0}
    for fn in reversed(functions):
        blocks = fn["blocks"]
        name = fn["name"]
        require(name not in costs and name != "f0" and not fn["effects"]
                and fn["entry"] == blocks[0]["id"] == "start" and 1 <= len(blocks) <= 6
                and fn["returns"] in (["u8"], ["bool"]), "unsupported function")
        suffix = {}
        calls = ops = 0
        for block in reversed(blocks):
            counts["blocks"] += 1
            require(1 <= len(block["params"]) <= 3 and all(p["type"] in ("u8", "bool")
                    for p in block["params"]), "unsupported parameters")
            ticks, frames, activations = 1, 1, 0
            for op in block["ops"]:
                require(op["op"] in ALLOWED and len(op["out"]) == 1
                        and op["out"][0]["type"] in ("u8", "bool"), "unsupported operation")
                ops += 1
                ticks += 1
                if op["op"] == "call":
                    target = op["attrs"]["function"]
                    require(target in costs, "backward or unknown call")
                    calls += 1
                    child = costs[target]
                    ticks += child["max_vm_ticks"]
                    frames = max(frames, 1 + child["max_call_depth"])
                    activations += child["max_invocations"]
            term = block["term"]
            if term["op"] == "branch":
                edges = [term["then"], term["else"]]
                counts["branches"] += 1
            elif term["op"] == "jump":
                edges = [term]
                counts["jumps"] += 1
            else:
                require(term["op"] == "ret", "unexpected control transfer")
                edges = []
            if edges:
                require(all(e["target"] in suffix for e in edges), "backward or unknown control edge")
                paths = [suffix[e["target"]] for e in edges]
                ticks += max(p[0] for p in paths)
                frames = max(frames, max(p[1] for p in paths))
                activations += max(p[2] for p in paths)
            suffix[block["id"]] = ticks, frames, activations
        require(calls <= 3 and ops <= 24, "excess per-function operations")
        counts["call_sites"] += calls
        ticks, frames, activations = suffix["start"]
        costs[name] = {"max_vm_ticks": ticks + 1, "max_call_depth": frames,
                       "max_invocations": activations + 1}
    # Use the existing v9 entry payload checker separately from the structural event analysis.
    reference = analyze_static_budget(checked, **LIMITS)
    require(len(reference["functions"]) == len(costs), "missing static report row")
    for row in reference["functions"]:
        estimate = costs[row["function"]]
        require(row["max_allocator_interactions"] == 0 and estimate["max_invocations"] <= 40
                and all(row[field] == estimate[field] for field in ("max_vm_ticks", "max_call_depth")),
                "static bound mismatch")
    heap = qualify_entry_live_heap_budget(checked, "transform", max_live_heap_bytes=0)
    require(heap["peak_bound_bytes"] == 0, "unexpected live byte payload")
    return {**counts, **costs["transform"], "max_allocator_interactions": 0, "peak_bound_bytes": 0}


def domain(checked, limits):
    from hepta.hia_program import execute_program
    values = bytearray()
    ticks = []
    for x in range(256):
        status = execute_program(checked, "transform", [x], max_heap_bytes=0,
                                 max_steps=limits["max_vm_ticks"], max_call_depth=limits["max_call_depth"])
        require(status["status"] == "returned" and len(status["values"]) == 1
                and type(status["values"][0]) is int and status["resources"]["peak_bytes"] == 0,
                "bounded interpreter refusal")
        values.append(status["values"][0])
        ticks.append(status["steps"])
    require(max(ticks) <= limits["max_vm_ticks"], "observed work out of bound")
    return bytes(values), [min(ticks), max(ticks)]


def reference_wire(wrapped):
    """Independently reconstruct the wire bytes, including field order for each control edge."""
    def ordered(item, names):
        fields = names.split()
        require(sorted(item) == sorted(fields), "unexpected Core fields")
        return {k: item[k] for k in fields}

    def encode(value, canonical=False):
        return json.dumps(value, separators=(",", ":"), sort_keys=canonical).encode()

    entry, *functions = wrapped["functions"]
    prefix = b'{"schema":"hepta.hia.program.v9","module":"selfhost_exec","functions":[' + encode(entry, True) + b","
    require(len(prefix) == 2554, "changed caller prefix")
    records = []
    for fn in functions:
        record = ordered(fn, "name params returns effects entry blocks")
        record["blocks"] = []
        for block in fn["blocks"]:
            item = ordered(block, "id params ops term")
            item["ops"] = [ordered(op, "out op args attrs") for op in block["ops"]]
            term = block["term"]
            if term["op"] == "branch":
                term = ordered(term, "op cond then else")
                for edge in ("then", "else"):
                    term[edge] = ordered(term[edge], "target args")
            elif term["op"] == "jump":
                term = ordered(term, "op target args")
            else:
                term = ordered(term, "op values")
            item["term"] = term
            record["blocks"].append(item)
        records.append(encode(record))
    return prefix + b",".join(records) + b"]}"


def functions():
    return {
        "cascade": lambda x: ((x ^ 130) ** 2 + 11) % 256,
        "classify": lambda x: x - 48 if 48 <= x <= 57 else 255,
        "distance": lambda x: abs(x - 73),
        "fanout_limit": lambda x: (x + 27) % 256,
        "fork": lambda x: ((4 * x) ^ x | 45) % 256,
        "max_block_ops": lambda x: (x + 69) % 256,
        "parity": lambda x: 255 - x if x % 2 else x,
        "private_predicate": lambda x: x + 100 if x < 100 else x - 100,
        "ternary_edges": lambda x: (2 * x) % 256 if x < (x ^ 80) else x,
        "thresholds": lambda x: min(180, max(20, x)),
    }


def controls(cases):
    distance = cases["distance"]
    tree = cases["fanout_limit"]
    branch = cases["thresholds"]
    callee = cases["private_predicate"]
    extra = b"fn more(x:u8) -> (u8) effects() entry(start)\nblock start(*)\n  ret(x)\nend\n"
    lexical = {
        "self_call": tree.replace(b'"step_A"', b'"transform"', 1),
        "mutual_recursion": tree.replace(b'"step_B"', b'"transform"', 1),
        "late_cycle": tree.replace(b'"step_C"', b'"step_A"', 1),
        "forward_prefix": tree.replace(b'"step_A"', b'"step"', 1),
        "unknown_helper": distance.replace(b'"difference"', b'"different"', 1),
        "helper_f0": distance.replace(b"difference", b"f0"),
        "helper_effect": distance.replace(b"(n:u8,m:u8) -> (u8) effects()", b"(n:u8,m:u8) -> (u8) effects(read)"),
        "helper_memory": distance.replace(b"int.sub.wrap(n,m)", b"buffer.load(n,m)"),
        "helper_bad_params": distance.replace(b"n:u8,m:u8", b"n:u8,m:u16"),
        "helper_extra_params": distance.replace(b"n:u8,m:u8", b"n:u8,m:u8,a:u8,b:u8"),
        "helper_call_attribute": distance.replace(b'"difference"}', b'"difference","more":0}', 1),
        "extra_param": distance.replace(b"call(b,a)", b"call(b,a,b,a)"),
        "too_many_functions": tree + extra,
        "too_many_calls": tree.replace(b"  ret(c)", b'  d:u8 = call(c) {"function":"step_A"}\n  ret(d)', 1),
        "too_many_blocks": branch.replace(b"  ret(answer)", b"  jump extra(answer)\nblock extra(y:u8)\n  ret(y)"),
        "extra_operation_helper": cases["max_block_ops"].replace(b"  ret(a22)", b"  y:u8 = bit.not(a22)\n  ret(y)"),
        "self_jump": distance.replace(b"jump done(q)", b"jump larger(c,d)"),
        "two_block_cycle": branch.replace(b"jump done(t)", b"jump test(t,t)"),
        "backward_jump": distance.replace(b"jump done(q)", b"jump smaller(c,d)"),
        "branch_to_self": branch.replace(b"branch large over(cap)", b"branch large test(u,cap)"),
        "branch_to_entry": branch.replace(b"under(a)", b"start(a)"),
        "prefix_block": branch.replace(b"under(a)", b"und(a)"),
        "unknown_target": branch.replace(b"over(cap)", b"missing(cap)"),
        "cross_function_jump": distance.replace(b"jump done(q)", b"jump next(q)").replace(
            b"  ret(diff)", b"  jump next(diff)\nblock next(answer:u8)\n  ret(answer)"),
        "unsupported_parameter_type": branch.replace(b"block under(v:u8)", b"block under(v:u32)"),
        "missing_terminator": tree.replace(b"  ret(c)\nend", b"end", 1),
        "truncated_helper": distance[:-1],
        "extra_data": distance + b"\x00",
    }
    typed = {
        "call_wrong_arity": distance.replace(b"call(b,a)", b"call(b)"),
        "call_wrong_result": distance.replace(b"p:u8 = call", b"p:bool = call"),
        "call_wrong_type": callee.replace(b"call(lower,x,k)", b"call(x,x,k)"),
        "callee_duplicate_param": distance.replace(b"n:u8,m:u8", b"n:u8,n:u8"),
        "callee_wrong_return": distance.replace(b"n:u8,m:u8) -> (u8)", b"n:u8,m:u8) -> (bool)"),
        "callee_wrong_op": distance.replace(b"int.sub.wrap(n,m)", b"bool.and(n,m)"),
        "wrong_branch_cond": branch.replace(b"branch tiny", b"branch a"),
        "wrong_branch_arity": branch.replace(b"test(x,b)", b"test(x)"),
        "wrong_jump_type": distance.replace(b"done(result:u8)", b"done(result:bool)"),
        "unknown_jump_value": distance.replace(b"jump done(p)", b"jump done(not_here)"),
        "duplicate_label": distance.replace(b"larger", b"smaller"),
        "duplicate_function": distance + distance[distance.index(b"fn difference"):],
    }
    return lexical, typed

