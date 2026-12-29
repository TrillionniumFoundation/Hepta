"""Induction over the original compiler workspace tables."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_progress as progress
from tools.qualify_hia_selfhost_progress import (
    MASK, EXTENT, bv, caller, checkout_identity, compiler, digest, fragments, parser, passes, require, scan)


FILES = tuple(sorted(set(progress.FILES) | {"tools/qualify_hia_selfhost_tables.py",
    "tests/test_hia_selfhost_tables.py", "docs/HIA_SELFHOST_TABLES.md"}))

WORD = 0xffffffff


def function_row(row, index):
    return z.And(z.ULT(index, 128), row == 4096 + 320 * index)


def block_row(row, index):
    return z.And(z.ULT(index, 1536), row == 45056 + 320 * index)


def current(memory, w):
    return z.ZeroExt(56, passes.byte(memory, w, 72))


def extra(name, key, args, memory, w, index):
    """The index is a ghost copy of the row number at construction."""
    k = int(key[1:])
    facts = []
    if name == "f1":
        if k in (5, 7, 9, 10, 12, 13, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26,
                 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37):
            facts.append(function_row(args[1] if k <= 18 else args[0], index))
    if name == "f2":
        if k not in (0, 5, 6, 13):
            facts.append(function_row(args[-2] if k in (3, 21) else args[-1], index))
        if k in (7, 9, 14, 15):
            facts.append(z.ULE(args[2], WORD))
    if name == "f3":
        if k in (4, 6):
            good = z.ULT(progress.value(memory, w, 80), 1536)
            facts.append(z.Implies(args[-1] == 0, good) if k == 4 else good)
        if k in (7, 9, 10, 12, 13, 15, 16, 18, 20):
            facts.append(block_row(args[2] if k == 7 else args[1], index))
    if name == "f8" and k in (8, 10):
        facts.append(function_row(args[1], index))
    if name == "f59" and k not in (1, 18, 20, 21, 24, 27, 31, 35, 40):
        facts.append(block_row(args[0], index))
    if name == "f93" and k in (1, 2, 3, 4, 5, 7, 9, 10, 12, 13, 18):
        facts += [function_row(args[0], index), z.ULE(args[1], 3)]
    if name == "f94" and k in (1, 2, 3, 4, 5, 7, 9, 10, 12, 13, 15, 16, 17, 20, 23, 24, 30, 31, 32):
        facts.append(function_row(args[0], index))
    if name == "f103" and k in (1, 4, 5, 6, 7, 9, 11, 12, 14, 18, 20, 21, 23, 24):
        facts.extend([function_row(args[0], index), z.ULE(args[1], 3)])
        if k in (5, 7, 9, 11, 12, 14, 18, 20, 21, 23):
            facts.append(z.ULT(args[2], args[1]))
        if k == 6:
            facts.append(z.Implies(args[-1] != 0, z.ULT(args[2], args[1])))
    if name == "f114" and k in (11, 12, 13, 14, 16):
        facts.append(function_row(args[1], index))
    if name == "f121":
        if k in (1, 2):
            facts.append(args[0] == 0)
        if k in (5, 6, 9, 11, 12, 16, 17, 18, 19, 20, 21, 23):
            facts.append(z.ULE(args[0], 795) if k in (5, 6) else z.ULT(args[0], 795))
        if k == 9:
            facts.append(args[1] == 1010448 + 48 * args[0])
    return z.And(*facts) if facts else z.BoolVal(True)


def next_index(name, key, args, memory, w, index):
    if (name, key) in {("f1", "b4"), ("f114", "b10")}:
        return args[0]
    if (name, key) == ("f3", "b6"):
        return progress.value(memory, w, 80)
    if (name, key) in {("f2", "b0"), ("f8", "b7"), ("f93", "b0"), ("f94", "b0"), ("f103", "b0")}:
        return current(memory, w)
    return index


def slot():
    row, parameter, address = z.BitVecs("slot_row slot_parameter slot_address", 64)
    arity = z.Bool("arity_slot")
    count = z.And(z.ULT(row, 128), address == 4096 + 320 * row + 184)
    identifier = z.And(z.ULT(row, 1536), z.ULT(parameter, 16),
                       address == 45056 + 320 * row + 32 + 16 * parameter)
    return address, arity, z.If(arity, count, identifier)


def reached(fn, name, block, flat, words, sig, memory):
    key, w = block["id"], words[4]
    args = passes.scalars(name, flat, sig)
    if name in scan.BODIES and name != "f27":
        return [scan.invariant(name, block, flat, words)]
    entry = z.BitVec(name + "_frame_chunk", 64)
    if name in passes.BODIES:
        loops = passes.ranks(name, passes.control(fn["blocks"]))
        return [passes.invariant(name, block, flat, words, sig, loops, entry),
                passes.extra(name, key, args, memory, w)]
    loops = parser.ranks(name, passes.control(fn["blocks"]))
    tests = [parser.invariant(name, block, flat, words, sig, loops, entry)]
    if name in progress.FRAMES:
        tests.append(progress.state(name, key, args, memory, w, entry))
    else:
        tests.append(progress.local(name, key, args, memory, w))
    if name == "f94":
        tests.append(progress.result_state(key, args, memory, w))
    return tests


def check_block(fn, block, words, sig, queries):
    name, key, w = fn["name"], block["id"], words[4]
    label = name + "_" + key + "_table"
    step = (parser.ParserStep if name in parser.BODIES else passes.PassStep)(name, block, sig)
    flat = [z.BitVec(f"{label}_{i}", 64) for i in range(sum(scan.size(p["type"]) for p in block["params"]))]
    args = passes.scalars(name, flat, sig)
    memory = caller.byte_array(label + "_memory")
    index = z.BitVec("saved_row_number", 64)
    address, arity, slot_range = slot()
    inv = reached(fn, name, block, flat, words, sig, memory)
    entry = extra(name, key, args, memory, w, index)
    require(key != "b0" or name == "f59" or z.is_true(entry), "unreviewed table entry assumption")
    pre = passes.domain(words) + inv + [slot_range, entry, z.ULT(current(memory, w), 128)]
    events, edges, final, _ = scan.source_step(
        step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
    facts, checks = [], []
    if (name, key) in {("f59", "b23"), ("f94", "b4"), ("f103", "b0")}:
        target, incoming, _, before, _ = events[0]
        require(target == "f37", "unexpected table reader")
        if name == "f59":
            actual = 45056 + 320 * index + 32 + 16 * args[2]
            bounds = z.And(z.ULT(index, 1536), z.ULT(args[2], 16))
        else:
            row = index if name == "f94" else current(memory, w)
            actual = 4096 + 320 * row + 184
            bounds = z.ULT(row, 128)
        # Prove membership before using any bound on the return value.
        queries.prove(label + "_lookup", pre, z.Or(before != memory, z.Not(bounds), incoming[2] != actual,
                                                   z.Not(passes.same_loan(incoming[:2], words, 4))))
    for live, op, p, n, offset in step.accesses:
        if op == "store8":
            checks.append(z.Implies(live, z.UGE(p + offset - w - address, 8)))
            if (name, key) != ("f1", "b4"):
                checks.append(z.Implies(live, p + offset != w + 72))
    if (name, key) == ("f1", "b4"):
        checks.append(z.ULT(current(events[0][3], w), 128))
    for j, ((target, incoming, result, before, after), active) in enumerate(zip(events, step.call_paths, strict=True)):
        if target == "f59":
            checks.append(block_row(incoming[2], index))
        if target == "f27":
            facts.append(z.Implies(incoming[4] == 256, z.ULE(result, WORD)))
            if (name, key) in (("f2", "b0"), ("f94", "b0")):
                facts.append(current(before, w) == current(after, w))
        if target == "f39":
            facts.append(z.ULE(result, WORD))
        if name == "f3" and key in ("b3", "b6") and target in ("f38", "f39"):
            val, mem = caller.word_effect(target, before, w, incoming[2],
                                          incoming[3] if len(incoming) == 4 else None, bv)
            facts.extend([result == val, after == mem])
        if name == "f121" and key == "b6" and target == "f37":
            facts.append(z.ULE(incoming[2], EXTENT - 8))
        if target == "f37" and j == 0:
            if (name, key) == ("f61", "b45"):
                facts.append(result == caller.word_effect(target, before, w, incoming[2], None, bv)[0])
            if (name, key) == ("f59", "b23"):
                facts.append(z.ULE(result, WORD))
            if (name, key) == ("f103", "b0"):
                facts.extend([z.ULE(result, 3), before == after])
        if target == "memset":
            ptr, _, count = incoming
            checks.append(z.Implies(active, z.And(z.UGE(ptr - w, 536576), z.ULE(count, EXTENT - (ptr - w)))))
        if target in ("f26", "f36", "f38"):
            width = 8 if target == "f36" else 4
            p, n, pos, data = incoming
            # Overlapping starts for widths m and 8 have displacement
            # in [1-m, 7]. The output loan is disjoint from workspace.
            invalid = z.ULT(pos - address + width - 1, width + 7)
            if target == "f36":
                allowed = z.And(pos == address, z.ULE(data, z.If(arity, bv(3), bv(WORD))))
                invalid = z.And(invalid, z.Not(allowed))
            required = z.Or(passes.same_loan([p, n], words, 2),
                            z.And(passes.same_loan([p, n], words, 4), z.UGE(72 - pos, width), z.Not(invalid)))
            checks.append(z.Implies(active, required))
    for dst, (guard, outgoing) in edges.items():
        if dst == "return":
            continue
        actual = passes.scalars(name, outgoing, sig)
        ghost = next_index(name, key, args, memory, w, index)
        post = extra(name, dst, actual, final, w, ghost)
        if not z.is_true(post):
            checks.append(z.Implies(guard, post))
    if checks:
        queries.prove(label + "_exists", pre, z.BoolVal(True), "sat")
        queries.prove(label, pre + facts, z.Not(z.And(*checks)))


def check_tables(checked, queries):
    functions = checked.as_dict()["functions"]
    sig = parser.signatures(functions)
    words, _ = scan.scanner_inputs()
    for fn in functions:
        name = fn["name"]
        if name == "f0" or name in parser.LEAVES:
            continue
        for block in fn["blocks"]:
            check_block(fn, block, words, sig, queries)


def helper_frames(checked, queries):
    for name in ("f15", "f35", "f44", "f55", "f91"):
        fn, blocks, _, closure = compiler.buffer_reference(checked, name, compiler.FOREIGN)
        t = caller._Theory(z, 30000, widths=caller.WIDTHS_V2)
        t.arguments(fn)
        p, n = t.words[:2]
        coverage, abort, _, output = t.merge(t.reference(fn, blocks, EXTENT, internal=closure))
        k = z.BitVec("table_position", 64, ctx=t.ctx)
        assumptions = [n == EXTENT, p != 0, z.UGE(p + n, p),
                       z.Or(k == 72, z.And(z.UGE(k, 4096), z.ULT(k, 536576)))]
        if name == "f55":
            assumptions.append(z.ULE(t.words[2], WORD))
        modified = passes.byte(t.memory, p, k) != passes.byte(output, p, k)
        queries.prove(name + "_table_frame", assumptions,
                      z.Or(z.Not(coverage), z.And(z.Not(abort), modified)))


def caller_frames(checked, queries):
    blocks = checked.as_dict()["functions"][0]["blocks"]
    words, _ = scan.scanner_inputs()
    layout, w = caller.layout(blocks), words[4]
    k = z.BitVec("table_position", 64)
    for block in blocks:
        label = "f0_" + block["id"] + "_table"
        env, _, inv = caller.block_input(block, words, layout)
        memory = caller.byte_array(label + "_memory")
        events, _, final, _ = caller.source_step(block, env, memory, words)
        checks = []

        def unchanged(left, right):
            checks.append(passes.byte(left, w, k) == passes.byte(right, w, k))
            checks.append(z.Implies(z.ULT(current(left, w), 128), z.ULT(current(right, w), 128)))

        for target, _, _, before, after in events:
            # Each open call splits the caller into two independently
            # checked segments. It may change slots within the bounds.
            if target not in caller.PROVED and target != "memset":
                unchanged(memory, before)
                memory = after
        unchanged(memory, final)
        if not z.is_true(z.simplify(z.And(*checks))):
            pre = passes.domain(words) + [inv, z.UGE(k, 4096), z.ULT(k, 536576)]
            queries.prove(label + "_exists", pre, z.BoolVal(True), "sat")
            queries.prove(label, pre, z.Not(z.And(*checks)))


def slot_steps(queries):
    address, arity, valid = slot()
    words, _ = scan.scanner_inputs()
    w = words[4]
    pre = passes.domain(words) + [valid]
    limit = z.If(arity, bv(3), bv(WORD))
    read = lambda mem: caller.word_effect("f37", mem, w, address, None, bv)[0]
    initial = z.K(z.BitVecSort(64), z.BitVecVal(0, 8))
    queries.prove("zero_tables", pre, z.Or(z.UGT(read(initial), limit), z.UGE(current(initial, w), 128)))
    queries.prove("arity_slot_exists", pre, arity, "sat")
    queries.prove("parameter_slot_exists", pre, z.Not(arity), "sat")
    queries.prove("slots_in_workspace", pre, z.Or(z.ULT(address, 4096), z.UGT(address, 536576 - 8)))
    old = caller.byte_array("prior_slot_bytes")
    pos, data = z.BitVecs("write_position write_data", 64)
    i, j = z.BitVecs("write_byte slot_byte", 64)
    for width in (4, 8):
        separate = z.UGE(pos - address + width - 1, width + 7)
        queries.prove("separate_" + str(width) + "_byte_store",
                      [separate, z.ULT(i, width), z.ULT(j, 8)], pos + i == address + j)
    _, after = caller.word_effect("f36", old, w, address, data, bv)
    queries.prove("f36_aligned_slot_update", [z.ULE(data, limit)], z.UGT(read(after), limit))
    queries.prove("invalid_slot_exists", pre, z.UGT(read(old), limit), "sat")


def verify(checked, prior, queries):
    require(prior["entry_site"] == {"block": "b31", "pc": 17197, "target": "f1"}
            and prior["conditional_components"] == [["f1", "b32"], ["f11", "b1"], ["f3", "b21"]]
            and prior["table_requirements"] == [
                {"function": "f59", "block": "b23", "target": "f37", "pc": 389221, "maximum": WORD},
                {"function": "f94", "block": "b4", "target": "f37", "pc": 511351, "maximum": 3}],
            "changed table dependencies")
    functions = checked.as_dict()["functions"]
    bodies = scan.GRAPH.keys() | passes.GRAPH.keys() | parser.GRAPH.keys()
    require(len(bodies) == 115 and {fn["name"] for fn in functions} == bodies | parser.LEAVES | {"f0"},
            "incomplete table coverage")
    caller_frames(checked, queries)
    helper_frames(checked, queries)
    slot_steps(queries)
    check_tables(checked, queries)
    return {"nonleaf_bodies": len(bodies), "entry_site": prior["entry_site"],
            "entry_workspace": {"bytes": EXTENT, "fill": 0},
            "parameter_slots": 1536 * 16, "arity_slots": 128,
            "resolved_in_profile": prior["table_requirements"], "components": prior["conditional_components"]}


def run(output, expected_head, *, supplied, manifest, pin):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    parent = progress.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin)
    require(parent["status"] == "conditional_parser_progress_checked"
            and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "progress checkout changed")
    checked = caller.assemble_program((ROOT / fragments.SOURCE).read_text(encoding="ascii"))
    queries = caller.Queries(output / "table-queries")
    shape = verify(checked, parent["shape"], queries)
    require(len(queries.results) == 492 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete table verification or changed checkout")
    result = {"schema": "hepta.hia.selfhost-tables.v1", "status": "zero_workspace_loop_progress_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": parent["object_sha256"],
              "final_image_sha256": parent["final_image_sha256"],
              "progress_report_sha256": digest((output / "progress.json").read_bytes()),
              "queries": queries.results, "shape": shape,
              "assumptions": [*parent["assumptions"], "initial f0 workspace of 1048576 zero bytes"],
              "open_obligations": ["progress for arbitrary initial workspace data",
                                   "whole compiler refinement and semantic correctness"],
              "compiler_executed": False, "execution_authority_granted": False,
              "zero_workspace_f0_loop_termination_proved": True,
              "zero_workspace_f1_termination_from_f0_proved": True,
              "f1_steps_checked": True, "f1_termination_proved": False, "f0_refinement_proved": False,
              "f0_loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "tables.json", result)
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
    print(json.dumps({"status": report["status"], "table_queries_replayed": len(report["queries"]),
                      "entry_workspace": shape["entry_workspace"],
                      "zero_workspace_f0_loop_termination_proved": True,
                      "f0_loop_termination_proved": False}))


if __name__ == "__main__":
    main()
