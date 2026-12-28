"""Check the original complete compiler's scalar or internal buffer closures without loading it."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, validate_safe_core_artifact
from hepta.hia_safe_core_compiler import (
    SOURCE_SHA256, CORE_SHA256, OBJECT_SHA256, IMAGE_SHA256, LAYOUT, PROFILE, ENTRIES, FOREIGN,
    BUFFER_LAYOUT, BUFFER_PROFILE, BUFFER_ENTRIES, PARTIAL_WRITES)
from tools.qualify_hia_capability_trace import checkout_identity

SOURCE = "examples/hia_bootstrap/selfhost.hepta"
FILES = tuple(sorted({*(str(p.relative_to(ROOT)) for p in (ROOT / "hepta").rglob("*.py")
                        if "_data" not in p.parts), SOURCE, "examples/hia_bootstrap/machine_encoding.hepta",
                       "tools/qualify_hia_selfhost_scalar_fragments.py", "tools/qualify_hia_capability_trace.py",
                       "tools/hia_core_source_identity.py", "docs/HIA_SELFHOST_SCALAR_FRAGMENTS.md",
                       "tests/test_hia_safe_core_compiler.py"}))


def require(value, message):
    if not value:
        raise ValueError(message)


def write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def _reachable(graph, root):
    pending, done = [root], set()
    while pending:
        item = pending.pop()
        if item not in done:
            done.add(item)
            pending.extend(graph[item])
    return done


def _cycles(graph):
    """Mutually reachable sets including self-loops. The inventory is finite."""
    reached = {n: _reachable(graph, n) for n in graph}
    done, result = set(), []
    for node in graph:
        if node not in done:
            component = sorted(k for k in reached[node] if node in reached[k])
            done.update(component)
            if len(component) > 1 or node in graph[node]:
                result.append(component)
    return result


def inventory(program, *, internal_buffers=False):
    entries = BUFFER_ENTRIES if internal_buffers else ENTRIES
    graph, rows, totals = {}, {}, Counter()
    for fn in program.as_dict()["functions"]:
        name = fn["name"]
        edges, targets, counts = {}, [], Counter()
        for block in fn["blocks"]:
            term = block["term"]
            require(term["op"] in ("ret", "trap", "jump", "branch"), "unexpected control transfer")
            edges[block["id"]] = ([term["target"]] if term["op"] == "jump" else
                [term[k]["target"] for k in ("then", "else")] if term["op"] == "branch" else [])
            for op in block["ops"]:
                counts[op["op"]] += 1
                if op["op"] == "call":
                    targets.append(op["attrs"]["function"])
        totals.update(counts)
        graph[name] = set(targets)
        rows[name] = {"operations": sum(counts.values()), "opcodes": dict(counts), "blocks": len(edges),
                      "call_sites": dict(Counter(targets)), "cyclic_block_components": _cycles(edges)}
    reached = _reachable(graph, "f0")
    summary = {"functions": len(graph), "blocks": sum(row["blocks"] for row in rows.values()),
        "operations": sum(totals.values()), "call_sites": totals["call"],
        "distinct_call_edges": sum(map(len, graph.values())), "functions_reachable_from_f0": len(reached),
        "recursive_function_components": _cycles(graph),
        "functions_with_cfg_cycles": [k for k in rows if rows[k]["cyclic_block_components"]],
        "selected_entries_reachable_from_f0": [k for k in entries if k in reached],
        "selected_unique_source_operations": sum(rows[k]["operations"] for k in entries)}
    if internal_buffers:
        # These are syntactic calls into the bodies, not verified call sites.
        summary.update(call_sites_targeting_selection_by_function={
            name: sum(row["call_sites"].get(name, 0) for row in rows.values()) for name in entries},
            f0_direct_calls_targeting_selection={name: rows["f0"]["call_sites"].get(name, 0) for name in entries},
            caller_contracts_established_at_those_sites=False)
    return {"summary": summary, "functions": rows, "opcodes": dict(totals)}


def prove_entries(output, program, obj, final, *, internal_buffers=False):
    import z3
    result = {}
    entries, layout, profile = ((BUFFER_ENTRIES, BUFFER_LAYOUT, BUFFER_PROFILE)
                                if internal_buffers else (ENTRIES, LAYOUT, PROFILE))
    timeout_ms = 60000 if internal_buffers else 15000
    for entry in entries:
        case = output / entry
        case.mkdir()
        raw = validate_safe_core_artifact(program, obj, final, foreign_buffer_exports=FOREIGN,
            artifact_layout=layout, profile_version=2, timeout_ms=timeout_ms, compiler_entry=entry, query_directory=case / "queries")
        write(case / "validation.json", raw)
        subject = raw["subject"]
        symbol = "__hia_native_fn_" + entry[1:] if internal_buffers else entry
        if internal_buffers:
            require(raw["claims"]["internal_buffer_closure_checked"] is True
                    and raw["claims"]["public_wrapper_checked"] is False
                    and subject["compiler_fragment"]["entry"] == entry, "wrong internal proof scope")
            expected = (*ARTIFACT_OBLIGATIONS, ("compiler_buffer_absolute_bounds_width_1", "unsat"),
                        ("compiler_buffer_absolute_bounds_width_8", "unsat"),
                        ("compiler_buffer_return_reachable", "sat"),
                        ("compiler_buffer_abort_reachable", "sat"))
            if entry in PARTIAL_WRITES:
                expected += (("compiler_buffer_changed_bytes_before_abort_reachable", "sat"),)
        else:
            require(raw["claims"]["all_selected_inputs_return"], "missing scalar return proof")
            expected = (*ARTIFACT_OBLIGATIONS, ("compiler_scalar_entry_always_returns", "unsat"))
        require(raw["ok"] is True and raw["complete"] is True and raw["status"] == "smt_validated"
                and raw["profile"] == profile and subject["entry_symbol"] == symbol
                and subject["artifact_layout"] == layout and raw["image_binding"]["entry_symbol"] == symbol
                and subject["object_sha256"] == OBJECT_SHA256 and subject["final_image_sha256"] == IMAGE_SHA256
                and subject["core_sha256"] == CORE_SHA256
                and raw["checker"]["producer_reemission_used"] is False
                and raw["claims"]["execution_authority_granted"] is False
                and raw["claims"]["f0_refinement_proved"] is False, "incomplete compiler entry proof")
        require(len(raw["obligations"]) == len(expected), "wrong obligation count")
        for i, (row, (name, answer)) in enumerate(zip(raw["obligations"], expected)):
            require(row["name"] == name and row["expected"] == row["result"] == answer
                    and row["query_file"] == f"{i:02d}-{name}.smt2", "unexpected obligation inventory")
            data = (case / "queries" / row["query_file"]).read_bytes()
            require(sha256(data).hexdigest() == row["query_sha256"], "query digest mismatch")
            solver = z3.Solver(ctx=z3.Context())
            solver.set(timeout=timeout_ms)
            solver.from_string(data.decode("utf8"))
            require(str(solver.check()) == answer, "independent solver replay differs")
        result[entry] = {"status": raw["status"], "obligation_count": len(expected), "fresh_replays": len(expected),
            "validation_sha256": sha256((case / "validation.json").read_bytes()).hexdigest(),
            "source_closure": subject["compiler_fragment"]["functions"], "model_counts": raw["model_counts"],
            "query_sha256": [q["query_sha256"] for q in raw["obligations"]]}
    return result


def _bounded_original(path, digest):
    with path.open("rb") as stream:
        raw = stream.read(8 * 1024 * 1024 + 1)
    require(len(raw) <= 8 * 1024 * 1024 and sha256(raw).hexdigest() == digest, "different supplied compiler bytes")
    return raw


def run(output, expected_head, *, supplied, manifest, pin, internal_buffers=False):
    require(type(internal_buffers) is bool, "explicit buffer profile choice required")
    before = checkout_identity(expected_head, required_sources=FILES)
    source = (ROOT / SOURCE).read_bytes()
    require(sha256(source).hexdigest() == SOURCE_SHA256, "different selfhost assembly")
    program = assemble_program(source.decode("ascii"))
    require(program.sha256 == program.input_sha256 == CORE_SHA256, "different compiler Core")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    (output / "selfhost.hepta").write_bytes(source)
    (output / "selfhost.core.json").write_bytes(program.canonical_bytes)
    shape = inventory(program, internal_buffers=internal_buffers)
    write(output / "inventory.json", shape)
    owner = None
    if supplied is not None:
        require(manifest is None and pin is None, "supplied input checking does not run an encoder")
        obj = _bounded_original(supplied / "compiler.o", OBJECT_SHA256)
        final = _bounded_original(supplied / "compiler.so", IMAGE_SHA256)
        (output / "compiler.so").write_bytes(final)
    else:
        from hepta.hia_machine_encoding_native import CheckedMachineEncoding
        from hepta.hia_machine_x64 import _checked_encoding_scope
        from hepta.hia_program_native import emit_program_machine, compile_program_machine
        require(manifest and pin, "the complete pinned machine encoder is required")
        selection = CheckedMachineEncoding(str(manifest.absolute()), pin)
        selection.check()
        with _checked_encoding_scope(selection.owner):
            image = emit_program_machine(program, foreign_buffer_exports=FOREIGN)
            compile_program_machine(image, program=program, output=output / "compiler.so", linker="ld")
        selection.check()
        require(selection.owner.calls["ret"] > 0 and selection.owner.calls["call_prefix"] > 0,
                "no original machine encoding activity")
        owner = {"identity": dict(selection.identity), "calls": dict(selection.owner.calls)}
        obj, final = image.object_bytes, (output / "compiler.so").read_bytes()
    (output / "compiler.o").write_bytes(obj)
    require(sha256(obj).hexdigest() == OBJECT_SHA256 and sha256(final).hexdigest() == IMAGE_SHA256,
            "compiler input identity changed")
    entries = prove_entries(output, program, obj, final, internal_buffers=internal_buffers)
    require((ROOT / SOURCE).read_bytes() == source and before == checkout_identity(expected_head, required_sources=FILES),
            "qualification source changed")
    result = {"schema": "hepta.hia.selfhost-scalar-fragments.qualification.v1",
        "head": before["head"], "tree": before["tree"], "source_inventory_sha256": before["file_inventory_sha256"],
        "source_sha256": SOURCE_SHA256, "core_sha256": CORE_SHA256,
        "object_sha256": OBJECT_SHA256, "final_image_sha256": IMAGE_SHA256, "encoding": owner,
        "supplied_originals": supplied is not None, "inventory": shape["summary"],
        "entries": entries, "complete": True, "compiler_executed": False, "execution_authority_granted": False,
        "whole_compiler_semantics_proved": False, "f0_refinement_proved": False}
    if internal_buffers:
        result.update(schema="hepta.hia.selfhost-buffer-fragments.qualification.v1",
                      artifact_layout=BUFFER_LAYOUT, public_wrapper_checked=False)
    write(output / "report.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", required=True, type=Path)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--encoding-manifest", type=Path)
    choice.add_argument("--supplied-directory", type=Path)
    parser.add_argument("--encoding-manifest-sha256")
    parser.add_argument("--internal-buffers", action="store_true",
                        help="prove selected hidden buffer closures under their private ABI contract")
    args = parser.parse_args()
    result = run(args.output, args.expected_head, supplied=args.supplied_directory,
                 manifest=args.encoding_manifest, pin=args.encoding_manifest_sha256,
                 internal_buffers=args.internal_buffers)
    print(json.dumps({"complete": result["complete"], "entries": list(result["entries"]),
                      "fresh_replays": sum(v["fresh_replays"] for v in result["entries"].values()),
                      "supplied_originals": result["supplied_originals"]}, sort_keys=True))


if __name__ == "__main__":
    main()
