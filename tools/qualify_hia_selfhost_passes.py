"""Static validation of original compiler passes and conditional loop ranks.

No entry is invoked. f1 and the explicit f0 progress obligations remain open.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_scanner as scan
from tools.qualify_hia_selfhost_f0_calls import (
    bv, byte_array, compiler, digest, fragments, require, checkout_identity, EXTENT, MASK)
from tools.qualify_hia_selfhost_scanner import caller

FILES = tuple(sorted(set(scan.FILES) | {"tools/qualify_hia_selfhost_passes.py",
    "tests/test_hia_selfhost_passes.py", "docs/HIA_SELFHOST_PASSES.md"}))
# Exact pinned symbol and frame coordinates as in the scanner prerequisite.
# f27 is checked again, this time including f116 and f118 on arbitrary tokens.
BODIES = {
    "f12": (189489, 7830, 1856, -1808, -1816, 1153, 26, 2),
    "f22": (223021, 3981, 992, -952, -960, 583, 11, 0),
    "f25": (227532, 1561, 464, -424, -432, 233, 5, 0),
    "f28": (232248, 434, 176, -136, -144, 66, 1, 0),
    "f34": (285230, 5155, 1264, 0, 0, 757, 14, 0),
    "f42": (301655, 926, 320, -280, -288, 138, 4, 0),
    "f45": (304270, 5193, 1296, -1248, -1256, 768, 14, 0),
    "f23": (227002, 265, 192, -152, -160, 42, 1, 0),
    "f24": (227267, 265, 192, -152, -160, 42, 1, 0),
    "f19": (214562, 5560, 1168, -1120, -1128, 807, 17, 0),
    "f20": (220122, 726, 304, -264, -272, 109, 1, 0),
    "f21": (220848, 2173, 624, -576, -584, 321, 5, 0),
    "f13": (197319, 3665, 608, -568, -576, 524, 1, 0),
    "f40": (294542, 1026, 256, -216, -224, 151, 1, 0),
    "f43": (302581, 1056, 336, -296, -304, 157, 1, 0),
    "f70": (428685, 1253, 368, -320, -328, 185, 4, 0),
    "f71": (429938, 923, 336, -288, -296, 139, 3, 0),
    "f73": (431408, 1713, 496, -456, -464, 254, 5, 0),
    "f78": (456565, 4548, 1024, -984, -992, 666, 10, 0),
    "f79": (461113, 6929, 1168, -1120, -1128, 994, 3, 0),
    "f41": (295568, 6087, 1152, -1112, -1120, 881, 7, 0),
    "f86": (490060, 2016, 416, -368, -376, 289, 1, 0),
    "f81": (468715, 845, 304, -264, -272, 128, 3, 0),
    "f96": (533628, 433, 176, 0, 0, 69, 1, 1),
    "f98": (534353, 401, 160, -120, -128, 64, 1, 1),
    "f108": (586035, 976, 352, -312, -320, 147, 3, 0),
    "f107": (570312, 15723, 1888, -1848, -1856, 2255, 1, 0),
    "f109": (587011, 1352, 384, -336, -344, 200, 3, 0),
    "f111": (588799, 4785, 1296, -1248, -1256, 708, 11, 2),
    "f112": (593584, 2451, 736, -696, -704, 368, 8, 0),
    "f113": (596035, 3079, 832, -792, -800, 456, 9, 0),
    "f116": (609968, 5118, 1312, -1272, -1280, 759, 14, 1),
    "f118": (618468, 3944, 992, -952, -960, 584, 11, 0),
    "f27": (230060, 2188, 576, -536, -544, 326, 7, 0),
    "f121": (644537, 7933, 1872, -1824, -1832, 1169, 21, 0),
    "f122": (652470, 13158, 2720, -2680, -2688, 1897, 21, 0),
    "f123": (665628, 17327, 3456, -3416, -3424, 2501, 21, 0),
    "f124": (682955, 7054, 1664, -1616, -1624, 1031, 27, 1),
    "f120": (635549, 8988, 1936, -1888, -1896, 1318, 24, 0),
}
GRAPH = {
    "f12": {"f35", "f36", "f37"},
    "f22": {"f26", "f37", "f39"},
    "f25": {"f38", "f39"},
    "f28": {"f39", "f110"},
    "f34": set(),
    "f42": {"f25", "f39"},
    "f45": {"f25", "f38", "f39", "f45"},
    "f23": {"f45"},
    "f24": {"f45"},
    "f19": {"f24", "f45"},
    "f20": {"f24", "f25"},
    "f21": {"f24", "f35", "f36", "f38", "f39"},
    "f13": {"f20", "f21", "f24", "f25"},
    "f40": {"f23"},
    "f43": {"f23"},
    "f70": {"f24", "f25", "f39"},
    "f71": {"f26", "f39"},
    "f73": {"f21", "f25", "f35", "f36", "f37"},
    "f78": {"f23", "f37", "f39"},
    "f79": {"f23", "f26", "f36", "f37", "f39", "f42", "f43", "f45", "f78"},
    "f41": {"f23", "f24", "f25", "f36", "f37", "f39", "f42", "f43", "f79"},
    "f86": {"f45", "f73"},
    "f81": {"f36", "f39", "f86"},
    "f96": set(),
    "f98": {"f96"},
    "f108": {"f26", "f70"},
    "f107": {"f24", "f36", "f37", "f39", "f45", "f70", "f71", "f108"},
    "f109": {"f26", "f36", "f37", "f39"},
    "f111": {"f34", "f35", "f36", "f39"},
    "f112": {"f39"},
    "f113": {"f39", "f112"},
    "f116": {"f30", "f35", "f36", "f39", "f111", "f112"},
    "f118": {"f30", "f35", "f36", "f37", "f39", "f111", "f113"},
    "f27": {"f30", "f37", "f39", "f110", "f116", "f118"},
    "f121": {"f35", "f36", "f37", "f98", "f113"},
    "f122": {"f19", "f20", "f21", "f24", "f25", "f36", "f37", "f39", "f45"},
    "f123": {"f23", "f25", "f26", "f36", "f37", "f39", "f42", "f43", "f45", "f78", "f122"},
    "f124": {"f34"},
    "f120": {"f27", "f28", "f30", "f35", "f36", "f37", "f39", "f44", "f111", "f113", "f124"},
}
LEAVES = {"f26", "f35", "f36", "f37", "f38", "f39", "f44"}
PREREQUISITES = LEAVES | {"f30", "f110"}
DIRECT = {"b9": "f22", "b12": "f111", "b18": "f120", "b19": "f40", "b22": "f107",
          "b25": "f13", "b37": "f12", "b42": "f121", "b45": "f81", "b47": "f123",
          "b48": "f41", "b51": "f109"}
MAX_CHUNK = 8
RESERVED = 48 * 1024

# Each cyclic component has a cursor, indexed among its scalar parameters.
# The indicated edges must strictly increase the cursor. All other internal
# edges must preserve it. Recompute nested components after removing just
# the strict edges. Thus an inner counter can reset on an outer increment.
# f120 has two advancing edges. Both leave b17, including the edge to b18.
RANKS = {
    "f12": [(1, 1, 24), (4, 2, 22), (11, 3, 18), (25, 1, 29)],
    "f22": [(1, 0, 12)],
    "f34": [(3, 6, 16)],
    "f42": [(1, "padding", 2)],
    "f45": [(13, 3, 14)],
    "f78": [(6, 0, 7), (9, 0, 14)],
    "f111": [(3, 2, 7)],
    "f112": [(3, 3, 7)],
    "f113": [(3, 3, 10)],
    "f116": [(5, 1, 13)],
    "f120": [(3, 0, 17)],
    "f121": [(5, 0, 19), (17, 2, 23)],
    "f122": [(1, 5, 24)],
    "f123": [(3, 1, 4), (6, 1, 7), (12, 1, 17), (15, 8, 16)],
}


def control(blocks):
    graph = {}
    for block in blocks:
        t = block["term"]
        require(t["op"] in ("ret", "branch", "jump"), "unexpected pass terminator")
        graph[block["id"]] = ([t["target"]] if t["op"] == "jump" else
            [t[k]["target"] for k in ("then", "else")] if t["op"] == "branch" else [])
    require(len(graph) == len(blocks) and fragments._reachable(graph, "b0") == set(graph),
            "missing pass blocks")
    return graph


def components(graph, declarations):
    pending = dict(declarations)
    work = graph
    result = []
    while cycles := fragments._cycles(work):
        cut = set()
        for members in cycles:
            header = min(members, key=lambda key: int(key[1:]))
            require(header in pending, "unranked component " + header)
            index, edges = pending.pop(header)
            require(edges and all(a in members and b in members and b in work[a] for a, b in edges),
                    "missing strict transfer")
            result.append({"header": header, "index": index, "members": members, "strict": sorted(edges)})
            cut.update(edges)
        work = {a: [b for b in targets if (a, b) not in cut] for a, targets in work.items()}
    require(not pending, "unseen rank declarations")
    return result


def ranks(name, graph):
    table = {}
    for header, index, source in RANKS.get(name, ()):
        edges = {(f"b{source}", f"b{header}")}
        if name == "f120":
            edges.add(("b17", "b18"))
        table[f"b{header}"] = index, edges
    return components(graph, table)


def signatures(functions):
    result = {}
    for name in sorted(set(BODIES) | PREREQUISITES):
        f = functions[int(name[1:])]
        require(f["name"] == name and f["returns"] == ["u64"], "unexpected function")
        result[name] = tuple(p["type"] for p in f["params"])
        require(set(result[name]) <= {"readbuf", "mutbuf", "bool", "u64"}, "unreviewed pass argument")
    return {**scan.SIGNATURES, **result}


def descriptors(types):
    # All pass parameters keep all descriptors throughout every block. The
    # first of two mutable descriptors denotes output. The last denotes the
    # full workspace. f26/f36 are also used with the smaller output loan.
    mutable = types.count("mutbuf")
    require(mutable <= 2 and types.count("readbuf") <= 1, "invalid pass descriptors")
    result = []
    for typ in types:
        if typ == "readbuf":
            result.append(0)
        elif typ == "mutbuf":
            result.append(2 if mutable == 2 else 4)
            mutable -= 1
    return result


def same_loan(pair, words, k):
    return z.And(pair[0] == words[k], pair[1] == words[k + 1])


def interface(name, flat, words, sig):
    types = sig[name]
    loans = iter(descriptors(types))
    k, tests = 0, []
    for typ in types:
        if typ in ("mutbuf", "readbuf"):
            index = next(loans)
            matched = same_loan(flat[k:k + 2], words, index)
            if name in ("f26", "f36"):
                matched = z.Or(matched, same_loan(flat[k:k + 2], words, 2))
            tests.append(matched)
        elif typ == "bool":
            tests.append(z.ULE(flat[k], 1))
        k += scan.size(typ)
    require(k == len(flat), "wrong call width")
    if name == "f45":
        tests.append(z.ULE(flat[5], MAX_CHUNK))
    return z.And(*tests) if tests else z.BoolVal(True)


class PassStep(scan.Step):
    allow_xor = True

    def __init__(self, name, block, sig, *, bodies=BODIES):
        super().__init__(name, block["id"], bodies={**scan.BODIES, **bodies})
        self.sig = sig
        types = [p["type"] for p in block["params"]]
        indices = descriptors(types)
        # f110's existing scanner entry places a bool before its loan.
        if name == "f110" and block["id"] == "b0":
            require(tuple(types) == ("bool", "mutbuf", "u64"), "unexpected f110 entry")
            self.loans = {block["params"][1]["name"]: 4}
            return
        require(indices == descriptors(sig[name]) and all(t in ("readbuf", "mutbuf") for t in types[:len(indices)])
                and set(types[len(indices):]) <= {"u64", "bool"}, "changed descriptor order")
        self.loans = {p["name"]: k for p, k in zip(block["params"], indices)}

    def descriptor(self, param, write):
        k = self.loans[param]
        require(not (write and k == 0), "write to read-only buffer")
        return k

    def check_call(self, target, width):
        require(target in {**scan.GRAPH, **GRAPH}[self.name] and width == sum(map(scan.size, self.sig[target])),
                "invalid pass target or ABI")

    def contract(self, target, args, words):
        self.check_call(target, len(args))
        return interface(target, args, words, self.sig)


def scalars(name, flat, sig):
    return flat[2 * len(descriptors(sig[name])):]


def invariant(name, block, flat, words, sig, loops, entry_count):
    ts = tuple(p["type"] for p in block["params"])
    args = scalars(name, flat, sig)
    key = block["id"]
    checks = [same_loan(flat[i * 2:i * 2 + 2], words, k) for i, k in enumerate(descriptors(ts))]
    checks.extend(z.ULE(arg, 1) for arg, typ in zip(args, ts[len(descriptors(ts)):], strict=True) if typ == "bool")
    for loop in loops:
        if key not in loop["members"] or loop["index"] == "padding":
            continue
        index = args[loop["index"]]
        if name == "f120":
            if key in {"b8", "b11", "b13", "b15", "b17"}:
                checks.append(z.ULT(index, 128))
            if key == "b9":
                checks.append(z.Implies(args[1] == 0, z.ULT(index, 128)))
        elif key != loop["header"]:
            checks.append(z.ULT(index, MASK))
    if name == "f45" and key not in ("b1", "b3", "b16"):
        checks.extend([args[1] == entry_count, z.ULE(entry_count, MAX_CHUNK)])
        if key != "b0":
            checks.append(entry_count != 0)
    return z.And(*checks) if checks else z.BoolVal(True)


def progress(loops, src, dst, before, after):
    for loop in loops:
        if loop["index"] != "padding" and src in loop["members"] and dst in loop["members"]:
            index = loop["index"]
            a, b = before[index], after[index]
            yield z.UGT(b, a) if (src, dst) in loop["strict"] else b == a


def domain(words):
    tests = [words[5] == EXTENT]
    for i in (0, 2, 4):
        p, n = words[i:i + 2]
        tests.extend([z.ULE(n, EXTENT), z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p)))])
        for j in range(0, i, 2):
            q, m = words[j:j + 2]
            tests.append(z.Or(n == 0, m == 0, z.ULE(p + n, q), z.ULE(q + m, p)))
    return tests


def read_body(name, obj, image):
    return scan.read_body(name, obj, image, bodies=BODIES, targets=GRAPH[name])


def prove_body(fn, inputs, words, sig, queries, *, parser=None):
    # The parser profile has its own body inventory and rank invariants.
    # Its step checks do not assume the separate pass frame summaries.
    bodies = BODIES if parser is None else parser.BODIES
    targets = GRAPH if parser is None else parser.GRAPH
    StepType = PassStep if parser is None else parser.ParserStep
    loop_inventory = ranks if parser is None else parser.ranks
    live_in = invariant if parser is None else parser.invariant
    edge_checks = progress if parser is None else parser.progress
    name, blocks = fn["name"], fn["blocks"]
    code, calls, starts, span = inputs
    width = max((8 * sum(map(scan.size, sig[k])) for k in targets[name] if k != "memset"), default=0)
    slots = scan.frame_slots(fn, starts[0], code, bodies=bodies, signatures=sig, outgoing_bytes=width)
    graph = control(blocks)
    loops = loop_inventory(name, graph)
    by_key = {b["id"]: b for b in blocks}
    dest = {pc: (b["id"], [off for p in b["params"] for off in slots[p["name"]]])
            for pc, b in zip(starts, blocks, strict=True)}
    rows, all_calls, recursion = {}, [], []
    entry_count = z.BitVec("f45_entry_count", 64)
    for block, start, end in zip(blocks, starts, starts[1:] + [max(calls)], strict=True):
        key = block["id"]
        label = name + "_" + key
        step = StepType(name, block, sig)
        flat = [z.BitVec(f"{label}_arg_{i}", 64) for i in range(len(dest[start][1]))]
        frame = dict(zip(dest[start][1], flat, strict=True))
        inv = live_in(name, block, flat, words, sig, loops, entry_count)
        if key == "b0":
            entry = domain(words) + [interface(name, flat, words, sig)]
            if name == "f45":
                entry.append(entry_count == flat[5])
            queries.prove(name + "_entry", entry, z.Not(inv))
        memory = byte_array(label + "_bytes")
        events, expected, after, problems = scan.source_step(
            step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
        if parser is None:
            prove_effects(step, block, flat, memory, after, events, expected, words, inv, queries)
        actual, trace, issues = caller.machine_step(code, calls, start, end, frame, memory, events, dest, words, scanner=step)
        require(set(expected) == set(actual) and set(graph[key]) == set(expected) - {"return"},
                "pass targets differ")
        problems.extend(issues)
        problems.append(step.live != z.Or(*[row[0] for row in actual.values()]))
        for pc_event, event, path in zip(trace, events, step.call_paths, strict=True):
            target, args = event[:2]
            if target == name:
                require(name == "f45" and key == "b10", "unreviewed recursion")
                recursion.append(pc_event["pc"])
                problems.append(z.And(path, z.Or(entry_count == 0, args[5] != entry_count - 1,
                                                z.UGE(args[5], entry_count))))
        for target, (guard, args) in expected.items():
            path, values, final_memory = actual[target]
            problems.append(path != guard)
            checks = [final_memory == after, *(a == b for a, b in zip(args, values, strict=True))]
            if target != "return":
                checks.append(live_in(name, by_key[target], values, words, sig, loops, entry_count))
                checks.extend(edge_checks(loops, key, target, scalars(name, flat, sig), scalars(name, values, sig)))
            problems.append(z.And(path, z.Not(z.And(*checks))))
        queries.prove(label + "_exists", domain(words), inv, "sat")
        queries.prove(label + "_step", domain(words) + [inv], z.Or(*problems))
        all_calls.extend(event["target"] for event in trace)
        rows[key] = {"interval": [start, end], "events": trace, "targets": list(expected),
                     "trap_guards": step.guards, "selects": step.diamonds}
    require(len(recursion) == int(name == "f45") and set(all_calls) == targets[name]
            and sum(r["selects"] for r in rows.values()) == bodies[name][7], "missing calls or selections")
    return {"blocks": rows, "ranks": loops, "recursive_sites": recursion,
            "internal_instructions": len(code), "source_operations": sum(len(b["ops"]) for b in blocks),
            "targets": dict(Counter(all_calls)), "linked_span_sha256": span}


def byte(memory, w, off):
    return z.Select(memory, w + off)


def padding(memory, w):
    return -z.Extract(2, 0, byte(memory, w, 56))


def helper_effects(checked, queries):
    """Prove every leaf frame fact directly on the pinned Core semantics."""
    for name in sorted(LEAVES):
        fn, blocks, _, closure = compiler.buffer_reference(checked, name, compiler.FOREIGN)
        t = caller._Theory(z, 30000, widths=caller.WIDTHS_V2)
        t.arguments(fn)
        p, n = t.words[:2]
        outcomes = t.reference(fn, blocks, EXTENT, internal=closure)
        covered, abort, value, memory = t.merge(outcomes)
        cond = [z.ULE(n, EXTENT), z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p)))]
        if name in ("f35", "f44"):
            cond.append(n == EXTENT)
            good = z.And(*[byte(memory, p, k) == byte(t.memory, p, k) for k in (48, 432)])
        elif name in ("f37", "f39"):
            offset = t.words[2]
            width = caller.PROVED[name]
            result, _ = caller.word_effect(name, t.memory, p, offset, None, t.bv)
            good = z.And(memory == t.memory, z.UGE(n, width), z.ULE(offset, n - width), value == result)
        else:
            width = 8 if name == "f36" else 4
            q = z.BitVec("arbitrary_frame_byte", 64, ctx=t.ctx)
            hit = z.And(z.ULT(q - p, n), z.ULT(q - p - t.words[2], width))
            good = z.Or(hit, z.Select(memory, q) == z.Select(t.memory, q))
        queries.prove(name + "_frame", cond, z.Or(z.Not(covered), z.And(z.Not(abort), z.Not(good))))

    # f25 has two disjoint loans. Derive the normal-return update at the
    # low three bits of the cursor, even if its full 32-bit value wraps.
    functions = checked.as_dict()["functions"]
    pair = {f["name"]: (f, {b["id"]: b for b in f["blocks"]}) for f in functions
            if f["name"] in ("f25", "f38", "f39")}
    fn, blocks = pair["f25"]
    t = caller._Theory(z, 30000, widths=caller.WIDTHS_V2)
    t.arguments(fn)
    p, n, w, m = t.words[:4]
    covered, abort, _, output = t.merge(t.reference(fn, blocks, EXTENT, internal=pair))
    cond = [m == EXTENT, w != 0, z.UGE(w + m, w), z.ULE(n, EXTENT),
            z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p), z.Or(z.ULE(p + n, w), z.ULE(w + m, p))))]
    disabled = byte(t.memory, w, 48) == 0
    good = z.If(disabled, z.And(z.Not(abort), output == t.memory),
                z.Or(abort, padding(output, w) == padding(t.memory, w) - 1))
    queries.prove("f25_padding", cond, z.Or(z.Not(covered), z.Not(good)))


def extra(name, key, args, memory, w):
    """Additional pass invariants needed only for progress and frame facts."""
    checks = []
    if name in ("f42", "f79") or (name in ("f41", "f123") and key not in ("b0", "b1")):
        checks.append(byte(memory, w, 48) != 0)
    if name == "f42" and key == "b2":
        checks.append(padding(memory, w) != 0)
    if name == "f12" and args:
        checks.append(z.ULE(args[0], 255))
        if key in {"b5", "b7", "b8", "b9", "b11", "b12", "b13", "b14", "b17", "b18", "b19", "b22"}:
            checks.append(z.ULT(args[2], 255))
    if name == "f21" and key in ("b2", "b3"):
        checks.append(z.ULT(args[2], 12000))
    if name == "f116":
        if key in ("b5", "b6", "b9", "b13"):
            checks.append(z.ULT(args[0], 2048))
        if key in ("b8", "b11"):
            checks.extend([z.UGE(args[0], 955152), z.ULE(args[0], 1004280)])
    if name == "f118" and key == "b8":
        checks.append(z.ULT(args[0], 256))
    if name == "f121" and key == "b9":
        checks.append(args[1] & 15 == 0)
    if name == "f122":
        # An attempt at row 794 has a failing initial f37 read, prior
        # to any workspace update or continuation in the caller.
        checks.extend([z.UGE(args[0], 1010448), z.ULE(args[0], 1048560 if key == "b0" else EXTENT - 32)])
    if name == "f123" and key in ("b3", "b4"):
        checks.append(z.ULE(args[1], 794))
    return z.And(*checks) if checks else z.BoolVal(True)


def prove_effects(step, block, flat, memory, after, events, expected, words, inv, queries):
    # These additional implications are separate from the step relation.
    # Never assume a call returns. At a normal continuation, only use
    # already checked facts. Require the next precondition BEFORE adding
    # any fact supplied by that next call.
    name, key, sig = step.name, step.key, step.sig
    w = words[4]
    args = scalars(name, flat, sig)
    state = extra(name, key, args, memory, w)
    prefix, bad = z.BoolVal(True), []
    if key == "b0" and name not in ("f42", "f79", "f122"):
        require(z.is_true(state), "unreviewed pass entry restriction")
    for live, op, p, n, index in step.accesses:
        if op == "store8":
            for k in (48, 432):
                bad.append(z.And(live, p + index == w + k))
    for event, live in zip(events, step.call_paths, strict=True):
        target, incoming, value, initial, final = event
        pre = extra(target, "b0", scalars(target, incoming, sig), initial, w)
        bad.append(z.And(live, prefix, z.Not(pre)))
        if target in ("f36", "f38", "f26"):
            width = 8 if target == "f36" else 4
            p, n, off = incoming[:3]
            for k in (48, 432):
                touched = z.And(z.ULT(w + k - p, n), z.ULT(w + k - p - off, width))
                bad.append(z.And(live, prefix, touched))
        post = [byte(initial, w, k) == byte(final, w, k) for k in (48, 432)]
        if target == "f37" and name == "f122" and key == "b0":
            post.append(z.ULE(incoming[2], EXTENT - 8))
        if target == "f122":
            post.append(z.ULE(incoming[4], EXTENT - 32))
        if name == "f42":
            if target == "f39":
                require(key == "b1", "misplaced padding read")
                post.extend([value == caller.word_effect("f39", initial, w, incoming[2], None, bv)[0],
                             initial == final])
            else:
                require(target == "f25" and key == "b2", "unexpected padding update")
                post.append(padding(final, w) == padding(initial, w) - 1)
        prefix = z.And(prefix, *post)
    for target, (guard, outgoing) in expected.items():
        if name == "f122" and key == "b0":
            require(target == "b1", "f122 must first pass the row check")
            bad.append(z.And(prefix, guard, z.UGT(args[0], EXTENT - 32)))
        if target == "return":
            continue
        checks = [extra(name, target, scalars(name, outgoing, sig), after, w)]
        if name == "f42" and key in ("b1", "b2") and target in ("b1", "b2"):
            a, b = padding(memory, w), padding(after, w)
            checks.append(z.ULT(b, a) if key == "b2" else b == a)
        bad.append(z.And(prefix, guard, z.Not(z.And(*checks))))
    label = name + "_" + key
    assumptions = domain(words) + [inv, state]
    queries.prove(label + "_frame_exists", assumptions, z.BoolVal(True), "sat")
    queries.prove(label + "_frame", assumptions, z.Or(*bad, z.BoolVal(False)))


def scanner_frames(checked, words, sig, queries):
    """Retain the two protected bytes through scanner calls proved earlier."""
    functions = checked.as_dict()["functions"]
    for name in ("f32", "f33", "f110", "f31", "f30"):
        for block in functions[int(name[1:])]["blocks"]:
            step = PassStep(name, block, sig)
            size = sum(scan.size(p["type"]) for p in block["params"])
            flat = [z.BitVec(f"{name}_{block['id']}_arg_{i}", 64) for i in range(size)]
            inv = scan.invariant(name, block, flat, words)
            memory = byte_array(name + "_" + block["id"] + "_frame_bytes")
            events, edges, after, _ = scan.source_step(
                step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
            prove_effects(step, block, flat, memory, after, events, edges, words, inv, queries)


def nested_stack(sig, queries, *, parser=None):
    """Compose the frame offsets on every call edge under the f45 bound."""
    bodies = {**scan.BODIES, **BODIES, "f0": (0, 0, caller.FRAME, caller.INPUT, caller.OUTPUT)}
    graph = {**scan.GRAPH, **GRAPH, "f0": set(DIRECT.values()) | {"f27", "f30", "f110"}}
    leaves, reserved = LEAVES, RESERVED
    if parser is not None:
        bodies.update(parser.BODIES)
        graph.update({name: targets - {"memset"} for name, targets in parser.GRAPH.items()})
        graph["f0"].update({"f1", *caller.PROVED})
        leaves, reserved = parser.LEAVES, parser.RESERVED
    require(set(graph) == set(bodies) and {tuple(c) for c in fragments._cycles(
        {n: sorted(k for k in targets if k not in leaves) for n, targets in graph.items()})} == {("f45",)},
        "unexpected recursion")
    # A frame includes the saved RBP and the child's CALL return address.
    # Charge the deepest possible ordinary child even at count zero. This
    # overestimate requires no additional reasoning about path feasibility.
    cache = {}

    def needed(name, remaining):
        key = name, remaining
        if key not in cache:
            if name in leaves:
                cache[key] = 16384, [name]
            else:
                size, path = max((needed(child, remaining - int(child == name))
                                  for child in sorted(graph[name]) if child != name or remaining),
                                 default=(0, []))
                cache[key] = bodies[name][2] + 16 + size, [name] + path
        return cache[key]

    maximum, path = needed("f0", MAX_CHUNK)
    maximum += 80
    sp = z.BitVec("parent_rsp", 64)
    # Prove per-edge address bounds and alignment for arbitrary parent RSP.
    # The depth recurrence reserves enough space for every child. The
    # disjoint foreign data lies outside the entire reserved stack interval.
    for name in sorted(graph):
        checks = []
        frame, argv, result = bodies[name][2:5]
        rbp, incoming = sp - 8, sp - frame - 16
        checks.extend([z.UGE(sp, frame + 16), incoming & 15 == 8, z.ULT(incoming, rbp)])
        for child in sorted(graph[name]):
            width = 8 * sum(map(scan.size, sig[child]))
            vector, slot = rbp + argv, rbp + result
            checks.extend([slot != 0, vector != 0, z.UGE(slot, incoming + 8), z.UGE(slot + 8, slot),
                           z.ULE(slot + 8, vector), z.UGE(vector + width, vector), z.ULE(vector + width, rbp)])
        align = [z.UGE(sp, frame + 16), z.ULE(sp, MASK - 15), sp & 15 == 8]
        queries.prove(name + "_stack_layout", align, z.Not(z.And(*checks)))
    top = z.BitVec("entry_rsp", 64)
    valid = [z.UGE(top, reserved), z.ULE(top, MASK - 15), top & 15 == 8]
    queries.prove("pass_stack_exists", valid, z.BoolVal(True), "sat")
    queries.prove("pass_stack_reservation", valid,
                  z.Or(z.ULT(top, maximum), z.ULT(top - maximum, top - reserved), (top - 80) & 15 != 8))
    return {"reserved_bytes": reserved, "recursive_bound": MAX_CHUNK, "maximum_charged_bytes": maximum,
            "deepest_bound_path": path}


def active(memory, w):
    def at(k):
        return caller.word_effect("f39", memory, w, bv(k), None, bv)[0]
    return z.And(at(8) == 303, at(40) == 0)


def pending(memory, w):
    return z.If(active(memory, w), 256 - z.ZeroExt(1, byte(memory, w, 64)), z.BitVecVal(0, 9))


def retry(number, memory, w):
    return z.And(number == 0, byte(memory, w, 432) == 1)


def loop_state(key, flat, memory, w):
    number = flat[6]
    if key == "b29":
        return caller.word_effect("f39", memory, w, bv(8), None, bv)[0] == 303
    if key == "b30":
        return (flat[7] != 0) == active(memory, w)
    if key == "b31":
        return active(memory, w)
    if key == "b59":
        return number == 0
    if key == "b60":
        return (flat[7] != 0) == retry(number, memory, w)
    if key == "b61":
        return retry(number, memory, w)
    return z.BoolVal(True)


def loop_contract(before, after, w, number):
    # Open hypotheses ONLY. Both have independent witnesses to their
    # necessity under arbitrary f1 effects in the caller abstraction.
    no_reset = z.Implies(number == 0, z.Implies(byte(before, w, 432) != 1, byte(after, w, 432) != 1))
    more = z.Implies(active(after, w), z.UGT(byte(after, w, 64), byte(before, w, 64)))
    return no_reset, more


def caller_ranks(checked, caller_shape, scanner_shape, words, sig, queries):
    blocks = checked.as_dict()["functions"][0]["blocks"]
    graph, layout = control(blocks), caller.layout(blocks)
    outer, inner = components(graph, {"b7": ("pass_and_retry", {("b61", "b7"), ("b62", "b7")}),
                                       "b28": ("pending_functions", {("b31", "b28")})})
    require(set(inner["members"]) == {"b28", "b29", "b30", "b31"}, "unexpected parser loop")
    w = words[4]
    joined, open_sites = [], []
    pending_sites = {event["pc"]: (key, event["target"])
                     for key, block in caller_shape["blocks"].items()
                     for event in block["events"] if event["kind"] == "open"}
    require(len(pending_sites) == caller_shape["conditional_sites"] == 24, "ambiguous caller sites")
    for site in scanner_shape["caller_sites"]:
        require(pending_sites.pop(site["pc"], None) == (site["block"], site["target"]), "scanner site changed")
    for block in blocks:
        key = block["id"]
        if key not in outer["members"] and key != "b9":
            continue
        env, _, inv = caller.block_input(block, words, layout)
        flat = scan.flatten([env[p["name"]] for p in block["params"]])
        memory = byte_array("rank_" + key + "_bytes")
        events, edges, final, _ = caller.source_step(block, env, memory, words)
        conditions = domain(words) + [inv]
        checks = []
        if key != "b9":
            conditions.append(loop_state(key, flat, memory, w))
        records = caller_shape["blocks"][key]["events"]
        for event, row in zip(events, records, strict=True):
            target, args, _, before, after = event
            require(row["target"] == target, "caller event changed")
            if target == "f1" or DIRECT.get(key) == target:
                require(row["kind"] == "open" and pending_sites.pop(row["pc"], None) == (key, target)
                        and row["argument_words"] == len(args), "pass site changed")
            if target == "f1":
                require(key == "b31" and len(events) == 1, "unexpected f1 site")
                require(len(args) == 6, "unexpected parser ABI")
                queries.prove("f0_b31_f1_arguments", domain(words) + [inv],
                              z.Or(*[a != b for a, b in zip(args, words, strict=True)]))
                no_reset, more = loop_contract(before, after, w, flat[6])
                queries.prove("f1_stall_exists", conditions + [no_reset], z.And(after == before, z.Not(more)), "sat")
                queries.prove("f1_retry_reset_exists", conditions + [more], z.Not(no_reset), "sat")
                conditions.extend([no_reset, more])
                open_sites.append({"block": key, "pc": row["pc"], "target": target})
            elif DIRECT.get(key) == target:
                joined.append({"block": key, "pc": row["pc"], "target": target})
                queries.prove("f0_" + key + "_" + target + "_admitted", domain(words) + [inv],
                              z.Not(interface(target, args, words, sig)))
            if target in set(DIRECT.values()) | {"f30", "f27", "f110"}:
                # Checked frame property on every normal return. Scope of
                # b31's f1 is kept separate from all these proved summaries.
                conditions.append(byte(before, w, 432) == byte(after, w, 432))
        if key == "b9":
            continue
        for dst, (guard, values) in edges.items():
            if dst not in outer["members"]:
                continue
            a, b = flat[6], values[6]
            x, y = retry(a, memory, w), retry(b, final, w)
            strict = (key, dst) in outer["strict"]
            if strict:
                changed = z.And(b == a, x, z.Not(y)) if key == "b61" else z.And(b == a + 1, z.UGT(b, a))
            else:
                changed = z.And(b == a, z.Implies(y, x))
            result = [loop_state(dst, values, final, w), changed]
            if key in inner["members"] and dst in inner["members"]:
                before_rank, after_rank = pending(memory, w), pending(final, w)
                result.append(z.ULT(after_rank, before_rank) if (key, dst) in inner["strict"]
                              else after_rank == before_rank)
            checks.append(z.Implies(guard, z.And(*result)))
        queries.prove("f0_" + key + "_rank_exists", conditions, z.BoolVal(True), "sat")
        queries.prove("f0_" + key + "_rank", conditions, z.Not(z.And(*checks)))
    require(not pending_sites and {row["block"]: row["target"] for row in joined} == DIRECT
            and len(joined) == len(DIRECT)
            and len(open_sites) == 1 and Counter(row["target"] for row in joined + open_sites) ==
            scanner_shape["remaining_open_sites"], "wrong caller boundary")
    return {"caller_sites": joined, "open_sites": open_sites, "conditional_ranks": [outer, inner]}


def disabled_padding(checked, words, sig, queries):
    """Exhibit the excluded stall in the actual f42 body.

    With mode zero f25 returns without writing. A misaligned count leads
    back to the same b1 state. Neither of the real entry points permits it.
    """
    fn = checked.as_dict()["functions"][42]
    by_key = {b["id"]: b for b in fn["blocks"]}
    initial = byte_array("disabled_padding_memory")
    w = words[4]
    cond = domain(words) + [byte(initial, w, 48) == 0, byte(initial, w, 56) == 1]
    checks = []
    memory, incoming = initial, words[2:]
    for key, dst in (("b0", "b1"), ("b1", "b2"), ("b2", "b1")):
        block = by_key[key]
        step = PassStep("f42", block, sig)
        events, edges, output, faults = scan.source_step(
            step, block, scan.unpack(block["params"], incoming), memory, words, passes=step)
        require([event[0] for event in events] == {"b0": [], "b1": ["f39"], "b2": ["f25"]}[key],
                "unexpected padding call")
        checks.extend(z.Not(fault) for fault in faults)
        for target, args, value, before, after in events:
            if target == "f39":
                checks.append(args[2] == 56)
                cond.append(value == caller.word_effect(target, initial, w, bv(56), None, bv)[0])
            cond.append(after == before)
        guard, incoming = edges[dst]
        checks.extend([guard, output == initial, *(a == b for a, b in zip(incoming, words[2:], strict=True))])
        memory = output
    queries.prove("f42_disabled_stall_exists", cond, z.BoolVal(True), "sat")
    queries.prove("f42_disabled_stall", cond, z.Not(z.And(*checks)))


def verify(checked, obj, image, parent_shape, scanner_shape, queries):
    functions = checked.as_dict()["functions"]
    sig = signatures(functions)
    words, _ = scan.scanner_inputs()
    helper_effects(checked, queries)
    scanner_frames(checked, words, sig, queries)
    bodies = {}
    for name in BODIES:
        allowed = set(bodies) | PREREQUISITES | ({"f45"} if name == "f45" else set())
        require(GRAPH[name] <= allowed, "unproved or cyclic call graph")
        bodies[name] = prove_body(functions[int(name[1:])], read_body(name, obj, image), words, sig, queries)
    disabled_padding(checked, words, sig, queries)
    stack = nested_stack(sig, queries)
    result = caller_ranks(checked, parent_shape, scanner_shape, words, sig, queries)
    return {**result, "stack": stack, "functions": bodies,
            "internal_instructions": sum(r["internal_instructions"] for r in bodies.values()),
            "source_operations": sum(r["source_operations"] for r in bodies.values()),
            "blocks": sum(len(r["blocks"]) for r in bodies.values()),
            "ranked_components": sum(len(r["ranks"]) for r in bodies.values()),
            "call_sites": sum(sum(r["targets"].values()) for r in bodies.values())}


def run(output, expected_head, *, supplied, manifest, pin):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    scanner = scan.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin)
    raw = (output / "f0-calls.json").read_bytes()
    require(scanner["status"] == "scanner_closures_and_caller_sites_checked"
            and scanner["caller_report_sha256"] == digest(raw)
            and scanner["head"] == before["head"] and scanner["tree"] == before["tree"]
            and scanner["source_inventory_sha256"] == before["file_inventory_sha256"], "prerequisite changed")
    checked = caller.assemble_program((ROOT / fragments.SOURCE).read_text(encoding="ascii"))
    obj = fragments._bounded_original(output / "compiler.o", compiler.OBJECT_SHA256)
    image = fragments._bounded_original(output / "compiler.so", compiler.IMAGE_SHA256)
    queries = caller.Queries(output / "pass-queries")
    shape = verify(checked, obj, image, json.loads(raw)["shape"], scanner["shape"], queries)
    require(len(queries.results) == 1685 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete pass verification or changed checkout")
    result = {"schema": "hepta.hia.selfhost-pass-composition.v1",
              "status": "pass_closures_and_conditional_progress_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": digest(obj), "final_image_sha256": digest(image),
              "scanner_report_sha256": digest((output / "scanner.json").read_bytes()),
              "queries": queries.results, "shape": shape,
              "assumptions": ["live initialized data, exclusive mutable loans and 48 KiB disjoint caller stack",
                              *scanner["assumptions"][1:3]],
              "open_obligations": [
                  "f1 returns or aborts with matching behavior, preserving caller slots within the available stack",
                  "on a continuing parse, f1 strictly increases the unsigned byte at workspace offset 64",
                  "on pass zero f1 does not change byte 432 from a value other than 1 to 1"],
              "compiler_executed": False, "execution_authority_granted": False, "f1_proved": False,
              "f0_refinement_proved": False, "f0_loop_termination_proved": False,
              "whole_compiler_semantics_proved": False}
    fragments.write(output / "passes.json", result)
    return result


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
    print(json.dumps({"status": report["status"], "pass_queries_replayed": len(report["queries"]),
                      "blocks": shape["blocks"], "ranked_components": shape["ranked_components"],
                      "open_sites": shape["open_sites"], "f0_refinement_proved": False,
                      "f0_loop_termination_proved": False}))


if __name__ == "__main__":
    main()
