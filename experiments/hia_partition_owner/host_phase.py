"""Hosted admission/reference/VM and post-owner audit; never loads an image."""
from __future__ import annotations
from hashlib import sha256
import json, os, resource, struct, sys
from pathlib import Path


def require(value, message):
    if not value:
        raise ValueError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def save(path, raw):
    with Path(path).open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def json_save(path, value):
    save(path, wire(value) + b"\n")


def fixture(name, n, graph, *, root_last=False, weights=False):
    """Construct ordinary Core, then require the actual independent verifier."""
    functions = []
    for i in range(n):
        params = ([{"name": "v0", "type": "readbuf"},
                   {"name": "v1", "type": "mutbuf"},
                   {"name": "v2", "type": "mutbuf"}] if i == 0
                  else [{"name": "v0", "type": "u32"}])
        next_name = len(params)
        result_name = "v" + str(next_name)
        ops = [{"op": "const", "args": [], "attrs": {"value": i},
                "out": [{"name": result_name, "type": "u32"}]}]
        next_name += 1
        for target in graph.get(i, []):
            destination = "v" + str(next_name)
            ops.append({"op": "call", "args": [result_name],
                "attrs": {"function": "f" + str(target)},
                "out": [{"name": destination, "type": "u32"}]})
            result_name = destination
            next_name += 1
        for j in range(i % 7 if weights else 0):
            result_name = "v" + str(next_name)
            next_name += 1
            ops.append({"op": "const", "args": [], "attrs": {"value": j},
                        "out": [{"name": result_name, "type": "u32"}]})
        functions.append({"name": "f" + str(i), "params": params, "returns": ["u32"],
            "effects": ["read", "write", "trap"] if i == 0 else [], "entry": "b0",
            "blocks": [{"id": "b0", "params": params, "ops": ops,
                        "term": {"op": "ret", "values": [result_name]}}]})
    if root_last:
        functions = functions[1:] + functions[:1]
    return {"schema": "hepta.hia.program.v9", "module": name, "functions": functions}


def real_documents(source, candidate):
    from hepta.hia_agent_assembly import assemble_program
    cases = [
        ("core-isolated4", fixture("isolated", 4, {}), False),
        ("core-chain8", fixture("chain", 8, {i: [i + 1] for i in range(7)}), False),
        ("core-scc8", fixture("scc", 8, {0: [1, 4], 1: [2], 2: [1], 4: [5]}), False),
        ("core-weighted16", fixture("weighted", 16, {i: [i + 1] for i in range(15)}, weights=True), False),
        ("core-root-last8", fixture("reordered", 8, {0: [1, 3], 3: [4]}, root_last=True), False),
        ("core-chain128", fixture("chain128", 128, {i: [i + 1] for i in range(127)}), False),
        ("core-chain160", fixture("chain160", 160, {i: [i + 1] for i in range(159)}), False),
        ("core-star160-module-record-refusal", fixture("star160", 160, {0: list(range(1, 160))}), True),
    ]
    for name, path in (("core-actual-compiler", source / "examples/hia_bootstrap/selfhost.hepta"),
                       ("core-partition-candidate", candidate / "partition_owner_candidate.hepta")):
        cases.append((name, assemble_program(path.read_bytes()).as_dict(), False))
    return cases


def oracle_bytes(capture, workspace, facts):
    names = capture.function_names
    owner = {fn["name"]: i for i, module in enumerate(workspace["modules"])
             for fn in module["core"]["functions"]}
    components = {name: i for i, group in enumerate(facts["SCCs"]) for name in group}
    header = struct.unpack_from("<8Q", capture.graph_input)
    return (struct.pack("<8Q", int.from_bytes(b"HIAPAO01", "little"), len(names), header[2],
                        4, header[4], len(facts["SCCs"]), header[5], header[6])
            + struct.pack("<" + str(len(names)) + "Q", *(owner[name] for name in names))
            + struct.pack("<" + str(len(names)) + "Q", *(components[name] for name in names)))


def vm_call(checked, raw, output_bytes, scratch_bytes):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    initial_output = b"\xa5" * output_bytes
    initial_scratch = bytes(min(65536, scratch_bytes)) + b"\xa5" * max(0, scratch_bytes - 65536)
    roots = (_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(initial_output)),
             _Owner(-3, bytearray(initial_scratch)))
    machine = _Machine(checked, 10_000_000, 16 << 20, None, 128)
    fn = next(fn for fn in checked.as_dict()["functions"] if fn["name"] == "f0")
    values = machine.invoke(fn, [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])
    require(len(values) == 1 and type(values[0]) is int and 0 <= values[0] <= 0xffffffff,
            "VM did not return one u32")
    report = machine.report("f0", "returned", values, external_roots=roots)
    require(bytes(roots[0].data) == raw, "VM changed source bytes")
    require(not machine.owners and not machine.chains and machine.loans_started == machine.loans_ended,
            "VM leaked an owned resource")
    out, scratch = bytes(roots[1].data), bytes(roots[2].data)
    require(scratch[65536:] == initial_scratch[65536:], "VM crossed scratch tail")
    returned = values[0]
    if returned >= 0xfffffffa:
        require(out == initial_output, "VM refusal changed output")
    else:
        require(returned <= output_bytes and out[returned:] == initial_output[returned:],
                "VM wrote beyond returned extent")
    return returned, out, scratch, report


def admit_and_vm(source, candidate, output, plan):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from experiments.hia_word64_consumers.word64_consumer_partition import partition_document
    import partition_host_audit as audit
    raw = (candidate / "partition_owner_candidate.hepta").read_bytes()
    checked = assemble_program(raw)
    construction = json.loads((candidate / "construction.core.json").read_bytes())
    require(checked.as_dict() == construction, "actual Core admission differs from frozen construction")
    data = checked.as_dict()
    counts = {"functions": len(data["functions"]),
        "blocks": sum(len(f["blocks"]) for f in data["functions"]),
        "ops": sum(len(b["ops"]) for f in data["functions"] for b in f["blocks"])}
    require(counts == {"functions": 12, "blocks": 170, "ops": 661}, "candidate structural identity differs")
    save(output / "candidate.admitted.core.json", wire(data))
    protocol = json.loads((candidate / "selected-model-cases.json").read_bytes())
    require(len(protocol) == 59 and len({x["name"] for x in protocol}) == 59, "fixed protocol case inventory differs")
    cases = [{**row, "scope": "RAW_PROTOCOL_NOT_CORE_PROGRAM", "source": "root-model-only",
              "output_bytes": row.get("output_bytes", 2688),
              "scratch_bytes": row.get("scratch_bytes", 65600)} for row in protocol]
    captures = {}
    for name, document, reject_module in real_documents(source, candidate):
        admitted = verify_program(document)
        capture = audit.capture_document(admitted.as_dict())
        captures[name] = capture
        expected, expected_rejection = None, None
        if reject_module:
            try:
                partition_document(admitted.as_dict(), namespace="compiler", parts=4)
            except ValueError as exc:
                require(str(exc) == "module definitions plus typed imports exceed unchanged 128 records",
                        "different original module rejection")
                expected_rejection = str(exc)
            else:
                raise ValueError("original per-module 128 records refusal was lost")
        else:
            workspace, facts = partition_document(admitted.as_dict(), namespace="compiler", parts=4)
            expected = oracle_bytes(capture, workspace, facts)
            save(output / (name + ".reference.workspace.json"), audit.wire(workspace))
            save(output / (name + ".reference.facts.json"), audit.wire(facts))
        save(output / (name + ".core.json"), capture.canonical_core)
        cases.append({"name": name, "scope": "ACTUALLY_ADMITTED_CORE", "source": "original-host-oracle",
            "input_hex": capture.graph_input.hex(), "expected_return": 64 + 16 * len(capture.function_names),
            "expected_output_hex": None if expected is None else expected.hex(),
            "output_bytes": 2688, "scratch_bytes": 65600,
            "expected_host_refusal": expected_rejection,
            "counts": json.loads(capture.counts_json), "core_sha256": digest(capture.canonical_core)})
    require(len(cases) == 69, "real Core/protocol inventory differs")
    vm_names = set(plan["vm_protocol_names"])
    vm_results = []
    for row in cases:
        if row["scope"] != "ACTUALLY_ADMITTED_CORE" and row["name"] not in vm_names:
            continue
        result, out, work, report = vm_call(checked, bytes.fromhex(row["input_hex"]),
                                           row["output_bytes"], row["scratch_bytes"])
        require(result == row["expected_return"], "VM exact return mismatch: " + row["name"])
        expected = row["expected_output_hex"]
        if expected is not None:
            require(out[:result] == bytes.fromhex(expected), "VM reference bytes differ: " + row["name"])
        if row["name"] in captures:
            try:
                bound = audit.consume_owner_call(captures[row["name"]], result, out, work)
            except ValueError as exc:
                require(row.get("expected_host_refusal") == str(exc), "unexpected VM consumer refusal")
            else:
                require(row.get("expected_host_refusal") is None, "VM bypassed per-module refusal")
                require(bound.supplied_result == out[:result], "VM supplied decision bytes not consumed")
            if expected is None:
                row["expected_output_hex"] = out[:result].hex()
                row["source"] = "VM-output-with-original-host-module-refusal"
        save(output / (row["name"] + ".vm.output.bin"), out)
        save(output / (row["name"] + ".vm.workspace.bin"), work)
        vm_results.append({"name": row["name"], "return_u32": result,
            "output_sha256": digest(out), "workspace_sha256": digest(work), "report": report})
    require(len(vm_results) == len(vm_names) + 10, "VM inventory differs")
    json_save(output / "CASES.json", cases)
    json_save(output / "VM_RESULTS.json", vm_results)
    result = {"status": "CORE_ADMISSION_AND_VM_COMPLETE", "candidate_core_admitted": True,
        "counts": counts, "cases": len(cases), "actual_core_cases": 10, "protocol_only_cases": 59,
        "vm_cases": len(vm_results), "native_executed": False, "whole_toolchain_self_hosted": False}
    json_save(output / "RESULT.json", result)
    print(json.dumps(result, sort_keys=True), flush=True)


def audit_native(source, candidate, output, plan, task):
    import partition_host_audit as audit
    cases = json.loads((task / "host-admission/CASES.json").read_bytes())
    by_name = {row["name"]: row for row in cases}
    vm = {row["name"]: row for row in json.loads((task / "host-admission/VM_RESULTS.json").read_bytes())}
    all_rows, real_bound, refused, consumer_negatives = [], [], [], []
    for phase in ("native-protocol-a", "native-protocol-b", "native-real-core"):
        proof = json.loads((task / phase / "RECONCILED.json").read_bytes())
        require(proof["status"] == "RECONCILED_AFTER_ECHILD" and proof["complete"] is True,
                "parent did not complete immutable reconciliation")
        result = json.loads((task / phase / "RESULT.json").read_bytes())
        for record in result["observations"]:
            name = record["name"]
            row = by_name[name]
            returned = record["result_u64"]
            require(returned == row["expected_return"], "native exact return differs: " + name)
            out_raw = (task / phase / record["output_storage"]).read_bytes()
            work_raw = (task / phase / record["workspace_storage"]).read_bytes()
            out, work = out_raw[16:-16], work_raw[16:-16]
            require(digest(out) == record["output_sha256"] and digest(work) == record["workspace_sha256"],
                    "native retained buffers differ")
            require(len(out) == row["output_bytes"] and len(work) == row["scratch_bytes"], "native extent differs")
            require(work[65536:] == b"\xa5" * max(0, len(work) - 65536), "native scratch tail changed")
            if returned >= 0xfffffffa:
                require(out == b"\xa5" * len(out), "native refusal changed output")
            else:
                require(out[:returned] == bytes.fromhex(row["expected_output_hex"])
                        and out[returned:] == b"\xa5" * (len(out) - returned), "native decision/tail differs")
            if name in vm:
                require(digest(out) == vm[name]["output_sha256"]
                        and digest(work) == vm[name]["workspace_sha256"], "VM/native complete buffers differ")
            if row["scope"] == "ACTUALLY_ADMITTED_CORE":
                document = json.loads((task / "host-admission" / (name + ".core.json")).read_bytes())
                capture = audit.capture_document(document)
                require(capture.graph_input == bytes.fromhex(row["input_hex"]), "real Core capture changed")
                try:
                    bound = audit.consume_owner_call(capture, returned, out, work)
                except ValueError as exc:
                    require(row.get("expected_host_refusal") == str(exc), "unexpected native consumer refusal")
                    refused.append({"name": name, "error": str(exc), "native_partition_result_consumed": True})
                else:
                    require(row.get("expected_host_refusal") is None, "native bypassed old module limit")
                    require(bound.supplied_result == out[:returned], "native decision was not consumed")
                    save(output / (name + ".native-decided.workspace.json"), bound.workspace)
                    save(output / (name + ".native-decided.facts.json"), bound.facts)
                    save(output / (name + ".consumer-audit.json"), bound.audit)
                    real_bound.append({"name": name, "workspace_sha256": digest(bound.workspace),
                                       "facts_sha256": digest(bound.facts), "body_bytes_preserved": True})
                    if name == "core-isolated4":
                        header = bytearray(out)
                        header[8] ^= 1
                        decision = bytearray(out)
                        decision[64] ^= 1
                        output_tail = out[:-1] + bytes([out[-1] ^ 1])
                        scratch_tail = work[:-1] + bytes([work[-1] ^ 1])
                        for tag, ret, altered_out, altered_work in (
                                ("wrong-header", returned, bytes(header), work),
                                ("wrong-owner-decision", returned, bytes(decision), work),
                                ("output-tail", returned, output_tail, work),
                                ("scratch-tail", returned, out, scratch_tail),
                                ("dirty-high-RAX", returned + (1 << 32), out, work),
                                ("refusal-with-written-output", 0xffffffff, out, work)):
                            try:
                                audit.consume_owner_call(capture, ret, altered_out, altered_work)
                            except ValueError as exc:
                                consumer_negatives.append({"case": tag, "rejected": True, "error": str(exc)})
                            else:
                                raise ValueError("consumer accepted the altered actual native result: " + tag)
            all_rows.append({"name": name, "return_u32": returned, "scope": row["scope"],
                             "native_owner_phase": phase, "matched_vm": name in vm})
    require(len(all_rows) == 69 and len({r["name"] for r in all_rows}) == 69,
            "native case inventory incomplete")
    require(len(real_bound) == 9 and len(refused) == 1, "native actual consumption inventory differs")
    require(len(consumer_negatives) == 6, "actual-result consumer refusal inventory differs")
    result = {"status": "NATIVE_PARTITION_DECISION_EQUIVALENCE_COMPLETE", "complete": True,
        "actual_native_cases": len(all_rows), "actual_core_accepted_workspaces": real_bound,
        "actual_core_per_module_refusals": refused, "case_results": all_rows,
        "actual_result_consumer_negative_controls": consumer_negatives,
        "original_host_oracle_used_only_for_comparison": True,
        "native_partition_decisions_consumed": True, "host_fallback_used": False,
        "hosted_graph_weight_capture_retained": True, "hosted_body_json_serialization_retained": True,
        "whole_toolchain_self_hosted": False, "installed_authority": False,
        "target_compiler_executed": False, "production_selection_changed": False}
    json_save(output / "RESULT.json", result)
    print(json.dumps({"status": result["status"], "cases": len(all_rows)}, sort_keys=True), flush=True)


def main():
    require(len(sys.argv) == 5, "phase/request/hash/output required")
    phase, request_path, expected, output_path = sys.argv[1:]
    raw = Path(request_path).read_bytes()
    require(digest(raw) == expected, "host phase request changed")
    request = json.loads(raw)
    source, candidate, output, task = (Path(request[k]) for k in ("source", "candidate", "output", "task"))
    require(str(output) == output_path and output.is_dir() and not any(output.iterdir()), "fresh phase output required")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
    sys.path[:0] = [str(source), str(candidate)]
    sys.dont_write_bytecode = True
    if phase == "admit-vm":
        admit_and_vm(source, candidate, output, request)
    elif phase == "audit-native":
        audit_native(source, candidate, output, request, task)
    else:
        raise ValueError("closed hosted phase required")


if __name__ == "__main__":
    main()
