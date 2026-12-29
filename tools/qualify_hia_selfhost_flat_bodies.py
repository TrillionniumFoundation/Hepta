"""Symbolically validate the original flat callee blocks against the compiler Core."""
from __future__ import annotations

import argparse
from collections import Counter, deque
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_flat as flat
from tools.qualify_hia_selfhost_flat import (
    EXTENT, bv, caller, checkout_identity, digest, fill, fragments, passes, require, scan)


FILES = tuple(sorted(set(flat.FILES) | {"tools/qualify_hia_selfhost_flat_bodies.py",
    "tests/test_hia_selfhost_flat_bodies.py", "docs/HIA_SELFHOST_FLAT_BODIES.md"}))
WIDTH = {"read_byte": ("load8", 1), "write_byte": ("store8", 1),
         "read_word": ("load64", 8), "write_word": ("store64", 8)}


def interface(types, values):
    """A call may rename a mutable output loan as its only mutable input."""
    cursor, tests, loans = 0, [], []
    for typ in types:
        if typ in ("mutbuf", "readbuf"):
            p, n = values[cursor:cursor + 2]
            tests.extend([z.ULE(n, EXTENT), z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p)))])
            tests.extend(z.Or(n == 0, m == 0, z.ULE(p + n, q), z.ULE(q + m, p)) for q, m in loans)
            loans.append((p, n))
        elif typ == "bool":
            tests.append(z.ULE(values[cursor], 1))
        else:
            require(typ == "u64", "unknown flat callee argument")
        cursor += flat.words(typ)
    require(cursor == len(values), "flat call width")
    return z.And(*tests) if tests else z.BoolVal(True)


class Step(scan.Step):
    """Match original Core guards in order, with their pre-abort byte array."""
    def __init__(self, name, block, sig):
        self.name, self.key, self.sig = name, block["id"], sig
        self.traps, self.accesses, self.call_paths = deque(), deque(), []
        self.live = z.BoolVal(True)
        self.guards, self.diamonds = 0, 0
        types = tuple(p["type"] for p in block["params"])
        loans = passes.descriptors(types)
        require(loans == passes.descriptors(sig[name]), "changed loan count")
        self.loans = dict(zip([p["name"] for p in block["params"] if flat.words(p["type"]) == 2], loans, strict=True))

    descriptor = passes.PassStep.descriptor
    fill = fill.parser.ParserStep.fill

    def guard(self, test, memory):
        # Constant shift amounts below 64 require no dynamic guard.
        if not z.is_false(z.simplify(test)):
            super().guard(test, memory)

    def contract(self, target, values, words):
        return interface(self.sig[target], values)

    def access(self, live, address, op):
        require(self.accesses, "unexpected flat access")
        path, kind, p, n, off = self.accesses.popleft()
        mode, width = WIDTH[op]
        require(kind == mode, "changed flat access")
        return z.Or(path != live, z.And(live, z.Or(address != p + off, z.ULT(n, width),
                                                    z.UGT(address - p, n - width))))


def word_step(step, block, incoming, memory):
    write = step.name == "f36"
    access = "buffer.store.u64.le" if write else "buffer.load.u64.le"
    prefix, op, *tail = block["ops"]
    require(prefix["op"] == "int.cast" and prefix["attrs"] == {"mode": "wrap"}
            and prefix["out"][0]["type"] == "usize" and prefix["args"] == [block["params"][1]["name"]]
            and op["op"] == access and op["args"] == [block["params"][0]["name"], prefix["out"][0]["name"]]
            + ([block["params"][2]["name"]] if write else []), "changed Core word operation")
    if write:
        require(len(tail) == 1 and tail[0]["op"] == "const" and tail[0]["attrs"]["value"] == 0,
                "changed f36 result")
    else:
        require(not tail, "changed f37 result")
    last = tail[0] if write else op
    require(block["term"] == {"op": "ret", "values": [last["out"][0]["name"]]}, "changed word return")
    p, n, off = incoming[:3]
    step.guard(z.UGT(off, n), memory)
    step.guard(z.UGT(bv(8), n - off), memory)
    step.accesses.append((step.live, "store64" if write else "load64", p, n, off))
    value, after = caller.word_effect(step.name, memory, p, off, incoming[3] if write else None, bv)
    return [], {"return": (step.live, [value])}, after, []


def original(step, block, incoming, memory, words):
    if (step.name, step.key) in (("f36", "b1"), ("f37", "b0")):
        return word_step(step, block, incoming, memory)
    if (step.name, step.key) == ("f45", "b10"):
        # A tail jump keeps the same incoming result pointer. Compare the
        # entire transferred tuple and pre-call memory, not an opaque result.
        last = block["ops"][-1]
        require(last["op"] == "call" and last["attrs"]["function"] == "f45"
                and block["term"] == {"op": "ret", "values": [last["out"][0]["name"]]}, "non-tail self-call")
        block = dict(block, ops=block["ops"][:-1], term={"op": "jump", "target": "b0", "args": last["args"]})
    return scan.source_step(step, block, scan.unpack(block["params"], incoming), memory, words, passes=step)


def compare(fn, block, code, ranges, owners, sig):
    name, key = fn["name"], block["id"]
    label = name + "_" + key
    descriptors, _ = scan.scanner_inputs()
    step = Step(name, block, sig)
    words = []
    for i, param in enumerate(block["params"]):
        if param["name"] in step.loans:
            j = step.loans[param["name"]]
            words.extend(descriptors[j:j + 2])
        else:
            words.append(z.BitVec(label + "_arg_" + str(i), 64))
    types = tuple(p["type"] for p in block["params"])
    if key == "b0":
        require(types == sig[name], "entry signature differs")
    pre = interface(types, words)
    memory = caller.byte_array("flat_" + label + "_bytes")
    events, expected, after, issues = original(step, block, words, memory, descriptors)
    slots, _ = flat.layout(fn)
    offsets = [k for param in block["params"] for k in slots[param["name"]]]
    frame = dict(zip(offsets, words, strict=True))
    actual, trace, errors = flat.execute(fn, key, code, ranges, owners, frame, memory, events, descriptors[4:6],
                                        sig, observer=step)
    require(not step.traps and not step.accesses and len(step.call_paths) == len(trace),
            "unmatched Core effects in " + label)
    require(set(expected) == set(actual), "different transfers in " + label)
    issues.extend(errors)
    issues.append(step.live != z.Or(*(v[0] for v in actual.values())))
    for target, (guard, args) in expected.items():
        path, values, final = actual[target]
        issues.append(path != guard)
        different = [a != b for a, b in zip(args, values, strict=True)]
        different.append(final != after)
        if target != "return":
            destination = next(b for b in fn["blocks"] if b["id"] == target)
            different.append(z.Not(interface(tuple(p["type"] for p in destination["params"]), values)))
        issues.append(z.And(path, z.Or(*different)))
    count = sum(e["target"] != "memset" for e in trace)
    row = {"guards": step.guards, "selects": step.diamonds,
           "calls": count, "fills": len(trace) - count}
    return pre, z.Or(*issues), row


def bodies(functions, code, ranges, owners, queries):
    sig = fill.parser.signatures(functions)
    require(len(sig) == len(functions) - 1 == 125, "incomplete callee signatures")
    rows, total = {}, Counter()
    for fn in functions[1:]:
        name = fn["name"]
        require(fn["returns"] == ["u64"], "non-word return")
        count = Counter()
        for block in fn["blocks"]:
            label = name + "_" + block["id"]
            pre, issue, events = compare(fn, block, code, ranges, owners, sig)
            queries.prove("flat_" + label + "_exists", [], pre, "sat")
            queries.prove("flat_" + label + "_step", [pre], issue)
            count.update(events)
            count.update(blocks=1)
        rows[name] = dict(count)
        total.update(count)
    return {"bodies": rows, "total": dict(total)}


def join(functions, sig, queries):
    """Instantiate the same callee contracts at every original f0 call."""
    words, _ = scan.scanner_inputs()
    profile = passes.domain(words)[1:]
    fn = functions[0]
    slots, _ = flat.layout(fn)
    calls = Counter()
    for block in fn["blocks"]:
        key = block["id"]
        env, _, inv = caller.block_input(block, words, slots)
        memory = caller.byte_array("caller_join_" + key)
        events, _, _, _ = caller.source_step(block, env, memory, words)
        obligations = []
        for target, incoming, *_ in events:
            if target != "memset":
                calls[target] += 1
                obligations.append(interface(sig[target], incoming))
        if obligations:
            queries.prove("flat_join_" + key, [*profile, inv], z.Not(z.And(*obligations)))
    require(sum(calls.values()) == 50 and calls.keys() == caller.PROVED.keys() | caller.OPEN, "caller coverage")
    return dict(calls)


def stack_depth(functions, code, owners):
    """Use the actual internal CALL graph. f45's tail JMP needs no new frame."""
    graph = {fn["name"]: set() for fn in functions}
    current = None
    for pc, ins in code.items():
        if pc in owners:
            current = owners[pc]
        if ins.op == "call":
            target = owners[ins.args[0]]
            if current is None:
                require(pc == 64 and target == "f0", "unexpected public call")
            else:
                graph[current].add(target)
    needed, active = {}, set()

    def visit(name):
        require(name not in active, "unbounded flat CALL cycle")
        if name not in needed:
            active.add(name)
            fn = functions[int(name[1:])]
            slots, size = flat.layout(fn)
            require(name == fn["name"] and fn["blocks"][0]["params"] == fn["params"]
                    and size % 16 == 0 and len(fn["params"]) <= 32, "bad flat frame layout")
            require(all(-size + 520 <= k < -8 for slot in slots.values() for k in slot),
                    "outgoing argument or result aliases a live slot")
            needed[name] = size + 16 + max((visit(t) for t in sorted(graph[name])), default=0)
            active.remove(name)
        return needed[name]

    total = 72 + visit("f0")
    require(needed.keys() == graph.keys(), "unreached hidden function")
    return total, needed


def stack_profile(total, needed, queries):
    """A frame step and the maximum downward extent of the whole flat image."""
    words, _ = scan.scanner_inputs()
    rsp = z.BitVec("flat_entry_rsp", 64)
    floor = rsp - total
    pre = [*passes.domain(words)[1:], z.UGE(rsp, 71680), z.ULE(rsp, (1 << 64) - 16), rsp & 15 == 8]
    conditions = [z.UGE(floor, rsp - 71680), z.ULT(floor, rsp), floor & 15 == 0]
    for i in (0, 2, 4):
        p, n = words[i:i + 2]
        pre.append(z.Or(n == 0, z.ULE(p + n, rsp - 71680), z.UGE(p, rsp + 8)))
        conditions.append(z.Or(n == 0, z.ULE(p + n, floor), z.UGE(p, rsp + 8)))
    queries.prove("flat_stack_domain_exists", pre, words[5] == EXTENT, "sat")
    queries.prove("flat_whole_stack", pre, z.Not(z.And(*conditions)))
    sp, depth, size = z.BitVecs("flat_call_sp flat_required_depth flat_callee_size", 64)
    enclosing = [sp & 15 == 0, z.UGE(sp, depth), z.ULE(depth, max(needed.values())), z.UGE(size, 592),
                 size & 15 == 0, z.ULE(size, depth - 16), z.UGE(depth, 16), z.ULE(sp, (1 << 64) - 521)]
    child = sp - 16 - size
    safety = [z.UGE(child, sp - depth), z.ULT(child, sp - 16), child & 15 == 0, (sp - 8) & 15 == 8,
              z.ULT(sp - 16, sp - 8), z.ULT(sp - 8, sp), z.ULT(sp, sp + 512), z.ULT(sp + 512, sp + 520)]
    queries.prove("flat_child_stack_exists", enclosing, depth == max(needed.values()), "sat")
    queries.prove("flat_child_stack", enclosing, z.Not(z.And(*safety)))


def controls(functions, image, code, ranges, owners, sig, queries):
    mutations = {}
    for label, index, key, pc, offset, old, new in (
            ("fill", 1, "b7", 23912, 2, 0, 1), ("select", 7, "b19", 132121, 2, 0xd2, 0xc0),
            ("shift_guard", 32, "b1", 228044, 3, 64, 63), ("read_width", 37, "b0", 257489, 3, 8, 7),
            ("write_order", 38, "b0", 257885, 3, 16, 8), ("tail_count", 45, "b10", 271049, 3, 0xe0, 0xd0)):
        fn = functions[index]
        block = next(b for b in fn["blocks"] if b["id"] == key)
        raw = bytearray(image[pc:pc + code[pc].size])
        require(raw[offset] == old and flat.decode_one(bytes(raw)) == code[pc], "changed control source")
        raw[offset] = new
        mutant = dict(code)
        mutant[pc] = flat.decode_one(bytes(raw))
        require(mutant[pc].size == code[pc].size and mutant[pc].op == code[pc].op, "control layout")
        pre, issue, _ = compare(fn, block, mutant, ranges, owners, sig)
        queries.prove("mutated_" + label, [pre], issue, "sat")
        mutations[label] = {"offset": pc + offset, "from": old, "to": new}
    return mutations


def proof(functions, image, queries):
    require(len(image) == fill.FLAT_BYTES and digest(image) == fill.FLAT_SHA, "wrong flat image")
    code = flat.decode(image)
    ranges, owners, counts = flat.inventory(functions, code)
    sig = fill.parser.signatures(functions)
    total, needed = stack_depth(functions, code, owners)
    require(total == 69784 and len(needed) == 126, "different flat stack profile")
    stack_profile(total, needed, queries)
    incoming = join(functions, sig, queries)
    observations = bodies(functions, code, ranges, owners, queries)
    require(observations["total"] == {"guards": 196, "selects": 143, "calls": 1764, "fills": 3, "blocks": 1468}
            and counts["blocks"] == observations["total"]["blocks"] + 52
            and counts["calls"] == observations["total"]["calls"] + sum(incoming.values())
            and counts["self_tail_jumps"] == 1, "incomplete flat callee accounting")
    mutations = controls(functions, image, code, ranges, owners, sig, queries)
    return {"flat_sha256": digest(image), "stack_bytes": total, "stack_bound_bytes": 71680,
            "required_bytes_by_function": needed, "f0_calls": incoming, "controls": mutations, **observations}


def run(output, expected_head, *, supplied, manifest, pin, bootstrap_directory):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    parent = flat.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin,
                      bootstrap_directory=bootstrap_directory)
    require(parent["status"] == "flat_entry_and_caller_steps_checked" and parent["shape"]["conditional_sites"] == 24
            and parent["shape"]["flat_sha256"] == fill.FLAT_SHA
            and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "different flat scope")
    source = (ROOT / fragments.SOURCE).read_bytes()
    checked = caller.assemble_program(source.decode("ascii"))
    require(checked.sha256 == parent["core_sha256"] == fragments.CORE_SHA256, "different compiler Core")
    path = bootstrap_directory.resolve(strict=True) / "B2.image.bin"
    require(path.is_file() and not path.is_symlink(), "missing original B2")
    image = fragments._bounded_original(path, fill.FLAT_SHA)
    queries = caller.Queries(output / "body-queries")
    shape = proof(checked.as_dict()["functions"], image, queries)
    require(len(queries.results) == 2976 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete callee verification or changed checkout")
    result = {"schema": "hepta.hia.selfhost-flat-bodies.v1", "status": "flat_all_body_steps_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": parent["object_sha256"],
              "final_image_sha256": parent["final_image_sha256"],
              "flat_report_sha256": digest((output / "flat.json").read_bytes()),
              "queries": queries.results, "shape": shape,
              "assumptions": [*parent["assumptions"][:2],
                              "SysV AMD64 with an aligned caller stack and 71680 fresh disjoint bytes",
                              "single-threaded flat instruction model, no external interference or resource failures"],
              "open_obligations": ["whole-run progress for arbitrary inputs and initial contents",
                                   "normal return and compilation correctness of the flat compiler"],
              "compiler_executed": False, "execution_authority_granted": False,
              "flat_all_block_steps_checked": True, "flat_nested_stack_checked": True,
              "b3_flat_machine_termination_proved": False, "b3_normal_return_proved": False,
              "f1_termination_proved": False, "f0_refinement_proved": False,
              "f0_loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "flat-bodies.json", result)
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
    print(json.dumps({"status": report["status"], "body_queries_replayed": len(report["queries"]),
                      "flat_sha256": report["shape"]["flat_sha256"], "stack_bytes": report["shape"]["stack_bytes"],
                      "b3_flat_machine_termination_proved": False, "b3_normal_return_proved": False}))


if __name__ == "__main__":
    main()

