"""Bounded symbolic evaluation of the actual changed HIA helper bodies on LP64."""
from pathlib import Path
import z3
from hepta.hia_agent_assembly import assemble_program

WIDTH = {"usize": 64, "u64": 64, "u8": 8}
HELPERS = ("f8", "f10", "f11", "f12", "f13")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def word(n):
    return z3.BitVecVal(n, 64)


def load64(buf, pos):
    return z3.Concat(*(z3.Select(buf, pos + word(i)) for i in reversed(range(8))))


def evaluate(program, name, values, buffers, lengths, guards, stack=()):
    """Single-path executor. Every branch in these helpers has a concrete count."""
    require(name in HELPERS and name not in stack, "unmodeled call")
    fn = program[name]
    blocks = {b["id"]: b for b in fn["blocks"]}
    block = blocks[fn["entry"]]
    for _ in range(32):
        env = {p["name"]: v for p, v in zip(block["params"], values, strict=True)}
        for op in block["ops"]:
            key, attr = op["op"], op["attrs"]
            args = [env[a] for a in op["args"]]
            if key == "const":
                result = z3.BitVecVal(attr["value"], WIDTH[op["out"][0]["type"]])
            elif key == "int.cast":
                require(attr == {"mode": "wrap"}, "unsupported cast")
                width = WIDTH[op["out"][0]["type"]]
                a, = args
                result = (z3.ZeroExt(width - a.size(), a) if width > a.size()
                          else z3.Extract(width - 1, 0, a))
            elif key == "int.add.wrap":
                result = args[0] + args[1]
            elif key == "int.mul.wrap":
                result = args[0] * args[1]
            elif key in ("int.shl.checked", "int.shr.checked"):
                a, shift = args
                guards.append(z3.ULT(shift, a.size()))
                result = (a << shift) if key == "int.shl.checked" else z3.LShR(a, shift)
            elif key == "bit.or":
                result = args[0] | args[1]
            elif key == "bit.and":
                result = args[0] & args[1]
            elif key == "compare.lt":
                result = z3.ULT(*args)
            elif key == "call":
                result = evaluate(program, attr["function"], args, buffers, lengths, guards, stack + (name,))
            elif key in ("buffer.load", "buffer.store", "buffer.load.u64.le", "buffer.store.u64.le"):
                buf, pos = args[:2]
                n = 8 if key.endswith(".u64.le") else 1
                guards.append(z3.And(z3.UGE(lengths[buf], n), z3.ULE(pos, lengths[buf] - word(n))))
                original = buffers[buf]
                if key.startswith("buffer.load"):
                    result = load64(original, pos) if n == 8 else z3.Select(original, pos)
                else:
                    require(not op["out"] and args[2].size() == 8*n, "store width differs")
                    for i in range(n):
                        byte = z3.Extract(i*8 + 7, i*8, args[2])
                        buffers[buf] = z3.Store(buffers[buf], pos + word(i), byte)
                    continue
            else:
                raise ValueError("unmodeled operation: " + key)
            target, = op["out"]
            env[target["name"]] = z3.simplify(result)
        term = block["term"]
        if term["op"] == "ret":
            ret, = term["values"]
            return env[ret]
        if term["op"] == "branch":
            cond = z3.simplify(env[term["cond"]])
            require(z3.is_true(cond) or z3.is_false(cond), "symbolic branch requires another proof")
            edge = term["then" if z3.is_true(cond) else "else"]
        else:
            require(term["op"] == "jump", "unmodeled terminator")
            edge = term
        values = [env[a] for a in edge["args"]]
        block = blocks[edge["target"]]
    raise ValueError("unresolved loop")


def lemma(before, after, name):
    n, m, offset, value = z3.BitVecs("n m offset value", 64)
    buffers = {key: z3.Array(key, z3.BitVecSort(64), z3.BitVecSort(8)) for key in ("data", "state")}
    lengths = {"data": n, "state": m}
    if name == "f8":
        args = ["data", "state", value]
        pre = z3.And(z3.UGE(m, 8), z3.ULT(load64(buffers["state"], word(0)), n))
    else:
        args = ["data", offset] + ([value] if name in ("f10", "f12") else [])
        pre = z3.And(z3.UGE(n, 8), z3.ULE(offset, n - word(8)))
    old, new = buffers.copy(), buffers.copy()
    guards = []
    x = evaluate(before, name, args, old, lengths, guards)
    y = evaluate(after, name, args, new, lengths, guards)
    require(len(guards) > 0, "no memory guards")
    mismatch = z3.Or(x != y, *(old[key] != new[key] for key in buffers))
    checks = {}
    for label, query, expected in (
        ("domain", pre, z3.sat),
        ("bounds_or_shift_violation", z3.And(pre, z3.Not(z3.And(*guards))), z3.unsat),
        ("return_or_buffer_difference", z3.And(pre, mismatch), z3.unsat)
    ):
        solver = z3.Solver()
        solver.set(timeout=5000)
        solver.add(z3.simplify(query))
        status = solver.check()
        require(status == expected, "undischarged condition: " + name + "/" + label + "/" + str(status))
        checks[label] = str(status)
    return {"guards": len(guards), "obligations": checks}


def verify(folder):
    programs = {}
    for label in ("control", "word", "inline"):
        source = (Path(folder) / (label + ".hepta")).read_bytes()
        core = assemble_program(source).as_dict()
        require(core["schema"] == "hepta.hia.program.v9" and core["module"] == "machine_encoding",
                "unexpected module")
        programs[label] = {fn["name"]: fn for fn in core["functions"]}
    baseline = programs["control"]
    results = {}
    for label in ("word", "inline"):
        candidate = programs[label]
        require(list(candidate) == list(baseline) == ["f" + str(i) for i in range(14)],
                "function order differs")
        changes = {k for k in baseline if baseline[k] != candidate[k]}
        require(changes == set(HELPERS if label == "inline" else HELPERS[1:]), "unexpected helper changes")
        results[label] = {name: lemma(baseline, candidate, name) for name in HELPERS}
    return {"z3": z3.get_version_string(), "helpers": results, "whole_program_proved": False,
            "machine_code_proved": False, "valid_accesses_only": True, "distinct_buffers": True}
