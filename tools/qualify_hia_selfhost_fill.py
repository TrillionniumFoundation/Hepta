"""Check progress of the original compiler Core with the B3 workspace fill."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_seed_entry as seed
from tools.qualify_hia_selfhost_seed_entry import (
    EXTENT, bv, caller, checkout_identity, compiler, digest, fragments, passes, require, scan, tables)


parser = tables.parser
progress = tables.progress
FILES = tuple(sorted(set(seed.FILES) | {"tools/qualify_hia_selfhost_fill.py",
    "tests/test_hia_selfhost_fill.py", "docs/HIA_SELFHOST_FILL.md"}))
FILL = 0x5a
INITIAL = int.from_bytes(bytes([FILL]) * 8, "little")


def error(memory, w):
    return progress.value(memory, w, 40) != 0


def later(memory, w):
    return passes.byte(memory, w, 48) != 0


def cur(memory, w):
    return tables.current(memory, w)


def generate(fn, block, words, sig, label):
    name = fn["name"]
    step = (parser.ParserStep if name in parser.BODIES else passes.PassStep)(name, block, sig)
    flat = [z.BitVec(f"{label}_{i}", 64) for i in range(sum(scan.size(p["type"]) for p in block["params"]))]
    args = passes.scalars(name, flat, sig)
    memory = caller.byte_array(label + "_memory")
    # Establish the active row independently of the result-vector induction.
    if name == "f94":
        inv = [parser.invariant(name, block, flat, words, sig, (), None)]
    else:
        inv = tables.reached(fn, name, block, flat, words, sig, memory)
    conditions = passes.domain(words) + inv + [z.ULT(cur(memory, words[4]), 128)]
    events, edges, final, _ = scan.source_step(
        step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
    return step, args, memory, conditions, events, edges, final


def base_case(functions, words, sig, queries):
    initial = z.K(z.BitVecSort(64), z.BitVecVal(FILL, 8))
    address, arity, valid = tables.slot()
    w = words[4]
    conditions = passes.domain(words) + [valid]
    limit = z.If(arity, bv(3), bv(tables.WORD))
    read = caller.word_effect("f37", initial, w, address, None, bv)[0]
    queries.prove("fill_initial", conditions, z.Or(read != INITIAL, z.UGE(cur(initial, w), 128)))
    queries.prove("fill_outside_old_bounds", conditions, z.ULE(read, limit))
    fn = functions[59]
    block = next(b for b in fn["blocks"] if b["id"] == "b23")
    step, _, _, pre, events, edges, _ = generate(fn, block, words, sig, "parameter")
    require([e[0] for e in events] == ["f37", "f39", "f37", "f66"], "different parameter calls")
    stores = [a[0] for a in step.accesses if a[1] == "store8"]
    require(len(stores) == 1, "different parameter stores")
    pre.append(events[0][2] == INITIAL)
    queries.prove("initial_parameter_exists", pre, step.accesses[0][0], "sat")
    queries.prove("initial_parameter_stops", pre,
                  z.Or(*stores, *[g for g, _ in edges.values()], *step.call_paths[2:]))


def supporting(functions, words, sig, checked, queries):
    graph = {**scan.GRAPH, **passes.GRAPH, **parser.GRAPH}
    seeds = {o["attrs"]["function"] for b in functions[1]["blocks"] if int(b["id"][1:]) >= 9
             for o in b["ops"] if o["op"] == "call"} - {"f3", "f11", "f93", "f103"}
    seeds |= graph["f93"] | graph["f103"]
    while True:
        expanded = seeds | {c for n in seeds for c in graph.get(n, ())}
        if expanded == seeds:
            break
        seeds = expanded
    require(len(seeds) == 35 and seeds & parser.LEAVES == {"f15", "f35", "f36", "f37", "f38", "f39", "f44"},
            "unexpected supporting closure")
    for name in ("f15", "f35", "f44"):
        fn, blocks, _, closure = compiler.buffer_reference(checked, name, compiler.FOREIGN)
        t = caller._Theory(z, 30000, widths=caller.WIDTHS_V2)
        t.arguments(fn)
        p, n = t.words[:2]
        coverage, abort, _, after = t.merge(t.reference(fn, blocks, EXTENT, internal=closure))
        prior = caller.word_effect("f39", t.memory, p, t.bv(40), None, t.bv)[0]
        result = caller.word_effect("f39", after, p, t.bv(40), None, t.bv)[0]
        good = z.And(passes.byte(after, p, 48) == passes.byte(t.memory, p, 48),
                     z.Implies(prior != 0, result != 0))
        queries.prove(name + "_sticky", [n == EXTENT, p != 0, z.UGE(p + n, p)],
                      z.Or(z.Not(coverage), z.And(z.Not(abort), z.Not(good))))
    w = words[4]
    k = z.BitVec("status_byte", 64)
    for name in sorted(seeds - parser.LEAVES):
        fn = functions[int(name[1:])]
        for block in fn["blocks"]:
            label = name + "_" + block["id"] + "_sticky"
            step, _, _, conditions, events, _, _ = generate(fn, block, words, sig, label)
            conditions.append(z.Or(*[k == i for i in (40, 41, 42, 43, 48)]))
            bad = []
            for live, op, p, _, pos in step.accesses:
                if op == "store8":
                    bad.append(z.And(live, p + pos == w + k))
            for (target, incoming, *_), active in zip(events, step.call_paths, strict=True):
                require(target in seeds, "support closure escape")
                if target in ("f36", "f38"):
                    ptr, size, off = incoming[:3]
                    bad.append(z.And(active, z.ULT(w + k - ptr, size),
                                     z.ULT(w + k - ptr - off, caller.PROVED[target])))
            if bad:
                queries.prove(label + "_exists", conditions, z.BoolVal(True), "sat")
                queries.prove(label, conditions, z.Or(*bad))
    return seeds


def row(memory, w):
    return 4096 + 320 * cur(memory, w)


def good(memory):
    # Abstract predicate for an arity of at most three in the active row.
    # Table preservation applies once this is true and byte 72 is unchanged.
    return z.Function("active_arity_is_bounded", memory.sort(), z.BoolSort())(memory)


def state(name, key, args, memory, w):
    k = int(key[1:])
    mode, err, bound = later(memory, w), error(memory, w), good(memory)
    tests = []
    if name == "f93":
        if k in (1, 2, 3, 4, 5, 7, 9, 10, 12, 13, 18):
            tests.extend([args[0] == row(memory, w), z.ULE(args[1], 3)])
        if k == 20:
            tests.append(z.Or(mode, bound))
    if name == "f103":
        if k in (0, 1, 4, 5):
            tests.append(z.Or(mode, err))
        if k in (1, 4, 5, 6, 7, 9, 11, 12, 14, 18, 20, 23, 24):
            tests.append(args[1] == INITIAL)
        if k == 6:
            tests.append(z.If(args[-1] != 0, mode, err))
        if k in (7, 9, 11, 12, 14, 18, 20, 23, 24):
            tests.append(mode)
        if k in (8, 27, 29):
            tests.append(err)
        if k == 21:
            tests.append(z.BoolVal(False))
    if name == "f1":
        if 10 <= k <= 18:
            tests.append(z.Or(bound, mode, err))
        if 19 <= k < 44:
            tests.append(z.Or(bound, err))
        if k in (39, 41):
            tests.append(z.Not(err))
        if k == 40:
            tests.append(z.Implies(args[-1] != 0, z.Not(err)))
    if name == "f94":
        tests.append(bound)
        if k in (1, 2, 3, 4, 5, 7, 9, 10, 12, 13, 15, 16, 17, 20, 23, 24, 30, 31, 32):
            tests.append(args[0] == row(memory, w))
    return z.And(*tests) if tests else z.BoolVal(True)


def signatures(functions, words, sig, seeds, queries):
    w = words[4]
    for name in ("f93", "f103", "f1", "f94"):
        fn = functions[int(name[1:])]
        for block in fn["blocks"]:
            key = block["id"]
            if (name == "f1" and int(key[1:]) < 9) or (name, key) == ("f103", "b21"):
                continue
            label = name + "_" + key + "_fill"
            step, args, memory, pre, events, edges, final = generate(fn, block, words, sig, label)
            require(all(op != "store8" for _, op, *_ in step.accesses), "unexpected status byte write")
            pre.append(state(name, key, args, memory, w))
            facts, bad = [], []
            for j, (target, incoming, result, before, after) in enumerate(events):
                if name == "f1" and target in ("f3", "f11"):
                    bad.append(z.And(*facts, z.Not(good(before))))
                elif name == "f1" and target == "f93":
                    facts.append(z.Or(good(after), later(after, w), error(after, w)))
                elif name == "f1" and target == "f103":
                    bad.append(z.And(*facts, z.Not(z.Or(good(before), later(before, w), error(before, w)))))
                    facts.append(z.Or(good(after), error(after, w)))
                elif name != "f94":
                    require(target in seeds, "unproved frame " + name + " to " + target)
                    facts.extend([later(before, w) == later(after, w),
                                  z.Implies(error(before, w), error(after, w))])
                    if target in ("f36", "f38"):
                        bad.append(z.Or(*[z.ULT(k - incoming[2], caller.PROVED[target])
                                          for k in (40, 41, 42, 43, 48, 72)]))
                facts.extend([cur(before, w) == cur(after, w), z.Implies(good(before), good(after))])
                if target == "f39":
                    facts.extend([before == after,
                                  result == caller.word_effect(target, before, w, incoming[2], None, bv)[0]])
                if target == "f35":
                    facts.append(z.Implies(incoming[2] & 0xffffffff != 0, error(after, w)))
                if (name, key, target) == ("f93", "b18", "f36"):
                    bad.append(z.Or(incoming[2] != row(before, w) + 184, z.UGT(incoming[3], 3)))
                    facts.append(good(after))
                if (name, key, j) == ("f103", "b0", 0):
                    require(target == "f37", "different f103 arity reader")
                    facts.append(result == INITIAL)
                if (name, key, j) == ("f94", "b4", 0):
                    require(target == "f37", "different f94 arity reader")
                    bad.append(z.Or(incoming[2] != row(before, w) + 184, z.Not(good(before))))
            for dst, (guard, outgoing) in edges.items():
                if dst != "return":
                    actual = passes.scalars(name, outgoing, sig)
                    post = state(name, dst, actual, final, w)
                elif name == "f93":
                    post = z.Or(error(final, w), later(final, w), good(final))
                elif name == "f103":
                    post = error(final, w)
                else:
                    post = z.BoolVal(True)
                if not z.is_true(post):
                    bad.append(z.And(guard, *facts, z.Not(post)))
            if bad:
                queries.prove(label + "_exists", pre, z.BoolVal(True), "sat")
                queries.prove(label, pre, z.Or(*bad))


def verify(checked, queries):
    functions = checked.as_dict()["functions"]
    words, _ = scan.scanner_inputs()
    sig = parser.signatures(functions)
    scope = {"f1", "f3", "f11", "f59", "f93", "f94", "f103"}
    sites = [(fn["name"], b["id"], op["attrs"]["function"]) for fn in functions for b in fn["blocks"]
             for op in b["ops"] if op["op"] == "call" and op["attrs"]["function"] in scope]
    require(sites == [("f0", "b31", "f1"), ("f1", "b9", "f93"), ("f1", "b18", "f103"),
                      ("f1", "b35", "f3"), ("f1", "b41", "f11"), ("f3", "b20", "f59"),
                      ("f3", "b26", "f94"), ("f11", "b16", "f3")], "unreviewed signature path")
    graph = passes.control(functions[1]["blocks"])
    require(all(int(dst[1:]) <= 9 for src in graph if int(src[1:]) < 9 for dst in graph[src]),
            "signature bypass")
    base_case(functions, words, sig, queries)
    seeds = supporting(functions, words, sig, checked, queries)
    signatures(functions, words, sig, seeds, queries)
    return {"workspace_fill": FILL, "initial_word": INITIAL, "signature_paths": sites,
            "supporting_bodies": len(seeds), "parameter_abort_precedes_store": True,
            "arity_bounded_at_result_lookup": True}


FLAT_BYTES = 628108
FLAT_SHA = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
HEADER = {"0": 468872, "8": 0, "16": 0, "24": 468872, "40": 0, "48": 2, "56": 628108,
          "64": 126, "72": 125, "80": 1520, "88": 1519, "96": 31, "104": 0, "112": 8057,
          "224": 3612, "248": 128054, "1024": 126}


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def decode(raw):
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate bootstrap field")
        return dict(pairs)
    result = json.loads(raw, object_pairs_hook=unique)
    require(type(result) is dict, "invalid bootstrap record")
    return result


def capture(directory, source, image):
    """Read a retained run by fixed file names. Never follow paths in records."""
    require(digest(source) == fragments.SOURCE_SHA256 and digest(image) == compiler.IMAGE_SHA256,
            "different seed or source")
    seed.reviewed((ROOT / seed.DRIVER).read_bytes(), (ROOT / seed.CHILD).read_bytes())
    directory = directory.resolve(strict=True)
    observed = {}

    def read(name):
        path = directory / name
        require(path.is_file() and not path.is_symlink(), "missing original " + name)
        with path.open("rb") as stream:
            raw = stream.read(EXTENT + 1)
        require(len(raw) <= EXTENT, "oversize original " + name)
        observed[name] = digest(raw)
        return raw

    require(read("B0.so") == image, "different observed B0")
    previous, previous_name = image, "B0.so"
    saved_root = None
    for i, fill in enumerate((0, 0, FILL), 1):
        label = "B" + str(i)
        request = decode(read(label + ".request.json"))
        receipt = decode(read(label + ".receipt.json"))
        child = decode(read(label + ".stdout.log"))
        require(read(label + ".stderr.log") == b"", "unexpected child diagnostics")
        require(read(label + ".input.bin") == source, "different bootstrap source")
        output, flat = read(label + ".output.bin"), read(label + ".image.bin")
        require(len(flat) == FLAT_BYTES and digest(flat) == FLAT_SHA
                and output == flat + b"\xa5" * (EXTENT - FLAT_BYTES), "different original output")
        if i > 1:
            require(flat == previous, "different successor bytes")
        if saved_root is None:
            saved_root = Path(request["image"]).parent
            require(saved_root.is_absolute(), "relative capture root")
        image_format = "seed-shared" if i == 1 else "flat-x86-64"
        expected = {"format": image_format, "image": str(saved_root / previous_name),
                    "image_sha256": digest(previous), "source": str(saved_root / (label + ".input.bin")),
                    "source_sha256": digest(source), "capacity": EXTENT, "workspace_size": EXTENT,
                    "workspace_fill": fill, "output": str(saved_root / (label + ".output.bin"))}
        require(canonical(request) == canonical(expected), "different bootstrap request")
        elapsed, wall = child["native_elapsed_ns"], receipt["wall_elapsed_ns"]
        require(type(elapsed) is int and type(wall) is int and 0 < elapsed <= wall, "invalid observed timing")
        result = {"status": "returned", "result_u64": FLAT_BYTES, "abi_status": 0, "core_u32": FLAT_BYTES,
                  "return_encoding": "packed-ABI-status-and-u32" if i == 1 else "zero-extended-u32",
                  "source_sha256": digest(source), "image_sha256": digest(previous), "output_sha256": digest(output),
                  "source_unchanged": True, "output_unchanged": False, "workspace_header": HEADER,
                  "native_elapsed_ns": elapsed, "forbidden_compiler_modules_loaded": [],
                  "loader_operations": "copy; sealed shared loader or RW-to-RX mmap; fixed ABI call",
                  "limits": {"cpu_seconds": 10, "address_bytes": 256 << 20, "core_dumpable": False,
                             "stack_bytes": 8 << 20, "output_capacity": EXTENT, "workspace_bytes": EXTENT}}
        require(canonical(child) == canonical(result), "different observed child result")
        result.update(case=label, artifact_sha256=digest(previous), format=image_format,
                      input_bytes=len(source), input_sha256=digest(source), runner_sha256=seed.CHILD_SHA,
                      produced_bytes=FLAT_BYTES, produced_image=str(saved_root / (label + ".image.bin")),
                      produced_sha256=FLAT_SHA, wall_elapsed_ns=wall)
        require(canonical(receipt) == canonical(result), "different observed bootstrap receipt")
        previous, previous_name = flat, label + ".image.bin"
    return {"files": observed, "workspace_fills": [0, 0, FILL], "flat_sha256": FLAT_SHA,
            "flat_bytes": FLAT_BYTES, "observed_return_u32": FLAT_BYTES,
            "observed_headers": HEADER, "observed_images_equal": True}


def run(output, expected_head, *, supplied, manifest, pin, bootstrap_directory):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    parent = seed.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin)
    require(parent["status"] == "b1_seed_entry_progress_checked"
            and parent["b1_loop_termination_proved"] is True
            and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "different seed scope")
    source = (ROOT / fragments.SOURCE).read_bytes()
    checked = caller.assemble_program(source.decode("ascii"))
    image = fragments._bounded_original(output / "compiler.so", compiler.IMAGE_SHA256)
    observed = capture(bootstrap_directory, source, image)
    queries = caller.Queries(output / "fill-queries")
    shape = verify(checked, queries)
    require(len(queries.results) == 231 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete fill verification or changed checkout")
    # The caller with a 0x5a fill in the original Core model is separate
    # from the recorded flat image execution. Do not transfer a machine
    # theorem between these two different binaries.
    require(parent["assumptions"][-2] == "initial f0 workspace of 1048576 zero bytes", "changed seed precondition")
    assumptions = parent["assumptions"][:-2]
    result = {"schema": "hepta.hia.selfhost-fill.v1", "status": "core_fill_progress_and_b3_capture_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": parent["object_sha256"],
              "final_image_sha256": digest(image),
              "entry_report_sha256": digest((output / "seed-entry.json").read_bytes()),
              "queries": queries.results, "shape": shape, "observed": observed,
              "assumptions": [*assumptions, "initial f0 workspace of 1048576 bytes each equal to 0x5a"],
              "open_obligations": ["flat machine equivalence to Core", "arbitrary initial workspace contents",
                                   "normal return and correct compilation for the general input domain"],
              "compiler_executed": False, "execution_authority_granted": False,
              "fill_5a_core_loop_termination_proved": True, "b3_normal_return_observed": True,
              "b3_flat_machine_termination_proved": False, "b3_normal_return_proved": False,
              "f1_termination_proved": False, "f0_refinement_proved": False,
              "f0_loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "fill.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bootstrap-directory", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--encoding-manifest", type=Path)
    inputs.add_argument("--supplied-directory", type=Path)
    parser.add_argument("--encoding-manifest-sha256")
    options = parser.parse_args()
    report = run(options.output, options.expected_head, supplied=options.supplied_directory,
                 manifest=options.encoding_manifest, pin=options.encoding_manifest_sha256,
                 bootstrap_directory=options.bootstrap_directory)
    print(json.dumps({"status": report["status"], "fill_queries_replayed": len(report["queries"]),
                      "flat_sha256": report["observed"]["flat_sha256"], "b3_normal_return_observed": True,
                      "b3_flat_machine_termination_proved": False, "b3_normal_return_proved": False}))


if __name__ == "__main__":
    main()
