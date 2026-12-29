"""Bind the zero-workspace proof to the B0 to B1 request. No compiler execution."""
from __future__ import annotations

import argparse
import ast
import ctypes
import json
from pathlib import Path
import sys
from types import FunctionType, SimpleNamespace

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_tables as tables
from tools.qualify_hia_selfhost_tables import (
    EXTENT, bv, caller, checkout_identity, compiler, digest, fragments, passes, require, scan)


DRIVER = "tools/qualify_hia_selfhost.py"
CHILD = "tools/hia_selfhost_child.py"
DRIVER_SHA = "4ecf8bc5029dc2ee6c64bb359deca1a8e3103c5a39e281427c7b04ea4879a80e"
CHILD_SHA = "e7558d8f5d2adbae94125666f551df223546ecd078c2eccd8c56448af4c4400d"
FILES = tuple(sorted(set(tables.FILES) | {DRIVER, CHILD, "tools/qualify_hia_selfhost_seed_entry.py",
    "tests/test_hia_selfhost_seed_entry.py", "docs/HIA_SELFHOST_SEED_ENTRY.md"}))


def reviewed(driver, child):
    # Check the first iteration separately from the flat-image successors.
    qualify, = [node for node in ast.parse(driver).body if isinstance(node, ast.FunctionDef)
                and node.name == "qualify"]
    chain = ast.parse("""
seed, seed_receipt = build_seed(directory, source)
stages = []
previous = seed
for label in ("B1", "B2", "B3"):
    previous, receipt = compile_stage(directory, label, previous, source,
        image_format="seed-shared" if label == "B1" else "flat-x86-64",
        workspace_fill=0x5a if label == "B3" else 0)
    stages.append(receipt)
""").body
    expected = list(map(ast.dump, chain))
    actual = list(map(ast.dump, qualify.body))
    require(sum(actual[i:i + len(chain)] == expected for i in range(len(actual))) == 1,
            "different first bootstrap invocation")
    main, = [node for node in ast.parse(child).body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    assignments = sorted((node.lineno, ast.dump(node)) for node in ast.walk(main) if isinstance(node, ast.Assign))
    schedule = ast.parse("""
capacity, workspace_size = request["capacity"], request["workspace_size"]
signature = [ctypes.c_void_p, ctypes.c_uint64] * 3
entry = library.f0
entry.argtypes, entry.restype = signature, ctypes.c_uint64
source_array = ctypes.create_string_buffer(source, max(1, len(source)))
workspace_initial = bytes([request.get("workspace_fill", 0)]) * workspace_size
workspace = ctypes.create_string_buffer(workspace_initial, max(1, workspace_size))
returned = entry(source_array, len(source), output, capacity, workspace, workspace_size)
""").body
    previous = 0
    for stmt in schedule:
        lines = [line for line, tree in assignments if tree == ast.dump(stmt)]
        require(len(lines) == 1 and lines[0] > previous, "different child allocation or entry order")
        previous = lines[0]
    # Pin the control flow around the selected statements as well.
    require(digest(driver) == DRIVER_SHA and digest(child) == CHILD_SHA, "unreviewed caller revision")


def allocate(request, source, image):
    require(request["format"] == "seed-shared" and request["image_sha256"] == digest(image) == compiler.IMAGE_SHA256
            and request["source_sha256"] == digest(source) == fragments.SOURCE_SHA256, "changed B1 inputs")
    capacity, workspace_size = request["capacity"], request["workspace_size"]
    require(type(capacity) is int and type(workspace_size) is int and capacity == workspace_size == EXTENT
            and type(request["workspace_fill"]) is int and request["workspace_fill"] == 0, "different workspace")
    # Mirror the pinned child expressions without invoking the child, the
    # loader or the native entry. Addresses stay local to this check.
    source_array = ctypes.create_string_buffer(source, max(1, len(source)))
    output_initial = bytes([0xa5]) * capacity
    workspace_initial = bytes([request.get("workspace_fill", 0)]) * workspace_size
    output = ctypes.create_string_buffer(output_initial, max(1, capacity))
    workspace = ctypes.create_string_buffer(workspace_initial, max(1, workspace_size))
    arrays = (source_array, output, workspace)
    require([v.raw for v in arrays] == [source, output_initial, bytes(EXTENT)], "buffer contents")
    ranges = sorted((ctypes.addressof(v), ctypes.sizeof(v)) for v in arrays)
    require(all(0 < p and p + n < 1 << 64 for p, n in ranges)
            and all(p + n <= q for (p, n), (q, _) in zip(ranges, ranges[1:])), "buffer separation")
    return {"image_format": request["format"], "source_bytes": len(source), "capacity": capacity,
            "workspace_bytes": workspace_size, "workspace_fill": 0, "workspace_sha256": digest(workspace.raw),
            "driver_sha256": DRIVER_SHA, "child_sha256": CHILD_SHA}


def intercepted(driver, directory, path, source):
    class Captured(Exception):
        pass

    def collect(command, *, cwd, capture_output, text, timeout):
        require(command == [sys.executable, "-I", "-S", "-B", str(ROOT / CHILD),
                            str((directory / "B1.request.json").resolve())]
                and cwd == directory and capture_output and text and timeout == 20, "unexpected child transport")
        raise Captured

    def copy_with(fn, **replace):
        # Private globals for this invocation only. There is no subprocess
        # runner in the copy, even if the request validation fails.
        clone = FunctionType(fn.__code__, {**fn.__globals__, **replace}, fn.__name__,
                             fn.__defaults__, fn.__closure__)
        clone.__kwdefaults__ = fn.__kwdefaults__
        return clone

    transport = SimpleNamespace(run=collect, TimeoutExpired=TimeoutError)
    send = copy_with(driver.invoke, subprocess=transport)
    compile_stage = copy_with(driver.compile_stage, invoke=send)
    try:
        compile_stage(directory, "B1", path, source, image_format="seed-shared", workspace_fill=0)
    except Captured:
        request = json.loads((directory / "B1.request.json").read_bytes())
    else:
        raise ValueError("missing B1 request")
    require(set(request) == {"image", "source", "format", "capacity", "workspace_size", "workspace_fill",
                             "image_sha256", "source_sha256", "output"}
            and request["image"] == str(path.resolve())
            and request["source"] == str((directory / "B1.input.bin").resolve())
            and (directory / "B1.input.bin").read_bytes() == source
            and not (directory / "B1.output.bin").exists(), "unexpected request fields")
    return allocate(request, source, path.read_bytes())


def caller_request(directory, image, *, rebuild):
    reviewed((ROOT / DRIVER).read_bytes(), (ROOT / CHILD).read_bytes())
    from tools import qualify_hia_selfhost as driver

    require(Path(driver.__file__).resolve() == ROOT / DRIVER and driver.CHILD == ROOT / CHILD
            and driver.SOURCE == ROOT / fragments.SOURCE and driver.CAPACITY == EXTENT
            and driver.NATIVE_OBSERVER is None, "different caller selection")
    source = driver.SOURCE.read_bytes()
    require(digest(source) == fragments.SOURCE_SHA256 and digest(image) == compiler.IMAGE_SHA256, "seed identity")
    directory.mkdir(mode=0o700, exist_ok=False)
    if rebuild:
        path, receipt = driver.build_seed(directory, source)
        require(receipt["core_sha256"] == fragments.CORE_SHA256 and receipt["object_sha256"] == compiler.OBJECT_SHA256
                and receipt["artifact_sha256"] == compiler.IMAGE_SHA256, "independent seed receipt")
    else:
        path = directory / "B0.so"
        path.write_bytes(image)
    require(path.read_bytes() == image, "different B0 bytes")
    result = intercepted(driver, directory, path, source)
    result["seed_rebuilt"] = rebuild
    return result


def first_call(blocks, words, initial):
    incoming, memory, failures = words, initial, []
    route = ("b0", "b2", "b4", "b6", "b7", "b8")
    for i, key in enumerate(route):
        block = blocks[key]
        args = [tuple(incoming[j:j + 2]) for j in (0, 2, 4)] + incoming[6:]
        env = {param["name"]: value for param, value in zip(block["params"], args, strict=True)}
        events, edges, memory, _ = caller.source_step(block, env, memory, words)
        failures.append(z.Not(caller.invariant(block, words, incoming[6:])))
        if key == "b8":
            require([e[0] for e in events[:8]] == ["memset", "f38", *["f36"] * 5, "f30"],
                    "different first scanner site")
            _, actual, _, before, _ = events[7]
            failures.extend(a != b for a, b in zip(actual, words[:2] + words[4:], strict=True))
            return before, failures
        require(all(e[0] not in caller.OPEN for e in events), "earlier open call")
        guard, incoming = edges[route[i + 1]]
        failures.append(z.Not(guard))
    raise ValueError("no scanner site")


def verify(checked, obj, image, request, queries):
    require(request["image_format"] == "seed-shared" and request["source_bytes"] == 468872
            and request["capacity"] == request["workspace_bytes"] == EXTENT
            and request["workspace_fill"] == 0 and request["workspace_sha256"] == digest(bytes(EXTENT)),
            "unsupported B1 entry")
    wrapper, _, calls = caller.read_inputs(checked, obj, image)
    words = [z.BitVec(f"loan_{i}", 64) for i in range(6)]
    admitted = caller.public_guard(wrapper, calls, words, queries)
    profile = passes.domain(words) + [words[1] == request["source_bytes"], words[3] == request["capacity"]]
    queries.prove("seed_profile_exists", profile, admitted, "sat")
    queries.prove("seed_profile_abi", profile, z.Not(admitted))
    queries.prove("oversized_workspace_rejected", [z.UGT(words[5], EXTENT)], admitted)
    blocks = {b["id"]: b for b in checked.as_dict()["functions"][0]["blocks"]}
    w = words[4]
    initial = caller.byte_array("seed_initial")
    before, faults = first_call(blocks, words, initial)
    queries.prove("seed_first_scanner", profile, z.Or(*faults))
    address, _, valid = tables.slot()
    lane = z.BitVec("lane", 64)
    byte = w + address + lane
    queries.prove("seed_table_bytes_untouched", profile + [valid, z.ULT(lane, 8)],
                  z.Select(before, byte) != z.Select(initial, byte))
    queries.prove("seed_header_written", profile,
                  z.Or(passes.byte(before, w, 72) != 0, passes.byte(before, w, 248) != 4,
                       passes.byte(before, w, 432) != 1))
    # A counterexample to deriving the table bounds from f0 fills alone.
    # This does not imply execution reaches an invalid table lookup.
    arity = caller.word_effect("f37", before, w, bv(4280), None, bv)[0]
    filled = [passes.byte(initial, w, 4280 + j) == 0x5a for j in range(8)]
    queries.prove("nonzero_arity_survives_prefix", profile + filled, arity == 0x5a5a5a5a5a5a5a5a, "sat")

    # A normal return can encode a Core rejection. The wrapper returns
    # only the low 32 bits on that path. A matched abort has no result.
    rejections = {key: 0xfffffffe for key in ("b1", "b5", "b56")}
    rejections.update({key: 0xffffffff for key in ("b3", "b33", "b39", "b43", "b64")})
    require({k for k, b in blocks.items() if b["term"]["op"] == "ret"} == rejections.keys() | {"b65"},
            "changed return inventory")
    layout = caller.layout(list(blocks.values()))
    for key in sorted(rejections.keys() | {"b65"}):
        block = blocks[key]
        env, _, inv = caller.block_input(block, words, layout)
        events, edges, after, _ = caller.source_step(block, env, initial, words)
        active, (returned,) = edges["return"]
        require([e[0] for e in events] == (["f39"] if key == "b65" else []), "different return source")
        result = returned & 0xffffffff
        bad = [z.Not(active), after != initial]
        if key == "b65":
            expected = caller.word_effect("f39", initial, w, bv(56), None, bv)[0]
            bad.append(result != expected)
        else:
            bad.extend([result != rejections[key], z.And(result != 0, z.ULE(result, EXTENT))])
        queries.prove("seed_" + key + "_result", profile + [inv], z.Or(*bad))
    return {"caller": request, "core_rejection_blocks": rejections, "output_count_block": "b65",
            "output_count_offset": 56, "first_scanner": "f0.b8", "abi_rejection_statuses": [1, 2, 3, 4]}


def run(output, expected_head, *, supplied, manifest, pin):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    parent = tables.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin)
    require(parent["status"] == "zero_workspace_loop_progress_checked"
            and parent["zero_workspace_f0_loop_termination_proved"] is True
            and parent["zero_workspace_f1_termination_from_f0_proved"] is True
            and parent["shape"]["entry_workspace"] == {"bytes": EXTENT, "fill": 0}
            and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "different table scope")
    checked = caller.assemble_program((ROOT / fragments.SOURCE).read_text(encoding="ascii"))
    obj = fragments._bounded_original(output / "compiler.o", compiler.OBJECT_SHA256)
    image = fragments._bounded_original(output / "compiler.so", compiler.IMAGE_SHA256)
    request = caller_request(output / "entry-request", image, rebuild=supplied is None)
    queries = caller.Queries(output / "entry-queries")
    shape = verify(checked, obj, image, request, queries)
    require(len(queries.results) == 17 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete entry verification or changed checkout")
    result = {"schema": "hepta.hia.selfhost-seed-entry.v1", "status": "b1_seed_entry_progress_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": digest(obj), "final_image_sha256": digest(image),
              "table_report_sha256": digest((output / "tables.json").read_bytes()),
              "queries": queries.results, "shape": shape,
              "assumptions": [*parent["assumptions"],
                              "the reviewed Python caller, unmodified private transport and child allocation semantics"],
              "open_obligations": [*parent["open_obligations"], "normal B1 return and correct emitted image"],
              "compiler_executed": False, "execution_authority_granted": False,
              "b1_seed_entry_profile_checked": True, "b1_loop_termination_proved": True,
              "b1_normal_return_proved": False, "b1_compilation_success_proved": False,
              "f1_termination_proved": False, "f0_refinement_proved": False,
              "f0_loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "seed-entry.json", result)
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
    print(json.dumps({"status": report["status"], "entry_queries_replayed": len(report["queries"]),
                      "seed_rebuilt": shape["caller"]["seed_rebuilt"],
                      "b1_loop_termination_proved": True, "b1_normal_return_proved": False,
                      "b1_compilation_success_proved": False}))


if __name__ == "__main__":
    main()
