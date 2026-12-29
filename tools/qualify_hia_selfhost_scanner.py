"""Static, compositional validation of the original hidden scanner closures.

Always rerun the pinned caller and helper checks. No loader or Agent authority
is granted. Full f0 refinement and its outer loop termination remain open.
"""
from __future__ import annotations

import argparse
from collections import Counter, deque
from pathlib import Path
import json
import struct
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_f0_calls as caller
from tools.qualify_hia_selfhost_f0_calls import (bv, byte_array, compiler, decode, digest, fragments,
    require, _functions, checkout_identity, EXTENT)

FILES = tuple(sorted(set(caller.FILES) | {"tools/qualify_hia_selfhost_scanner.py",
    "tests/test_hia_selfhost_scanner.py", "docs/HIA_SELFHOST_SCANNER.md"}))
# Original symbol virtual address, bytes, frame, argument area, results,
# decoded instruction count, Core block count and select diamonds.
BODIES = {
    "f32": (255455, 627, 224, 0, 0, 101, 5, 0),
    "f33": (256082, 29148, 7696, 0, 0, 4357, 51, 103),
    "f110": (588363, 436, 192, -152, -160, 68, 3, 0),
    "f31": (251232, 4223, 1088, -1048, -1056, 623, 8, 1),
    "f30": (233116, 18116, 4144, -4104, -4112, 2663, 38, 4),
    "f27": (230060, 2188, 576, -536, -544, 326, 7, 0),
}
# Callees are topologically earlier or validated by the prerequisite run.
# f27 is specialized only at the seven original f0 call sites. All linked
# bodies and transfers are checked. Two additional call targets occur in
# blocks separately proved unreachable in BOTH models under that domain.
TOKENS = (0, 10, 300, 301, 359, 396, 402)
EXCLUDED = {"b1": "f116", "b3": "f118"}
GRAPH = {"f27": {"f30", "f37", "f39", "f110"}, "f32": set(), "f33": set(), "f110": {"f35"}, "f31": {"f38", "f110"},
         "f30": {"f31", "f32", "f33", "f35", "f36", "f38", "f39"}}
SIGNATURES = {
    **{k: ("readbuf", "mutbuf", "u64") for k in ("f27", "f116", "f118")},
    "f30": ("readbuf", "mutbuf"), "f31": ("readbuf", "mutbuf", "u64"),
    "f32": ("u64",), "f33": ("readbuf", "u64", "u64"),
    "f110": ("bool", "mutbuf", "u64"), "f35": ("mutbuf", "u64"),
    "f37": ("mutbuf", "u64"), "f36": ("mutbuf", "u64", "u64"), "f38": ("mutbuf", "u64", "u64"), "f39": ("mutbuf", "u64"),
}
# Each SCC has one cursor. In the listed block order the cursor is preserved
# on forward transfers and strictly increases on the edge to the header.
LOOPS = {
    "f30": (("b1", "b2", "b3", "b4"), ("b22", "b23", "b24", "b25")),
    "f31": (("b1", "b2", "b3", "b4", "b5", "b6"),),
    "f33": (("b3", "b4", "b6", "b7", "b8", "b9", "b10", "b11", "b14"),),
}


def recorded_calls(name):
    return GRAPH[name] | (set(EXCLUDED.values()) if name == "f27" else set())


def accepted_token(value):
    return z.Or(*[value == k for k in TOKENS])


def size(typ):
    return 2 if typ in ("readbuf", "mutbuf") else 1


def unpack(params, flat):
    env, k = {}, 0
    for param in params:
        width = size(param["type"])
        env[param["name"]] = tuple(flat[k:k + 2]) if width == 2 else flat[k]
        k += width
    require(k == len(flat), "argument count mismatch")
    return env


def flatten(args):
    return [w for a in args for w in (a if isinstance(a, tuple) else (a,))]


def select_shape(code, pc, base):
    # JNE true; load false; store result; JMP merge; load true; store result.
    i = code[pc]
    require(i.op == "jcc" and i.args[0] == 5, "unexpected select condition")
    at, seq = pc + i.size, []
    for op in ("load", "store", "jmp", "load", "store"):
        require(at in code and code[at].op == op, "incomplete scanner select")
        seq.append(at)
        at += code[at].size
    a, b, j, x, y = (code[k].args for k in seq)
    require(i.args[1] + base == seq[3] and j[0] + base == at and at in code
            and a[:2] == x[:2] == (0, 5) and b == y and b[0] == 5 and b[2] == 0,
            "wrong select arm or rejoin")
    return seq, at, (a[2], x[2], b[1])


def read_body(name, obj, image, *, bodies=BODIES, targets=None):
    targets = recorded_calls(name) if targets is None else targets
    base, length, frame, argv, result, count, blocks, selects = bodies[name]
    require(digest(obj) == compiler.OBJECT_SHA256 and digest(image) == compiler.IMAGE_SHA256, "different pinned inputs")
    a, b = compiler._CompilerELF(obj, 1), compiler._CompilerELF(image, 3)
    text, sym = b.section(".text", 1), "__hia_native_fn_" + name[1:]
    symbols = _functions(b, text, ".symtab")
    row = symbols[sym]
    require((row["value"], row["size"], row["info"], row["other"]) == (base, length, 2, 2),
            "different hidden scanner function")
    start = base - text["addr"]
    raw = text["data"][start:start + length]
    code = {base + pc: insn for pc, insn in decode(raw, _compiler_shift=True, _compiler_buffer=True).items()}
    trap = base + length - 7
    require(len(code) == count and code[trap + 5].op == "ud2", "changed scanner text")
    table, calls = a.symbols(".symtab"), {}
    for offset, info, addend in struct.iter_unpack("<QQq", a.section(".rela.text", 4)["data"]):
        pc = text["addr"] + offset - 1
        if not base <= pc < base + length:
            continue
        target = table[info >> 32]["name"]
        if target == "abort":
            k, address = target, 0x1010
        elif target == "memset" and "memset" in targets:
            k, address = target, 0x1020
        else:
            require(target.startswith("__hia_native_fn_"), "unexpected scanner target")
            k, address = "f" + target.split("_")[-1], symbols[target]["value"]
            require(k in targets, "unreviewed scanner call")
        require(pc not in calls and info & 0xffffffff == 4 and addend == -4
                and code[pc].op == "call" and code[pc].args == (address - base,), "wrong scanner relocation")
        calls[pc] = k
    require(set(calls) == {pc for pc, i in code.items() if i.op == "call"} and calls[trap] == "abort"
            and set(calls.values()) == targets | {"abort"}, "unexpected scanner calls")
    merged = {select_shape(code, pc, base)[0][2] for pc, i in code.items() if i.op == "jcc" and i.args[0] == 5}
    starts = sorted({i.args[0] + base for pc, i in code.items() if i.op == "jmp" and pc not in merged})
    require(len(merged) == selects and len(starts) == blocks, "wrong select or block inventory")
    return code, calls, starts, digest(raw)


def frame_slots(fn, first, code, *, bodies=BODIES, signatures=SIGNATURES, outgoing_bytes=40):
    name = fn["name"]
    base, _, frame, argv, result = bodies[name][:5]
    c = caller.Cursor(code, base)
    c.take("push", 5)
    c.take("mov", 5, 4)
    remaining = frame
    while remaining:
        part = min(4096, remaining)
        c.take("immediate_alu", "sub", 4, part)
        c.take("load", 11, 4, 0)
        remaining -= part
    c.take("store", 5, -8, 6)
    slots, cursor = {}, -8
    for block in fn["blocks"]:
        for p in block["params"] + [v for op in block["ops"] for v in op["out"]]:
            require(p["name"] not in slots, "ambiguous scanner slot")
            width = 8 * size(p["type"])
            cursor -= width
            slots[p["name"]] = tuple(range(cursor, cursor + width, 8))
    require(-frame <= cursor and (not argv or -frame <= result == argv - 8 and argv + outgoing_bytes <= cursor),
            "scanner scratch overlaps locals")
    entry = fn["blocks"][0]
    require(entry["id"] == fn["entry"] == "b0" and entry["params"] == fn["params"]
            and tuple(p["type"] for p in fn["params"]) == signatures[name] and fn["returns"] == ["u64"],
            "wrong scanner signature")
    for index, slot in enumerate(k for p in fn["params"] for k in slots[p["name"]]):
        c.take("load", 0, 7, 8 * index)
        c.take("store", 5, slot, 0)
    c.take("jmp", first - base)
    require(c.pc == first, "wrong scanner entry transfer")
    return slots


def call_contract(name, flat, words):
    k, tests = 0, []
    for typ in SIGNATURES[name]:
        if typ in ("readbuf", "mutbuf"):
            lo = 0 if typ == "readbuf" else 4
            tests.extend((flat[k] == words[lo], flat[k + 1] == words[lo + 1]))
        elif typ == "bool":
            tests.append(z.ULE(flat[k], 1))
        k += size(typ)
    require(k == len(flat), "wrong scanner argument count")
    if name == "f27":
        tests.append(accepted_token(flat[-1]))
    return z.And(*tests) if tests else z.BoolVal(True)


class Step:
    """Independent checks at every trap, access, nested call and select join."""
    def __init__(self, name, key, *, bodies=BODIES):
        pc, length, frame, argv, result = bodies[name][:5]
        self.layout = pc, pc + length - 7, frame, argv, result
        self.name, self.key = name, key
        self.traps, self.accesses, self.call_paths = deque(), deque(), []
        self.live = z.BoolVal(True)
        self.guards, self.diamonds = 0, 0

    def guard(self, test, memory):
        self.traps.append((self.live, test, memory))
        self.live = z.And(self.live, z.Not(test))
        self.guards += 1

    def trap(self, path, condition, memory):
        require(self.traps, "unmatched machine abort")
        live, test, before = self.traps.popleft()
        return z.Or(path != live, z.And(path, z.Or(condition != test, z.And(condition, memory != before))))

    def data(self, path, address, op):
        require(self.accesses, "unmatched machine data access")
        live, mode, p, n, index = self.accesses.popleft()
        require(mode == op, "wrong access direction")
        return z.Or(path != live, z.And(path, z.Or(address != p + index, z.UGE(address - p, n))))

    def check_call(self, name, count):
        allowed = ({EXCLUDED[self.key]} if self.name == "f27" and self.key in EXCLUDED else GRAPH[self.name])
        require(name in allowed and count == sum(map(size, SIGNATURES[name])) <= 5,
                "unmatched scanner callee ABI")

    def select(self, pc, code, seen, registers, stack, condition):
        seq, merge, (no, yes, out) = select_shape(code, pc, self.layout[0])
        require(not set(seq) & seen and all(-self.layout[2] <= k < -8 and k % 8 == 0 for k in (no, yes, out)),
                "invalid select slots")
        seen.update(seq)
        registers[0] = z.simplify(z.If(condition, stack[yes], stack[no]))
        stack[out] = registers[0]
        self.diamonds += 1
        return merge


def source_step(step, block, env, memory, words, *, passes=None):
    events, faults = [], []
    for i, op in enumerate(block["ops"]):
        name, out, attrs = op["op"], op["out"], op["attrs"]
        args = [env[k] for k in op["args"]]
        value = None
        if name == "const":
            value = bv(int(attrs["value"]))
        elif name == "buffer.len":
            value = args[0][1]
        elif name == "int.cast":
            require(attrs["mode"] == "wrap", "unexpected scanner cast")
            value = args[0] & bv((1 << caller.WIDTHS_V2[out[0]["type"]]) - 1)
        elif name.startswith("compare."):
            a, b = args
            test = {"eq": a == b, "ne": a != b, "lt": z.ULT(a, b), "le": z.ULE(a, b),
                    "gt": z.UGT(a, b), "ge": z.UGE(a, b)}[name[8:]]
            value = z.If(test, bv(1), bv(0))
        elif name in ("bool.or", "bool.and", "bit.and", "bit.or"):
            a, b = args
            value = a & b if name.endswith("and") else a | b
        elif passes is not None and name == "bit.xor":
            value = args[0] ^ args[1]
        elif name in ("int.add.wrap", "int.sub.wrap", "int.mul.wrap"):
            a, b = args
            value = a + b if name == "int.add.wrap" else a - b if name == "int.sub.wrap" else a * b
        elif name in ("int.shr.checked", "int.shl.checked"):
            step.guard(z.UGE(args[1], 64), memory)
            value = z.LShR(args[0], args[1]) if name == "int.shr.checked" else args[0] << args[1]
        elif name == "select":
            value = z.If(args[0] != 0, args[1], args[2])
        elif name in ("buffer.load", "buffer.store"):
            p, n = args[0]
            index = args[1]
            write = name == "buffer.store"
            k = (4 if write else 0) if passes is None else passes.descriptor(op["args"][0], write)
            faults.extend([p != words[k], n != words[k + 1]])
            step.guard(z.UGE(index, n), memory)
            step.accesses.append((step.live, "store8" if write else "load8", p, n, index))
            if write:
                memory = z.Store(memory, p + index, z.Extract(7, 0, args[2]))
            else:
                value = z.ZeroExt(56, z.Select(memory, p + index))
        elif name == "buffer.fill_range" and hasattr(passes, "fill"):
            event, checks = passes.fill(i, op, args, memory, words)
            events.append(event)
            faults.extend(checks)
            memory = event[-1]
        elif passes is not None and name == "call":
            target = attrs["function"]
            flat = flatten(args)
            faults.append(z.And(step.live, z.Not(passes.contract(target, flat, words))))
            step.call_paths.append(step.live)
            # A new caller only continues on a matched normal return. The
            # pass checker validates each target before admitting the call.
            label = f"{step.name}_{step.key}_pass_{i}"
            value = z.BitVec(label + "_value", 64)
            after = byte_array(label + "_bytes")
            events.append((target, flat, value, memory, after))
            memory = after
        elif name == "call":
            target = attrs["function"]
            require(target in recorded_calls(step.name), "unexpected scanner target")
            flat = flatten(args)
            faults.append(z.And(step.live, z.Not(call_contract(target, flat, words))))
            step.call_paths.append(step.live)
            # A matching abort ends the caller. Check normal continuation
            # for any common outcome. The two opaque f27 calls have separate
            # unreachability queries and confer no semantic claim.
            label = f"{step.name}_{step.key}_call_{i}"
            value = z.BitVec(label + "_value", 64)
            after = byte_array(label + "_memory") if "mutbuf" in SIGNATURES[target] else memory
            if target in caller.PROVED:
                faults.append(z.And(step.live, z.UGT(flat[2], EXTENT - caller.PROVED[target])))
                value, after = caller.word_effect(target, memory, flat[0], flat[2],
                                                  flat[3] if len(flat) == 4 else None, bv)
            events.append((target, flat, value, memory, after))
            memory = after
        else:
            raise ValueError("unmodeled scanner operation " + name)
        if value is None:
            require(not out, "missing scanner value")
        else:
            require(len(out) == 1, "unsupported scanner result")
            env[out[0]["name"]] = z.simplify(value)
    term = block["term"]
    if term["op"] == "ret":
        targets = {"return": (step.live, [env[term["values"][0]]])}
    else:
        if term["op"] == "jump":
            edges = [(term, step.live)]
        else:
            require(term["op"] == "branch", "unexpected scanner terminator")
            test = env[term["cond"]] != 0
            edges = [(term["then"], z.And(step.live, test)), (term["else"], z.And(step.live, z.Not(test)))]
        targets = {e["target"]: (guard, flatten([env[k] for k in e["args"]])) for e, guard in edges}
        require(len(targets) == len(edges), "duplicate scanner target")
    return events, targets, memory, faults


def invariant(name, block, flat, words):
    env = unpack(block["params"], flat)
    scalar, tests = [], []
    for param in block["params"]:
        val, typ = env[param["name"]], param["type"]
        if typ in ("readbuf", "mutbuf"):
            k = 0 if typ == "readbuf" else 4
            tests.extend([val[0] == words[k], val[1] == words[k + 1]])
        else:
            if typ == "bool":
                tests.append(z.ULE(val, 1))
            scalar.append(val)
    # A true short-circuit predicate leading to an increment always
    # requires cursor < limit. Thus adding one cannot wrap. No implicit
    # buffer bounds are assumed: even failing reads are matched separately.
    key = block["id"]
    if name == "f27" and key in ("b0", "b2"):
        tests.append(accepted_token(scalar[0]))
    for loop in LOOPS.get(name, ()):
        if key in loop and key != loop[0]:
            index = scalar[6] if name == "f33" else scalar[0]
            enough = z.ULT(index, scalar[1])
            if block["params"][-1]["type"] == "bool":
                enough = z.Implies(scalar[-1] != 0, enough)
            tests.append(enough)
    return z.And(*tests) if tests else z.BoolVal(True)


def rank(name, src, dst, before, after):
    # Lexicographic rank within each SCC: (MAX_U64 - cursor, descending
    # position). Only the exact last-to-first backedge increments cursor.
    for loop in LOOPS.get(name, ()):
        if src in loop and dst in loop:
            index = 8 if name == "f33" else 4
            a, b = before[index], after[index]
            if loop.index(dst) > loop.index(src):
                return a == b
            require(src == loop[-1] and dst == loop[0], "unranked scanner edge")
            return z.UGT(b, a)
    return z.BoolVal(True)


def cursor(memory, words):
    return caller.word_effect("f39", memory, words[4], bv(0), None, bv)[0]


def safe_entry(name, flat, memory, words):
    # These are sufficient only for the additional no-abort theorem.
    # The separate simulation and ranking checks never assume them.
    if name == "f30":
        return z.ULE(cursor(memory, words), words[1])
    if name == "f33":
        return z.And(z.ULE(flat[2], words[1]), z.ULE(flat[3], words[1] - flat[2]))
    return z.BoolVal(True)


def safe_state(name, key, flat, memory, words):
    if key == "b0":
        return safe_entry(name, flat, memory, words)
    n = words[1]
    conditions = []
    if name == "f32" and key in {"b1", "b2", "b3"}:
        x = flat[0]
        conditions.append({"b1": z.ULT(x, 64), "b2": z.UGE(x, 64),
                           "b3": z.And(z.UGE(x, 64), z.ULT(x, 128))}[key])
    if name == "f33" and key in {"b2", *LOOPS["f33"][0]}:
        conditions.extend([safe_entry(name, flat, memory, words), z.ULE(flat[3], 32)])
        if key not in ("b2", "b3", "b4", "b14"):
            lower, upper = {"b6": (0, 8), "b7": (8, 32), "b8": (8, 16), "b9": (16, 32),
                            "b10": (16, 24), "b11": (24, 32)}[key]
            conditions.extend([z.UGE(flat[8], lower), z.ULT(flat[8], upper)])
    if name == "f31" and key in LOOPS["f31"][0]:
        conditions.append(flat[5] == n)
    if name == "f30":
        # Track the original input length and token start through the actual
        # whitespace and identifier loop joins. No content restriction.
        if key in {"b1", "b2", "b3", "b4", "b5", "b7", "b9", "b10", "b12", "b13", "b16",
                   "b17", "b19", "b22", "b23", "b24", "b25", "b26", "b28", "b29"}:
            conditions.extend([flat[5] == n, z.ULE(flat[4], n)])
        if key in {"b7", "b9", "b10", "b12", "b13", "b16", "b17", "b31"}:
            conditions.append(z.ULT(flat[4], n))
        if key == "b12":
            conditions.append(z.ULT(flat[4] + 1, n))
        if key in {"b22", "b23", "b24", "b25", "b26", "b28", "b29"}:
            conditions.append(z.ULE(flat[6], flat[4]))
        if key in {"b31", "b32", "b34", "b35", "b36", "b38", "b39"}:
            conditions.extend([z.ULE(flat[5], flat[4]), z.ULE(flat[4], n)])
        if key == "b36":
            conditions.append(z.UGE(flat[4] - flat[5], 2))
    return z.And(*conditions) if conditions else z.BoolVal(True)


def prove_body(fn, inputs, words, assumptions, queries):
    name = fn["name"]
    code, calls, starts, span = inputs
    slots = frame_slots(fn, starts[0], code)
    blocks = fn["blocks"]
    by_key = {b["id"]: b for b in blocks}
    destinations = {pc: (b["id"], [off for p in b["params"] for off in slots[p["name"]]])
                    for pc, b in zip(starts, blocks, strict=True)}
    graph, rows, all_calls, excluded = {}, {}, [], []
    for block, start, end in zip(blocks, starts, starts[1:] + [max(calls)], strict=True):
        key = block["id"]
        step = Step(name, key)
        flat = [z.BitVec(f"{name}_{key}_arg_{i}", 64) for i in range(len(destinations[start][1]))]
        frame = dict(zip(destinations[start][1], flat, strict=True))
        inv = invariant(name, block, flat, words)
        if key == "b0":
            queries.prove(name + "_entry", assumptions + [call_contract(name, flat, words)], z.Not(inv))
        memory = byte_array(f"{name}_{key}_bytes")
        env = unpack(block["params"], flat)
        events, expected, after, problems = source_step(step, block, env, memory, words)
        actual, trace, issues = caller.machine_step(code, calls, start, end, frame, memory, events,
                                                    destinations, words, scanner=step)
        require(set(expected) == set(actual), "scanner targets differ")
        problems.extend(issues)
        safe = safe_state(name, key, flat, memory, words)
        safety = [z.Not(step.live)]
        for callee, args, _, initial, _ in events:
            safety.append(z.Not(safe_entry(callee, args, initial, words)))
        problems.append(step.live != z.Or(*[row[0] for row in actual.values()]))
        for target, (guard, args) in expected.items():
            path, values, final_memory = actual[target]
            if name == "f27" and target in EXCLUDED:
                queries.prove("f27_unreachable_" + key + "_" + target, assumptions + [inv], z.Or(path, guard))
                excluded.append((key, target))
            problems.append(path != guard)
            mismatch = [final_memory != after, *(a != b for a, b in zip(args, values, strict=True))]
            if target != "return":
                safety.append(z.And(path, z.Not(safe_state(name, target, values, final_memory, words))))
                mismatch.extend([z.Not(invariant(name, by_key[target], values, words)),
                                 z.Not(rank(name, key, target, flat, values))])
            problems.append(z.And(path, z.Or(*mismatch)))
        label = name + "_" + key
        queries.prove(label + "_exists", assumptions, inv, "sat")
        queries.prove(label + "_step", assumptions + [inv], z.Or(*problems))
        if name == "f27":
            if key in EXCLUDED:
                require(len(trace) == 1 and trace[0]["target"] == EXCLUDED[key], "wrong excluded transfer")
                trace[0]["kind"] = "unreachable_under_token_contract"
        else:
            queries.prove(label + "_safe_exists", assumptions + [inv], safe, "sat")
            queries.prove(label + "_safe", assumptions + [inv, safe], z.Or(*safety))
        graph[key] = [k for k in expected if k != "return"]
        all_calls.extend(event["target"] for event in trace)
        rows[key] = {"interval": [start, end], "events": trace, "targets": list(expected),
                     "trap_guards": step.guards, "selects": step.diamonds}
    cycles = fragments._cycles(graph)
    require({frozenset(c) for c in cycles} == {frozenset(c) for c in LOOPS.get(name, ())}
            and fragments._reachable(graph, "b0") == set(graph), "unaccounted scanner cycle or block")
    require(excluded == ([("b0", "b1"), ("b2", "b3")] if name == "f27" else []),
            "unaccounted edge into a token-excluded block")
    require(set(all_calls) == recorded_calls(name) and sum(r["selects"] for r in rows.values()) == BODIES[name][7],
            "missing scanner calls or selections")
    return {"blocks": rows, "ranked_loops": [list(loop) for loop in LOOPS.get(name, ())],
            "internal_instructions": len(code), "source_operations": sum(len(b["ops"]) for b in blocks),
            "targets": dict(Counter(all_calls)), "linked_span_sha256": span}


def scanner_inputs():
    words = [z.BitVec(f"descriptor_{i}", 64) for i in range(6)]
    p, n, w, m = words[0], words[1], words[4], words[5]
    assumptions = [m == EXTENT, w != 0, z.UGE(w + m, w), z.ULE(n, EXTENT),
        z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p), z.Or(z.ULE(p + n, w), z.ULE(w + m, p))))]
    return words, assumptions


def workspace_error_handler(checked, queries):
    fn, blocks, _, closure = compiler.buffer_reference(checked, "f35", compiler.FOREIGN)
    t = caller._Theory(z, 30000, widths=caller.WIDTHS_V2)
    t.arguments(fn)
    p, n = t.words[:2]
    outcomes = t.reference(fn, blocks, EXTENT, internal=closure)
    coverage, abort, _, _ = t.merge(outcomes)
    queries.prove("f35_full_workspace_returns", [n == EXTENT, p != 0, z.UGE(p + n, p)],
                  z.Or(z.Not(coverage), abort))


def nested_stack(queries):
    """Check the call DAG, argument slots and nested stack reservation."""
    sp = z.BitVec("foreign_rsp", 64)
    assumptions = [z.UGE(sp, 32768), z.ULE(sp, caller.MASK - 15), sp & 15 == 8]
    requirements, paths = [], []

    def descend(path, entry_depth):
        name = path[-1]
        require(len(set(path)) == len(path), "recursive scanner closure")
        if name not in BODIES:
            require(name in ("f35", "f36", "f37", "f38", "f39"), "unverified scanner leaf")
            # The previous proof needs 16 KiB below its incoming RSP.
            below = 16384
            paths.append((path, entry_depth + below))
        else:
            # PUSH RBP, frame, and the return address written by CALL.
            below = BODIES[name][2] + 16
            for target in sorted(GRAPH[name]):
                descend((*path, target), entry_depth + below)
            if not GRAPH[name]:
                paths.append((path, entry_depth + below))
        incoming = sp - entry_depth
        requirements.extend([incoming & 15 == 8, z.UGE(incoming, below),
                             z.UGE(incoming - below, sp - 32768), z.ULE(incoming, caller.MASK - 15)])
        parent = path[-2]
        if parent == "f0":
            frame, argv, result = caller.FRAME, caller.INPUT, caller.OUTPUT
        else:
            frame, argv, result = BODIES[parent][2:5]
        rbp = incoming + 8 + frame
        vector, slot = rbp + argv, rbp + result
        width = 8 * sum(map(size, SIGNATURES[name]))
        requirements.extend([vector != 0, slot != 0, z.UGE(slot, incoming + 8), z.UGE(slot + 8, slot),
            z.ULE(slot + 8, vector), z.UGE(vector + width, vector), z.ULE(vector + width, rbp),
            z.ULE(rbp, sp), z.UGE(incoming + 8, sp - 32768)])
    # Public wrapper PUSH + 64-byte frame + CALL, then the actual f0 frame.
    for child in ("f30", "f110", "f27"):
        descend(("f0", child), 80 + caller.FRAME + 16)
    queries.prove("scanner_nested_stack", assumptions, z.Not(z.And(*requirements)))
    maximum = max(size for _, size in paths)
    return {"reserved_caller_stack": 32768, "maximum_required_bytes_including_leaf_reservation": maximum,
            "deepest_paths": [list(p) for p, n in paths if n == maximum]}


def join_caller(checked, caller_shape, words, descriptors, queries):
    blocks = checked.as_dict()["functions"][0]["blocks"]
    slots = caller.layout(blocks)
    joined = []
    # Re-derive the wrapper's successful ABI domain directly from the three
    # descriptor pairs. The caller proof separately checks status priority.
    admitted = []
    for i in (0, 2, 4):
        p, n = words[i:i + 2]
        admitted.extend([z.ULE(n, EXTENT), z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p)))])
        for j in range(0, i, 2):
            q, m = words[j:j + 2]
            admitted.append(z.Or(n == 0, m == 0, z.ULE(p + n, q), z.ULE(q + m, p)))
    for block in blocks:
        key = block["id"]
        recorded = caller_shape["blocks"][key]["events"]
        if not any(e["target"] in ("f30", "f110", "f27") for e in recorded):
            continue
        env, _, inv = caller.block_input(block, words, slots)
        memory = byte_array(key + "_memory")
        events, _, _, _ = caller.source_step(block, env, memory, words)
        for event, row in zip(events, recorded, strict=True):
            target, args, _, before, _ = event
            require(target == row["target"], "scanner caller event differs")
            if target not in ("f30", "f110", "f27"):
                continue
            label = f"f0_{key}_{target}"
            conditions = [*descriptors, call_contract(target, args, words)]
            # The direct b16 call may have an arbitrary incoming cursor.
            # Its return/abort relation and termination are still covered.
            normal = key != "b16" and target != "f27"
            if normal:
                conditions.append(safe_entry(target, args, before, words))
            queries.prove(label + "_admitted", [*admitted, inv], z.Not(z.And(*conditions)))
            if key == "b8" and target == "f30":
                queries.prove(label + "_cursor_zero", [*admitted, inv], cursor(before, words) != 0)
            if key == "b16":
                queries.prove(label + "_abstract_bad_cursor_exists", [*admitted, inv],
                              z.Not(safe_entry(target, args, before, words)), "sat")
            joined.append({"block": key, "target": target, "pc": row["pc"], "normal_return_proved": normal,
                           **({"token": z.simplify(args[-1]).as_long()} if target == "f27" else {})})
    require([(r["block"], r["target"]) for r in joined] == [
        ("b8", "f30"), ("b8", "f27"), ("b10", "f27"), ("b11", "f27"), ("b12", "f110"),
        ("b13", "f27"), ("b15", "f27"), ("b16", "f30"), ("b18", "f27"), ("b32", "f27"),
        ("b32", "f110")], "wrong scanner sites")
    require(sorted(row["token"] for row in joined if "token" in row) == list(TOKENS), "wrong f0 token set")
    return joined


def verify(checked, obj, image, caller_shape, queries):
    words, assumptions = scanner_inputs()
    functions = checked.as_dict()["functions"]
    workspace_error_handler(checked, queries)
    proved = {}
    for name in BODIES:
        require(GRAPH[name] <= set(proved) | {"f35", "f36", "f37", "f38", "f39"}, "cyclic or open scanner edge")
        fn = functions[int(name[1:])]
        require(fn["name"] == name and fn["effects"] == ["read", "write", "trap"], "unexpected scanner source")
        proved[name] = prove_body(fn, read_body(name, obj, image), words, assumptions, queries)
    stack = nested_stack(queries)
    sites = join_caller(checked, caller_shape, words, assumptions, queries)
    remaining = Counter(e["target"] for row in caller_shape["blocks"].values()
                        for e in row["events"] if e["kind"] == "open" and e["target"] not in ("f30", "f110", "f27"))
    require(sum(remaining.values()) == 13 and len(remaining) == 13, "wrong remaining scope")
    return {"functions": proved, "caller_sites": sites, "stack": stack, "remaining_open_sites": dict(remaining),
            "internal_instructions": sum(row["internal_instructions"] for row in proved.values()),
            "source_operations": sum(row["source_operations"] for row in proved.values()),
            "blocks": sum(len(row["blocks"]) for row in proved.values()),
            "ranked_scanner_loops": sum(len(row["ranked_loops"]) for row in proved.values())}


def run(output, expected_head, *, supplied, manifest, pin):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    # No accepted receipt path. All helper and caller obligations are fresh.
    parent = caller.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin)
    require(parent["status"] == "conditional_caller_steps_checked" and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "caller checkout changed")
    checked = caller.assemble_program((ROOT / fragments.SOURCE).read_text(encoding="ascii"))
    obj = fragments._bounded_original(output / "compiler.o", compiler.OBJECT_SHA256)
    image = fragments._bounded_original(output / "compiler.so", compiler.IMAGE_SHA256)
    queries = caller.Queries(output / "scanner-queries")
    shape = verify(checked, obj, image, parent["shape"], queries)
    require(len(queries.results) == 457 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete verification or changed checkout")
    report = {"schema": "hepta.hia.selfhost-scanner-composition.v1",
              "status": "scanner_closures_and_caller_sites_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": digest(obj), "final_image_sha256": digest(image),
              "caller_report_sha256": digest((output / "f0-calls.json").read_bytes()),
              "queries": queries.results, "shape": shape,
              "assumptions": [*parent["assumptions"][:2], parent["assumptions"][-1],
                  "13 other f0 calls still require matching behavior outside the scanner closures"],
              "compiler_executed": False, "execution_authority_granted": False,
              "f0_refinement_proved": False, "f0_loop_termination_proved": False,
              "whole_compiler_semantics_proved": False}
    fragments.write(output / "scanner.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--encoding-manifest", type=Path)
    inputs.add_argument("--supplied-directory", type=Path)
    parser.add_argument("--encoding-manifest-sha256")
    options = parser.parse_args()
    report = run(options.output, options.expected_head, supplied=options.supplied_directory,
                 manifest=options.encoding_manifest, pin=options.encoding_manifest_sha256)
    shape = report["shape"]
    print(json.dumps({"status": report["status"], "scanner_queries_replayed": len(report["queries"]),
        "blocks": shape["blocks"], "ranked_scanner_loops": shape["ranked_scanner_loops"],
        "remaining_open_sites": sum(shape["remaining_open_sites"].values()), "f0_refinement_proved": False}))


if __name__ == "__main__":
    main()
