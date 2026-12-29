"""Original compiler progress at the remaining parser and caller cycles."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_parser as parser
from tools.qualify_hia_selfhost_parser import (
    MASK, EXTENT, bv, caller, checkout_identity, compiler, digest, fragments, passes, require, scan)


FILES = tuple(sorted(set(parser.FILES) | {"tools/qualify_hia_selfhost_progress.py",
    "tests/test_hia_selfhost_progress.py", "docs/HIA_SELFHOST_PROGRESS.md"}))
# Only the fields needed by an enclosing loop need preservation.
PROTECTED = {64, 96, 112, 392, 432}
FRAMES = {"f6": {64, 96, 392, 432}, "f3": {64, 392, 432}, "f11": {64, 432}, "f1": {432}}
COUNTERS = {"f6": 112, "f3": 96, "f1": 64}
HEADERS = {"f3": "b21", "f1": "b32", "f11": "b1"}
ENTRY = {"f3": "b24", "f1": "b35", "f11": "b4"}


def value(memory, w, field):
    if field in (64, 432):
        return z.ZeroExt(56, passes.byte(memory, w, field))
    return caller.word_effect("f37" if field == 392 else "f39", memory, w, bv(field), None, bv)[0]


def preserved(target, before, after, w):
    fields = FRAMES.get(target, PROTECTED)
    return z.And(*[value(before, w, k) == value(after, w, k) for k in sorted(fields)])


def advanced(name, start, after, w):
    active = value(after, w, 40) == 0
    return z.Implies(active, z.UGT(value(after, w, COUNTERS[name]), start))


def state(name, key, args, memory, w, entry):
    k = int(key[1:])
    tests = []
    cur = lambda field: value(memory, w, field)
    if name == "f6":
        if k in (0, 1, 2):
            tests.append(cur(112) == entry)
            if k == 2:
                tests.append(z.ULT(entry, 8192))
        else:
            tests.append(z.UGT(cur(112), entry))
        if k in (23, 24, 27, 28):
            tests.append(z.ULT(args[2 if k in (23, 24) else 1], 128))
        if k in (69, 70, 72, 73, 74, 75):
            tests.append(z.ULT(args[0], 2048))
        if k in (4, 5, 7, 8, 10, 11, 14, 15):
            tests.append(z.ULE(args[0], 0xffffffff))
        if k in (7, 8, 10, 12, 19, 21, 54, 58):
            index = 6 if k in (8, 58) else 7
            tests.append(z.Implies(args[index] != 0, z.ULT(args[5], 2048)))
    elif name == "f3":
        if k <= 20:
            tests.append(cur(96) == entry)
        else:
            tests.append(z.UGT(cur(96), entry))
        if k in (1, 2, 3, 4, 6, 7):
            valid = args[1] == entry
            if k != 1:
                valid = z.And(valid, z.ULT(entry, 256))
            tests.append(z.Implies(args[-1] == 0, valid) if k in (2, 4) else valid)
        if k in (9, 10, 12, 13, 15, 16, 18, 20):
            tests.extend([args[0] == entry, z.ULT(entry, 256)])
        if k in (7, 9, 10, 12, 13, 15, 16, 18, 20):
            row = args[2] if k == 7 else args[1]
            tests.extend([z.UGE(row, 45056), z.ULT(row, 1 << 48)])
        if k in (13, 15, 16, 18, 20):
            tests.append(z.ULE(args[2], 16))
        if k == 19:
            tests.append(cur(40) != 0)
        if k in (22, 24):
            tests.append(cur(40) == 0)
        if k == 23:
            tests.append(z.Implies(args[-1] != 0, cur(40) == 0))
    elif name == "f11":
        if k in (2, 3, 4):
            valid = z.ULT(cur(392), MASK)
            tests.append(z.Implies(args[-1] != 0, valid) if k == 3 else valid)
        if k in (14, 15):
            tests.append(z.ULE(args[10], 32000))
        if k in (17, 19):
            tests.append(z.ULT(args[10], 32000))
    elif name == "f1":
        tests.append(cur(64) == entry if k <= 4 else z.UGT(cur(64), entry))
        if k in (1, 2, 4):
            valid = args[0] == entry
            if k != 1:
                valid = z.And(valid, z.ULT(entry, 128))
            tests.append(z.Implies(args[-1] == 0, valid) if k == 2 else valid)
        if k in (5, 7, 9, 10, 12, 13, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32,
                 33, 34, 35, 36, 37):
            row = args[1] if k <= 18 else args[0]
            tests.extend([z.UGE(row, 4096), z.ULT(row, 45056)])
        if k == 34:
            tests.append(z.Implies(args[-1] != 0, cur(40) == 0))
        if k == 35:
            tests.append(cur(40) == 0)
    return z.And(*tests) if tests else z.BoolVal(True)


def check_loans(events, words, conditions, label, queries):
    # f26 and f36 admit either mutable loan in the parent proof. Bind
    # every use of a more specific word or frame summary here first.
    tests = [passes.same_loan(args[:2], words, 2 if target == "f26" else 4)
             for target, args, *_ in events if target == "f26" or target in caller.PROVED]
    if tests:
        queries.prove(label + "_loans", conditions, z.Not(z.And(*tests)))


def event_facts(name, key, events, w, done, conditions, queries):
    facts, obligations = [], []
    for j, (target, incoming, result, before, after) in enumerate(events):
        if target == "memset":
            continue
        if target in ("f59", "f54", "f5", "f55"):
            if target == "f59":
                pre = z.And(z.UGE(incoming[2], 45056), z.ULT(incoming[2], 1 << 48), z.ULE(incoming[3], 16))
            elif target == "f54":
                pre = z.Implies(incoming[5] != 0, z.ULT(incoming[4], 2048))
            elif target == "f5":
                pre = z.ULE(incoming[6], 1)
            else:
                pre = z.ULE(incoming[2], 0xffffffff)
            obligations.append(z.Implies(z.And(*facts), pre))
        if target in caller.PROVED:
            width = caller.PROVED[target]
            off = incoming[2]
            expected, output = caller.word_effect(target, before, w, off,
                                                   incoming[3] if len(incoming) == 4 else None, bv)
            facts.append(z.ULE(off, EXTENT - width))
            facts.append(result == expected)
            if (name, key, target) == ("f3", "b7", "f36"):
                queries.prove(f"f3_b7_row_{j}", conditions,
                              z.Or(z.ULT(off, 440), z.UGT(off, MASK - 8)))
                facts.append(preserved(target, before, after, w))
            else:
                facts.append(after == output)
        else:
            require(target in done, "unproved frame target " + target)
            facts.append(preserved(target, before, after, w))
            if target == "f68":
                facts.append(z.ULE(read64(after, w, 296), 0xffffffff))
            if target == "f9":
                facts.append(z.Implies(result != 0, z.ULT(incoming[2], 2048)))
            if target == "f2":
                facts.append(z.ULE(result, 16))
            if target in COUNTERS:
                prior = value(before, w, COUNTERS[target])
                facts.append(advanced(target, prior, after, w))
            if target == "f35":
                facts.append(z.Implies(incoming[2] & 0xffffffff != 0, value(after, w, 40) != 0))
            if target == "f117":
                facts.append(before == after)
            if target == "f8":
                facts.append(z.Implies(value(after, w, 40) == 0, z.ULT(incoming[2], 2048)))
    if obligations:
        queries.prove(f"{name}_{key}_inputs", conditions, z.Not(z.And(*obligations)))
    return facts


def progress_body(fn, words, sig, done, queries):
    name = fn["name"]
    w = words[4]
    loops = parser.ranks(name, passes.control(fn["blocks"]))
    outer = next((loop for loop in loops if loop["direction"] == "open"), None)
    if name in HEADERS:
        require(outer and outer["header"] == HEADERS[name] and outer["cut"]
                and all(src == ENTRY[name] for src, _ in outer["cut"]), "changed progress cuts")
    entry = z.BitVec(name + "_prior_count", 64)
    for block in fn["blocks"]:
        key = block["id"]
        label = name + "_" + key + "_progress"
        step = parser.ParserStep(name, block, sig)
        flat = [z.BitVec(f"{label}_{i}", 64) for i in range(sum(scan.size(p["type"]) for p in block["params"]))]
        inv = parser.invariant(name, block, flat, words, sig, loops, None)
        memory = caller.byte_array(label + "_bytes")
        args = passes.scalars(name, flat, sig)
        pre = state(name, key, args, memory, w, entry)
        conditions = passes.domain(words) + [inv]
        if key == "b0":
            initial = [] if name not in COUNTERS else [entry == value(memory, w, COUNTERS[name])]
            queries.prove(name + "_progress_entry", conditions + initial, z.Not(pre))
        events, edges, final, _ = scan.source_step(
            step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
        check_loans(events, words, conditions, label, queries)
        facts = event_facts(name, key, events, w, done, conditions + [pre], queries)
        checks = [preserved(name, memory, final, w)]
        for dst, (guard, outgoing) in edges.items():
            post = []
            if dst != "return":
                actual = passes.scalars(name, outgoing, sig)
                post.append(state(name, dst, actual, final, w, entry))
            elif name in COUNTERS:
                post.append(advanced(name, entry, final, w))
            if outer and key in outer["members"] and dst in outer["members"]:
                strict = (key, dst) in outer["cut"]
                if name == "f11":
                    measure = lambda m: value(m, w, 392)
                else:
                    pos = 96 if name == "f1" else 112
                    measure = lambda m: z.If(value(m, w, 40) == 0, value(m, w, pos), bv(MASK))
                relation = z.UGT if strict else z.UGE
                post.append(relation(measure(final), measure(memory)))
            checks.append(z.Implies(guard, z.And(*post)))
        queries.prove(label + "_exists", conditions, pre, "sat")
        queries.prove(label, conditions + [pre, *facts], z.Not(z.And(*checks)))


def helper_frames(checked, queries):
    for name in ("f15", "f35", "f44", "f55", "f91", "f36", "f38"):
        fn, blocks, _, closure = compiler.buffer_reference(checked, name, compiler.FOREIGN)
        t = caller._Theory(z, 30000, widths=caller.WIDTHS_V2)
        t.arguments(fn)
        p, n = t.words[:2]
        coverage, abort, result, output = t.merge(t.reference(fn, blocks, EXTENT, internal=closure))
        assumptions = [n == EXTENT, p != 0, z.UGE(p + n, p)]
        if name == "f55":
            assumptions.append(z.ULE(t.words[2], 0xffffffff))
        if name in ("f36", "f38"):
            good = z.ULE(t.words[2], EXTENT - caller.PROVED[name])
        else:
            k = z.BitVec("protected_position", 64, ctx=t.ctx)
            assumptions.append(z.Or(k == 64, k == 432, *[z.And(z.UGE(k, lo), z.ULT(k, hi))
                                  for lo, hi in ((96, 100), (112, 116), (392, 400), (296, 304), (400, 424))]))
            good = passes.byte(t.memory, p, k) == passes.byte(output, p, k)
            if name == "f35":
                error = caller.word_effect("f39", output, p, t.bv(40), None, t.bv)[0]
                good = z.And(good, result == 0, z.Implies(t.words[2] & 0xffffffff != 0, error != 0))
        queries.prove(name + "_progress_frame", assumptions,
                      z.Or(z.Not(coverage), z.And(z.Not(abort), z.Not(good))))


# Scalar restrictions used only when checking writes to progress counters.
def local(name, key, args, memory, w):
    tests = []
    k = int(key[1:])
    row = lambda x: z.And(z.UGE(x, 4096), z.ULT(x, 100000))
    if name == "f2" and k == 5:
        tests.append(z.ULE(args[0], 16))
    if name == "f2" and k not in (0, 5, 6, 13):
        tests.append(row(args[-2] if k in (3, 21) else args[-1]))
        tests.append(z.ULE(args[1], 16) if k in (1, 2, 3, 4, 24) else z.ULT(args[1], 16))
    if name == "f4" and k in (7, 8, 9, 10, 11, 12):
        tests.append(z.ULT(args[1], 16))
    if name == "f5":
        if k in (0, 1, 2, 3, 4, 6, 7):
            tests.append(z.ULE(args[0], 1))
        if k == 4:
            tests.append(z.Implies(args[-1] == 0, z.ULT(args[3], 1536)))
        if k == 6:
            tests.append(z.ULT(args[3], 1536))
    if name == "f8":
        if k in (2, 4, 5):
            tests.append(z.ULT(args[0], 2048))
        if k in (8, 10):
            tests.append(row(args[1]))
    if name == "f21" and k in (2, 3):
        tests.append(z.ULT(args[2], 12000))
    if name == "f54":
        if k == 0:
            tests.append(z.Implies(args[3] != 0, z.ULT(args[2], 2048)))
        if k == 2:
            tests.append(z.ULT(args[1], 2048))
        if k in (3, 6, 7, 10):
            tests.append(z.ULT(args[0], 2048))
    if name == "f59":
        if k not in (1, 18, 20, 21, 24, 27, 31, 35, 40):
            tests.append(z.And(z.UGE(args[0], 45056), z.ULT(args[0], 1 << 48)))
            tests.append(z.ULE(args[1], 16))
        if k in (6, 8, 9, 10, 12, 13, 14, 15):
            tests.append(z.ULT(args[2], 16))
        if k >= 23 and k not in (24, 27, 31, 35, 40):
            tests.append(z.ULT(args[2], 16))
        if k in (25, 28, 29, 30, 32, 33, 36, 37, 38, 39, 41):
            tests.append(z.ULE(args[3], 0xffffffff))
    if name == "f61":
        if k not in (1, 37, 39, 44):
            tests.append(z.ULT(args[0], 1536))
        if k in (18, 20, 22, 25, 26, 28, 30, 32, 34, 35, 36, 38, 41):
            tests.append(z.ULT(args[2], 16))
        if k == 45:
            tests.append(z.ULT(caller.word_effect("f37", memory, w, bv(384), None, bv)[0], 256))
    if name == "f63" and k == 2:
        tests.append(z.ULT(args[0], 2048))
    if name == "f64":
        if k in (3, 6):
            tests.append(z.ULT(args[0], 2048))
        if k == 4:
            tests.append(z.Implies(args[-1] == 0, z.ULT(args[0], 2048)))
    if name == "f95" and k in (19, 20, 22, 23):
        tests.append(z.ULT(args[3], 2048))
    if name == "f105" and k in (0, 2, 4, 5, 7, 9):
        tests.append(z.ULE(args[0], 0xffffffff))
    if name == "f106":
        if k == 0:
            tests.append(z.ULT(args[2], 2048))
        if k == 2:
            tests.append(z.ULT(args[2], 2048))
        if k in (3, 4, 6):
            tests.append(z.ULT(args[1 if k == 3 else 0], 2048))
    if name == "f68" and k == 11:
        tests.append(z.ULT(args[0], 3))
    if name == "f93":
        if k in (1, 2, 3, 4, 5, 7, 9, 10, 12, 13, 18):
            tests.append(row(args[0]))
        if k in (7, 9, 10, 12):
            tests.append(z.ULT(args[1], 3))
    if name == "f103" and k in (1, 4, 5, 6, 7, 9, 11, 12, 14, 18, 20, 21, 23, 24):
        tests.extend([row(args[0]), z.ULE(args[2], EXTENT) if k in (1, 4, 5, 6, 7, 24)
                      else z.ULT(args[2], EXTENT)])
    if name == "f114" and k == 10:
        tests.append(z.ULT(args[0], 128))
    if name == "f114" and k in (11, 12, 13, 14, 16):
        tests.append(row(args[1]))
    if name == "f116":
        if k in (5, 6, 9, 13):
            tests.append(z.ULT(args[0], 2048))
        if k in (8, 11):
            tests.extend([z.UGE(args[0], 955152), z.ULE(args[0], 1004280)])
    if name == "f118" and k == 8:
        tests.append(z.ULT(args[0], 256))
    return z.And(*tests) if tests else z.BoolVal(True)


def core_frame(checked, words, sig, queries):
    functions = checked.as_dict()["functions"]
    graph = {**scan.GRAPH, **passes.GRAPH, **parser.GRAPH}
    reached = fragments._reachable({name: targets & graph.keys() for name, targets in graph.items()}, "f1")
    w = words[4]
    k = z.BitVec("counter_byte", 64)
    protected = z.Or(k == 64, k == 432, *[z.And(z.UGE(k, lo), z.ULT(k, hi))
                     for lo, hi in ((96, 100), (112, 116), (392, 400))])
    related = {name: targets & graph.keys() for name, targets in graph.items()}
    first_word = fragments._reachable(related, "f68") - {"f68"}
    results = fragments._reachable(related, "f94") - {"f94"}
    for name in sorted(reached - FRAMES.keys()):
        fn = functions[int(name[1:])]
        loops = parser.ranks(name, passes.control(fn["blocks"])) if name in parser.BODIES else ()
        for block in fn["blocks"]:
            key = block["id"]
            label = name + "_" + key + "_preserve"
            step = (parser.ParserStep if name in parser.BODIES else passes.PassStep)(name, block, sig)
            flat = [z.BitVec(f"{label}_{i}", 64) for i in range(sum(scan.size(p["type"]) for p in block["params"]))]
            if name in scan.BODIES and name != "f27":
                inv = scan.invariant(name, block, flat, words)
            else:
                inv = parser.invariant(name, block, flat, words, sig, loops, z.BitVec("frame_chunk", 64))
            memory = caller.byte_array(label + "_bytes")
            args = passes.scalars(name, flat, sig)
            pre = local(name, key, args, memory, w)
            selected = z.Or(protected,
                            z.And(name in first_word, z.UGE(k, 296), z.ULT(k, 304)),
                            z.And(name in results, z.UGE(k, 400), z.ULT(k, 424)))
            conditions = passes.domain(words) + [inv, pre, selected]
            if key == "b0" and name not in ("f5", "f59", "f61", "f54", "f105", "f106"):
                require(z.is_true(pre), "unreviewed precondition")
            events, edges, final, _ = scan.source_step(
                step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
            facts, checks = [], []
            for live, op, p, n, index in step.accesses:
                if op == "store8":
                    checks.append(z.Implies(live, p + index != w + k))
            for event, active in zip(events, step.call_paths, strict=True):
                target, incoming, result, initial, after = event
                require(target not in FRAMES, "unexpected higher-level call")
                if target in ("f26", "f36", "f38"):
                    width = 8 if target == "f36" else 4
                    ptr, size, off = incoming[:3]
                    touches = z.And(z.ULT(w + k - ptr, size), z.ULT(w + k - ptr - off, width))
                    checks.append(z.Implies(active, z.Not(touches)))
                if target == "f106":
                    checks.append(z.ULT(incoming[4], 2048))
                if target == "f9":
                    facts.append(z.Implies(result != 0, z.ULT(incoming[2], 2048)))
                if target == "f67":
                    facts.append(z.Implies(result != 0, incoming[0] != 0))
                if target == "f35":
                    facts.append(result == 0)
                if target == "f8":
                    facts.append(z.Implies(value(after, w, 40) == 0, z.ULT(incoming[2], 2048)))
                if name == "f95" and key == "b17" and target == "f39":
                    facts.append(result == value(initial, w, 40))
                if target == "f55":
                    checks.append(z.ULE(incoming[2], 0xffffffff))
                if target == "f61":
                    checks.append(z.ULT(incoming[2], 1536))
                if target == "f39":
                    facts.append(z.ULE(result, 0xffffffff))
                if name == "f61" and key == "b42" and target == "f37":
                    facts += [initial == after, result == caller.word_effect("f37", initial, w, incoming[2], None, bv)[0]]
                if name == "f61" and key == "b45" and target == "f37" and not facts:
                    facts += [initial == after, result == caller.word_effect("f37", initial, w, incoming[2], None, bv)[0]]
                if name == "f103" and key == "b7" and target == "f37":
                    facts.append(z.ULE(incoming[2], EXTENT - 8))
            for dst, (guard, outgoing) in edges.items():
                if dst == "return" and name == "f2":
                    checks.append(z.ULE(outgoing[0], 16))
                if dst != "return":
                    actual = passes.scalars(name, outgoing, sig)
                    post = local(name, dst, actual, final, w)
                    if not z.is_true(post):
                        checks.append(z.Implies(guard, post))
            if name == "f59" and key == "b23":
                require(events[0][0] == "f37", "changed parameter lookup")
                _, incoming, row, initial, first = events[0]
                live, _, ptr, _, pos = next(r for r in step.accesses if r[1] == "store8")
                lookup = caller.word_effect("f37", initial, w, incoming[2], None, bv)[0]
                witness = z.And(z.ULE(incoming[2], EXTENT - 8), row == lookup, first == initial,
                                live, k == 64, ptr + pos == w + k)
                queries.prove("f59_unbounded_parameter_exists", conditions + facts, witness, "sat")
                facts.append(z.ULE(row, 0xffffffff))
            if name == "f94" and key == "b15":
                facts.append(z.ULT(args[1], 3))
            if checks:
                queries.prove(label + "_exists", conditions, z.BoolVal(True), "sat")
                queries.prove(label, conditions + facts, z.Not(z.And(*checks)))
    return reached


def read64(memory, w, off):
    return caller.word_effect("f37", memory, w, bv(off), None, bv)[0]


def small_inputs(checked, words, sig, queries):
    functions = checked.as_dict()["functions"]
    w = words[4]
    for name in ("f8", "f9", "f67", "f116", "f27", "f68"):
        fn = functions[int(name[1:])]
        for block in fn["blocks"]:
            key = block["id"]
            if name in ("f8", "f9", "f27") and key not in ("b0", "b1"):
                continue
            label = name + "_" + key + "_small"
            step = (parser.ParserStep if name in parser.BODIES else passes.PassStep)(name, block, sig)
            flat = [z.BitVec(f"{label}_{i}", 64) for i in range(sum(scan.size(p["type"]) for p in block["params"]))]
            inv = parser.invariant(name, block, flat, words, sig, (), None)
            memory = caller.byte_array(label + "_bytes")
            args = passes.scalars(name, flat, sig)
            pre = passes.domain(words) + [inv]
            if name in ("f8", "f9") and key == "b0":
                pre.append(z.UGE(args[0], 2048))
            if name == "f67":
                pre.append(args[0] == 0)
            if name == "f27":
                pre.append(args[0] == 256)
            if name == "f68" and key != "b0":
                pre.append(z.ULE(read64(memory, w, 296), 0xffffffff))
                if key == "b11":
                    pre.append(z.ULT(args[0], 3))
            if name == "f116" and key == "b11":
                pre.append(z.ULE(args[1], 0xffffffff))
            events, edges, final, _ = scan.source_step(
                step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
            if name == "f68":
                check_loans(events, words, [inv], label, queries)
            facts, checks = [], []
            for target, incoming, result, before, after in events:
                if target == "f35":
                    facts += [result == 0, z.Implies(incoming[2] & 0xffffffff != 0, value(after, w, 40) != 0)]
                if target in ("f39", "f116"):
                    facts.append(z.ULE(result, 0xffffffff))
                if target == "f27":
                    facts.append(z.Implies(incoming[4] == 256, z.ULE(result, 0xffffffff)))
                if name == "f68":
                    a, b = read64(before, w, 296), read64(after, w, 296)
                    if target == "f36":
                        offset = incoming[2]
                        checks.append(z.Or(offset == 296, z.ULE(offset, 288), z.UGE(offset, 304)))
                        facts.append(b == z.If(offset == 296, incoming[3], a))
                    else:
                        facts.append(a == b)
            if name in ("f8", "f9", "f27") and key == "b0":
                checks.append(edges["b1"][0])
                if name == "f27":
                    checks.append(edges["b1"][1][-1] == 256)
            elif name in ("f9", "f67"):
                checks.append(edges["return"][1][0] == 0)
            elif name == "f8":
                checks.append(value(final, w, 40) != 0)
            elif name == "f68":
                checks.append(z.ULE(read64(final, w, 296), 0xffffffff))
            elif "return" in edges:
                checks.append(z.ULE(edges["return"][1][0], 0xffffffff))
            if name == "f116" and "b11" in edges:
                checks.append(z.ULE(edges["b11"][1][-1], 0xffffffff))
            if checks:
                queries.prove(label + "_exists", pre, z.BoolVal(True), "sat")
                queries.prove(label, pre + facts, z.Not(z.And(*checks)))
    require(all(o["op"] not in {"buffer.store", "buffer.fill_range"} and
                (o["op"] != "call" or o["attrs"]["function"] == "f39")
                for b in functions[117]["blocks"] for o in b["ops"]), "unexpected f117 effect")


def result_state(key, args, memory, w):
    i = int(key[1:])
    if i not in (1, 2, 3, 4, 5, 7, 9, 10, 12, 13, 15, 16, 17, 20, 23, 24, 30, 31, 32):
        return z.BoolVal(True)
    pos = args[1]
    writing = i in (7, 9, 10, 12, 13, 15, 16, 17, 20, 23)
    tests = [z.ULT(pos, 3) if writing else z.ULE(pos, 3)]
    if i in (9, 10, 12, 13, 15):
        tests.append(z.ULE(args[2], 0xffffffff))
    if i == 32:
        tests.append(z.ULT(args[2], pos))
    count = pos + 1 if i in (16, 17, 20, 23) else pos
    for j in range(3):
        tests.append(z.Implies(z.UGT(count, j), z.ULE(read64(memory, w, 400 + 8 * j), 0xffffffff)))
    return z.And(*tests)


def result_slots(checked, words, sig, queries):
    fn = checked.as_dict()["functions"][94]
    w = words[4]
    for block in fn["blocks"]:
        key = block["id"]
        label = "f94_" + key + "_results"
        step = parser.ParserStep("f94", block, sig)
        flat = [z.BitVec(f"{label}_{i}", 64) for i in range(sum(scan.size(p["type"]) for p in block["params"]))]
        inv = parser.invariant("f94", block, flat, words, sig, (), None)
        memory = caller.byte_array(label + "_bytes")
        args = passes.scalars("f94", flat, sig)
        conditions = passes.domain(words) + [inv, result_state(key, args, memory, w)]
        events, edges, final, _ = scan.source_step(
            step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
        check_loans(events, words, [inv], label, queries)
        facts, checks = [], []
        for target, incoming, result, before, after in events:
            if target == "f27":
                facts.append(z.Implies(incoming[4] == 256, z.ULE(result, 0xffffffff)))
            if target == "f37" and key in ("b4", "b32"):
                facts.append(result == caller.word_effect(target, before, w, incoming[2], None, bv)[0])
                if key == "b4":
                    queries.prove("f94_unbounded_result_exists", conditions + facts, result == 5, "sat")
                    facts.append(z.ULE(result, 3))
            if target == "f105":
                # The index bound is established before applying the
                # callee's preservation fact.
                checks.append(z.Implies(z.And(*facts), z.ULE(incoming[2], 0xffffffff)))
            if target == "f36":
                require(key == "b15", "unexpected result store")
                checks.append(incoming[2] == 400 + 8 * args[1])
                for i in range(3):
                    off = 400 + 8 * i
                    facts.append(read64(after, w, off) ==
                                 z.If(incoming[2] == off, incoming[3], read64(before, w, off)))
            else:
                facts.extend(read64(after, w, off) == read64(before, w, off) for off in (400, 408, 416))
        for dst, (guard, outgoing) in edges.items():
            if dst != "return":
                actual = passes.scalars("f94", outgoing, sig)
                post = result_state(dst, actual, final, w)
                checks.append(z.Implies(z.And(guard, *facts), post))
        queries.prove(label + "_exists", conditions, z.BoolVal(True), "sat")
        queries.prove(label, conditions, z.Not(z.And(*checks)))


SITES = (("f59", "b23", 389221, 0xffffffff), ("f94", "b4", 511351, 3))


def sites(earlier):
    rows = []
    for name, key, pc, maximum in SITES:
        event = earlier["functions"][name]["blocks"][key]["events"][0]
        require(event == {"argument_words": 3, "kind": "verified", "pc": pc, "target": "f37"},
                "changed table lookup")
        rows.append({"function": name, "block": key, "pc": pc, "target": "f37", "maximum": maximum})
    return rows


def verify(checked, earlier, queries):
    require(earlier["entry_site"] == {"block": "b31", "pc": 17197, "target": "f1"}
            and earlier["ranked_components"] == 35
            and earlier["open_components"] == sorted([name, key] for name, key in HEADERS.items()),
            "changed parser progress obligations")
    dependencies = sites(earlier)
    functions = checked.as_dict()["functions"]
    sig = parser.signatures(functions)
    words, _ = scan.scanner_inputs()
    graph = {**scan.GRAPH, **passes.GRAPH, **parser.GRAPH}
    require({f["name"] for f in functions} == parser.LEAVES | graph.keys() | {"f0"},
            "changed function inventory")
    for target, parent in (("f5", "f3"), ("f59", "f3"), ("f61", "f5"), ("f54", "f6"),
                           ("f105", "f94"), ("f106", "f95")):
        require({name for name, targets in graph.items() if target in targets} == {parent},
                "unreviewed frame precondition")
    helper_frames(checked, queries)
    small_inputs(checked, words, sig, queries)
    result_slots(checked, words, sig, queries)
    reached = core_frame(checked, words, sig, queries)
    require(len(reached) == 96 and FRAMES.keys() <= reached
            and all(graph[name] <= reached | parser.LEAVES | {"memset"} for name in reached),
            "incomplete progress subtree")
    done = (reached - FRAMES.keys()) | parser.LEAVES
    for name in ("f6", "f3", "f11", "f1"):
        progress_body(functions[int(name[1:])], words, sig, done, queries)
        done.add(name)
    w = words[4]
    before, after = caller.byte_array("entry_memory"), caller.byte_array("return_memory")
    post = [preserved("f1", before, after, w), advanced("f1", value(before, w, 64), after, w)]
    required = passes.loop_contract(before, after, w, z.BitVec("pass_number", 64))
    queries.prove("f1_progress_exists", passes.domain(words) + post, passes.active(after, w), "sat")
    queries.prove("f1_caller_contract", passes.domain(words) + post, z.Not(z.And(*required)))
    return {"entry_site": earlier["entry_site"], "nonleaf_bodies": len(reached),
            "conditional_components": earlier["open_components"], "table_requirements": dependencies,
            "preserved_on_f1_return": [432], "f1_progress_if_no_error": 64}


def run(output, expected_head, *, supplied, manifest, pin):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    parent = parser.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin)
    require(parent["status"] == "parser_steps_and_line_cursor_checked"
            and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "parser checkout changed")
    checked = caller.assemble_program((ROOT / fragments.SOURCE).read_text(encoding="ascii"))
    queries = caller.Queries(output / "progress-queries")
    shape = verify(checked, parent["shape"], queries)
    require(len(queries.results) == 953 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete progress verification or changed checkout")
    result = {"schema": "hepta.hia.selfhost-progress.v1", "status": "conditional_parser_progress_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": parent["object_sha256"],
              "final_image_sha256": parent["final_image_sha256"],
              "parser_report_sha256": digest((output / "parser.json").read_bytes()),
              "queries": queries.results, "shape": shape, "assumptions": parent["assumptions"],
              "open_obligations": ["on normal return f59.b23 first f37 result fits unsigned 32 bits",
                                   "on normal return f94.b4 first f37 result is at most three"],
              "compiler_executed": False, "execution_authority_granted": False,
              "f1_steps_checked": True, "f1_termination_proved": False, "f0_refinement_proved": False,
              "f0_loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "progress.json", result)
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
    print(json.dumps({"status": report["status"], "progress_queries_replayed": len(report["queries"]),
                      "conditional_components": shape["conditional_components"],
                      "table_requirements": shape["table_requirements"], "f1_termination_proved": False,
                      "f0_loop_termination_proved": False}))


if __name__ == "__main__":
    main()
