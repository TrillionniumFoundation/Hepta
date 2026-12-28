"""Exercise different scalar call graphs through the installed HIA checked Worker.

Run using a fresh wheel venv's python -I. The only copied repository inputs
are the pinned qualification client, catalog and two public Core fixtures.
Raw service state and process logs stay in the new private output directory.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from importlib.metadata import distribution, version
import json
import os
from pathlib import Path
import subprocess
import sys
import sysconfig

SOURCE = "f94386a753e5812a18f73afab68d749010ac271d"
PAYLOAD = "4b3a8e0e36aa68249c5f75b8a9b5dff60c33ce03ee29ed4769c08e4bfeb44910"
CLIENT = {
    "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json": "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
    "examples/hia_safe_core/scalar_calls_repeated.core.hepta": "370624f47933ba1979fc3dbcf44282e288435ade29cb452d3d15cd19102eef23",
    "examples/hia_safe_core/scalar_calls_depth4.core.hepta": "97a9eb524590c53266e1c0577e7297bbdff12ce84de6ab30b6668bd253f66d1d",
    "tools/hia_agent_native_qualification.py": "6c3cc066fec04a9a70963c0c974c14a81af73a5dc3a21ae295cfd9dbaab05dbd",
    "tools/hia_agent_native_transport.py": "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4",
    "tools/hia_capability_trace.py": "cd126c3255c39904a879c884fdcf84c0bb5bbcdf4286e817082d3bfc419fd601",
    "tools/hia_core_source_identity.py": "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87",
    "tools/qualify_hia_agent_scalar_call_execution.py": "aa12c9fe275befc60e48d6dbb7a675627e9f64145a6797584cc3edc5aa4e068b",
    "tools/qualify_hia_capability_trace.py": "f6d09382aa5b8920e8e6676424dfba901ca32ccb9747a407501c16663c4a245d",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def prepare(args):
    require(sys.flags.isolated and sys.prefix != sys.base_prefix, "use an isolated venv with python -I")
    require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "clear ambient HIA selectors")
    for name in ("PYTHONHOME", "PYTHONPATH"):
        os.environ.pop(name, None)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    site = Path(sysconfig.get_paths()["purelib"]).resolve()
    require(site.is_relative_to(Path(sys.prefix).resolve()), "unexpected site-packages")
    dist = distribution("hia-core")
    files = {str(p): sha((site / p).read_bytes()) for p in dist.files
             if str(p).startswith("hepta/") and p.suffix != ".pyc"}
    require(dist.version == "0.3.0" and len(files) == 512 and digest(files) == PAYLOAD, "installed payload differs")
    import hepta.cli
    import hepta.hia_agent_worker
    for module in (hepta, hepta.cli, hepta.hia_agent_worker):
        require(Path(module.__file__).resolve().is_relative_to(site), "non-wheel import")
    args.cli = Path(sys.executable).with_name("hia")
    require(args.cli.read_text().splitlines()[0] == "#!" + sys.executable, "CLI outside installed venv")
    require(sha(args.manifest.read_bytes()) == args.sha256, "manifest digest differs")
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    client = args.output / "client"
    for name, pin in CLIENT.items():
        data = (args.client_root / name).read_bytes()
        require(sha(data) == pin, "client digest differs for " + name)
        (client / name).parent.mkdir(parents=True, exist_ok=True)
        (client / name).write_bytes(data)
    os.chdir(client)
    sys.path.insert(0, str(client))


def programs(case):
    original = json.loads(Path(f"examples/hia_safe_core/scalar_calls_{case}.core.hepta").read_bytes())
    changed = deepcopy(original)
    first, last = changed["functions"][0], changed["functions"][-1]
    if case == "repeated":
        # x + 1 + 1 becomes x + 2, including unsigned wraparound.
        call = first["blocks"][0]["ops"][-1]
        call["args"] = ["x"]
        first["blocks"][0]["ops"] = [call]
        ops = last["blocks"][0]["ops"]
        ops[0]["attrs"]["value"] = 2
        ops[0]["out"][0]["name"] = "two"
        ops[1]["args"][1] = "two"
        values = [0, 1, 2, 35, 255, 65536, 131072, 2**31 - 1, 2**31, 2**32 - 2, 2**32 - 1]
        for i in range(256 - len(values)):
            values.append(int(sha(str(i).encode())[:8], 16))
        expected = [(x + 2) % 2**32 for x in values]
        mask = 65536
    else:
        # Inline the two pure forwarding layers, keeping a real direct call.
        first["blocks"][0]["ops"][0]["attrs"]["function"] = last["name"]
        changed["functions"] = [first, last]
        values = list(range(256))
        expected = [(x - 3) % 256 for x in values]
        mask = 64

    # A negative control agrees with the original three examples but diverges
    # when the two adjacent mask bits differ. Its own native proof must never
    # substitute for an all-input relation to the frozen Core.
    bad = deepcopy(changed)
    leaf = bad["functions"][-1]
    block = leaf["blocks"][0]
    for name, opcode, inputs, attrs in (
        ("lo", "const", [], {"value": mask}), ("hi", "const", [], {"value": 2 * mask}),
        ("low", "bit.and", ["x", "lo"], {}), ("high", "bit.and", ["x", "hi"], {}),
        ("twice", "int.add.wrap", ["low", "low"], {}), ("diff", "bit.xor", ["twice", "high"], {}),
        ("modified", "bit.xor", ["result", "diff"], {}),
    ):
        block["ops"].append({"op": opcode, "args": inputs, "attrs": attrs,
                             "out": [{"name": name, "type": leaf["returns"][0]}]})
    block["term"]["values"] = ["modified"]
    require(len(set(values)) == 256, "workload cardinality changed")
    return original, changed, bad, values, expected


def check_execution(run, image, values, artifacts):
    report = run["report"]
    require(run["returncode"] == 0 and run["termination_confirmed"] and run["status"] == "returned",
            "native child did not finish cleanly")
    require(all(report[k] for k in ("complete", "native_code_executed", "fresh_execution_process",
                "fresh_supplied_byte_validation", "original_child_deadline_met")), "incomplete child proof")
    require(report["artifact_sha256"] == image and report["completed_cases"] == report["planned_cases"]
            == len(values), "execution subject or coverage differs")
    for label in ("loaded_before", "loaded_after"):
        loaded = report[label]
        require(loaded["ok"] and all(loaded["claims"][k] for k in (
            "exact_loaded_entry_and_complete_executable_segment_observed",
            "fresh_original_model_obligations_completed", "live_image_matches_fresh_semantic_subject",
            "exact_source_call_inventory_and_supplied_images_bound")), "loaded image observations incomplete")
    observations = report["observations"]
    require(all(row["status"] == "returned" and not row["mismatch"] for row in observations)
            and [row["values"] for row in observations] == [[v] for v in values], "independent oracle mismatch")
    queries = run["execution_queries"]
    require(Counter(q["name"].split("/")[0] for q in queries) == {"preload": 5, "before": 5, "after": 5},
            "incomplete native evidence")
    for q in queries:
        require(sha((artifacts / q["sha256"]).read_bytes()) == q["artifact"]["sha256"] == q["sha256"],
                "native query digest differs")
    return report["worker_pid"]


def compare_object(args, folder, name, document, built, identity, selected):
    source = folder / (name + ".core.hepta")
    target = folder / (name + ".o")
    save(source, document)
    env = dict(os.environ)
    if selected:
        env["HEPTA_HIA_MACHINE_ENCODING_MANIFEST"] = str(args.manifest)
    result = subprocess.run([args.cli, "build", source, "--output", target], env=env,
                            capture_output=True, timeout=60)
    (folder / (name + "-cli.json")).write_bytes(result.stdout)
    (folder / (name + "-cli.err")).write_bytes(result.stderr)
    require(result.returncode == 0 and not result.stderr, "installed CLI failed")
    cli = json.loads(result.stdout)
    require(cli["ok"] and cli["claims"]["direct_machine_code"] and not any(cli["claims"][key]
            for key in ("assembler_used", "llvm_codegen_used", "external_linker_used", "fallback_used")),
            "unexpected CLI route")
    require(built["codegen_backend"] == "hia-direct" and built["linker_used"] and
            not built["llvm_codegen_used"] and not built["external_assembler_used"], "unexpected Worker route")
    store = folder / "state/artifacts"
    rec = json.loads((store / built["build_receipt"]["sha256"]).read_bytes())
    native = rec["native_build"]
    require(rec["installation"] == identity and rec["core_sha256"] == cli["core_sha256"]
            and all(native[k] == cli[k] for k in ("machine_text_sha256", "implementation_sha256")),
            "CLI/Worker binding differs")
    obj = target.read_bytes()
    require(obj == (store / rec["object_sha256"]).read_bytes() and
            sha(obj) == cli["object_sha256"] == rec["object_sha256"], "CLI/Worker objects differ")
    image = (store / built["native_artifact"]["sha256"]).read_bytes()
    require(sha(image) == built["native_artifact"]["sha256"] == native["artifact_sha256"],
            "shared image differs")
    return {"core_sha256": rec["core_sha256"], "object_sha256": sha(obj), "object_bytes": len(obj),
            "text_bytes": native["machine_text_bytes"], "text_sha256": native["machine_text_sha256"],
            "shared_sha256": sha(image), "shared_bytes": len(image)}, native["implementation_sha256"]


def one_run(args, case, selected):
    from hepta.hia_agent_contract import installation_manifest
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_agent_store import AgentRejected
    from hepta.hia_assurance_profile import release_objective
    from hepta.hia_program import verify_program, execute_program
    from hepta.hia_scalar_call_execution_scope import PROFILE, checked_encoding_identity, scalar_call_execution_scope
    from tools.qualify_hia_agent_scalar_call_execution import WorkerTransport, ToolClient, Session

    label = "hia" if selected else "default"
    folder = args.output / (case + "-" + label)
    folder.mkdir()
    state = folder / "state"
    artifacts = state / "artifacts"
    baseline, candidate, counter, values, expected = programs(case)
    entry = baseline["exports"][0]
    unchanged = [0, 35, 255 if case == "depth4" else 2**32 - 1]
    original, wrong = verify_program(baseline), verify_program(counter)
    require(all(execute_program(original, entry, [x])["values"] == execute_program(wrong, entry, [x])["values"]
                for x in unchanged), "counterexample control must match the three original examples")
    cases = [{"function": entry, "arguments": [x], "expected": {"status": "returned", "values": [y]}}
             for x, y in zip(values, expected)]
    flags = ("--scalar-call-encoding-manifest", str(args.manifest),
             "--scalar-call-encoding-manifest-sha256", args.sha256) if selected else ()
    choice = {"encoding_manifest": str(args.manifest), "encoding_manifest_sha256": args.sha256} if selected else {}
    with scalar_call_execution_scope(PROFILE, **choice):
        identity = installation_manifest()
        owner = checked_encoding_identity()
        require((owner and owner["manifest_sha256"] == args.sha256) if selected else owner is None,
                "unexpected encoder selection")
        transport = WorkerTransport(folder, state, identity, encoding_args=flags)
        client = ToolClient(transport)
        session = Session(client, prefix="comparison-" + case)
        objective = release_objective()
        context = session.freeze({"schema": "hepta.hia.agent.workload.v1", "cases": cases,
            "warmup_iterations": 0, "repetitions": 1}, baseline=session.artifact(baseline), objective=objective)
        frozen = session.read_json(context["manifest"])
        acceptance = frozen["acceptance_profile"]
        require(acceptance == session.profiles["checked_release"] and acceptance["id"] == "hia-checked-release-v1",
                "checked release not selected")
        rejections = {}

        def replay(tool, arguments):
            response = client.call(tool, arguments)
            require(client.call(tool, arguments) == response, "replay mismatch for " + tool)
            return response["result"]

        def deny(name, tool, arguments, code, detail=None):
            res = client.call(tool, arguments, expected_status="rejected")
            require(res["error"]["code"] == code and (not detail or detail in res["error"]["message"]),
                    "unexpected rejection for " + name + ": " + res["error"]["code"])
            rejections[name] = code

        def emit(doc, do_replay=False):
            ref = session.import_program(doc)
            admission = session.verify(ref)
            require(admission["checks"][0]["status"] == "proved", "Core admission failed")
            admitted = admission["verification_receipt"]
            emit_args = session.arguments(candidate=ref, backend_profile=session.backend,
                output_kind="shared", codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
                verification_receipts=[admitted])
            build = (replay if do_replay else client.result)("hia_emit", emit_args)
            proof = (replay if do_replay else client.result)("hia_verify", session.arguments(candidate=ref,
                base_program=None, validation_profile=session.profiles["validation_scalar_calls"],
                claims=["lowering_refinement"], subject={"kind": "native_artifact", "backend_profile": session.backend,
                    "native_artifact": build["native_artifact"], "build_receipt": build["build_receipt"]}))
            require(proof["checks"][0]["status"] == "proved", "final native refinement failed")
            return ref, build, [admitted, proof["verification_receipt"]]

        def relation(ref, status):
            proof = session.verify(ref, base=base_ref, claims=["behavior_equivalence"])
            check = proof["checks"][0]
            evidence = json.loads((artifacts / check["evidence_artifact"]["sha256"]).read_bytes())
            require(check["status"] == evidence["outcome"] == status and evidence["deadline_met"]
                    and evidence["method"] == "independent_scalar_call_core_equivalence"
                    and evidence["base_sha256"] == original.sha256 != evidence["candidate_sha256"]
                    and evidence["candidate_sha256"] == ref["sha256"], "non-reflexive relation failed")
            rows = evidence["queries"]
            for row in rows:
                require(sha(row["smt2"].encode()) == row["query_sha256"], "original Core query differs")
            results = [row["result"] for row in rows]
            require(results == ["sat", "unsat", "unsat" if status == "proved" else "sat"],
                    "incomplete Core obligations")
            return proof["verification_receipt"], evidence, results

        def evaluate(build, receipts, *, base=None):
            return session.arguments(baseline_artifact=(base or base_build)["native_artifact"],
                candidate_artifact=build["native_artifact"], build_receipt=build["build_receipt"],
                verification_receipts=receipts)

        base_ref, base_build, base_proofs = emit(baseline)
        ref, build, proofs = emit(candidate, True)
        objects = {}
        for name, doc, product in (("baseline", baseline, base_build), ("candidate", candidate, build)):
            objects[name], impl = compare_object(args, folder, name, doc, product, identity, selected)
            if name == "baseline":
                implementation = impl
            require(impl == implementation, "encoder changed between builds")
        before, after = objects["baseline"], objects["candidate"]
        require(before["core_sha256"] != after["core_sha256"] and before["shared_sha256"] != after["shared_sha256"]
                and before["text_bytes"] > after["text_bytes"] and before["object_bytes"] > after["object_bytes"],
                "expected a smaller, distinct candidate")
        behavior, evidence, proof_results = relation(ref, "proved")
        receipts = [*proofs, behavior]
        bad_ref, bad_build, bad_proofs = emit(counter)
        refuted, negative_evidence, refutation = relation(bad_ref, "refuted")
        witness = negative_evidence["counterexample"]["arguments"]
        wrong_value = execute_program(wrong, entry, witness)["values"]
        base_value = execute_program(original, entry, witness)["values"]
        require(wrong_value != base_value and negative_evidence["counterexample"]["before"]["values"] == base_value
                and negative_evidence["counterexample"]["after"]["values"] == wrong_value, "counterexample replay differs")
        reflexive = session.verify(ref, base=ref, claims=["behavior_equivalence"])
        require(reflexive["checks"][0]["status"] == "proved", "reflexivity control failed")
        missing = "E_HIA_CLAIM_REQUIRED"
        eq = "behavior_equivalence"
        deny("refuted", "hia_evaluate", evaluate(bad_build, [*bad_proofs, refuted]), missing, eq)
        deny("wrong_baseline", "hia_evaluate", evaluate(build, receipts, base=build), "E_HIA_BASELINE")
        deny("omitted_equivalence", "hia_evaluate", evaluate(build, proofs), missing, eq)
        deny("reflexive_substitution", "hia_evaluate", evaluate(build, [*proofs, reflexive["verification_receipt"]]),
             missing, eq)
        deny("omitted_native", "hia_evaluate", evaluate(build, [proofs[0], behavior]), missing, "lowering_refinement")
        deny("foreign_receipt", "hia_evaluate", evaluate(build, [proofs[0], base_proofs[1], behavior]),
             "E_HIA_RECEIPT_BINDING")
        evaluated = replay("hia_evaluate", evaluate(build, receipts))
        m = json.loads((artifacts / evaluated["measurements"]["sha256"]).read_bytes())
        require(m["outcome"] == evaluated["outcome"] and m["planned_workload_complete"]
                and m["metric"] == "artifact_bytes" and int(m["baseline_value"]) == before["shared_bytes"]
                and int(m["candidate_value"]) == after["shared_bytes"], "evaluation metrics differ")
        require(m["outcome"] in ("improved", "unchanged") and
                (case != "depth4" or m["outcome"] == "improved"), "shared image size requirement failed")
        slot = "comparison-" + case

        def adoption(proof_refs):
            return session.arguments(target_slot=slot, expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=build["native_artifact"], evaluation_receipt=evaluated["evaluation_receipt"],
                verification_receipts=proof_refs)

        deny("adopt_without_equivalence", "hia_adopt", adoption(proofs), missing, eq)
        deny("adopt_with_reflexivity", "hia_adopt", adoption([*proofs, reflexive["verification_receipt"]]), missing, eq)
        adopted = replay("hia_adopt", adoption(receipts))
        require(adopted["active_artifact"] == build["native_artifact"], "wrong artifact published")
        service = HIAAgentService(state)
        try:
            lease = service.acquire_slot(slot)
        finally:
            service.close()
        service = HIAAgentService(state)
        try:
            active = service.invoke_lease(lease, entry, [35])
            require(active["status"] == "returned" and active["values"] == [expected[values.index(35)]],
                    "reopened slot returned wrong value")
            retained, _ = service.store.get_json(active["execution_receipt"], kind="lease-execution-receipt")
            service.release_slot(lease)
            try:
                service.invoke_lease(lease, entry, [35])
            except AgentRejected as error:
                require(error.code == "E_HIA_LEASE", "wrong lease rejection")
                rejections["released_lease"] = error.code
            else:
                raise ValueError("released lease remained executable")
        finally:
            service.close()
        pids = [check_execution(m["native_runs"][key]["normal"], obj["shared_sha256"], expected, artifacts)
                for key, obj in objects.items()]
        pids.append(check_execution(retained["outcome"], after["shared_sha256"], active["values"], artifacts))
        require(len(set(pids)) == 3 and installation_manifest() == identity and checked_encoding_identity() == owner,
                "child reuse or installation drift")
        for path in artifacts.iterdir():
            require(path.is_file() and not path.is_symlink() and sha(path.read_bytes()) == path.name,
                    "stored artifact digest mismatch")
        save(folder / "records.json", client.records)
        save(folder / "lease.json", active)
        result = {"installation": identity, "owner": owner, "implementation_sha256": implementation,
            "profile": acceptance, "builds": objects, "outcome": m["outcome"], "worker_calls": transport.count,
            "inputs": len(values), "workload_sha256": digest(cases), "oracle_output_sha256": digest(expected),
            "all_input_relation": evidence["method"], "proof": proof_results, "refutation": refutation,
            "counterexample": {"input": witness, "baseline": base_value, "divergent": wrong_value},
            "counterexample_agrees_on_original_three_examples": True, "rejections": rejections,
            "distinct_execution_children": len(pids), "execution_queries": 45, "loaded_checks": 6,
            "lease_result": active["values"], "exact_replay_pairs": 4}
        save(folder / "result.json", result)
        return result


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for field in ("client_root", "manifest", "output"):
        setattr(args, field, getattr(args, field).absolute())
    return args

def main():
    args = options()
    prepare(args)
    results = {}
    for case in ("depth4", "repeated"):
        runs = {}
        for selected in (False, True):
            label = "hia" if selected else "default"
            print("Running", case, label, flush=True)
            runs[label] = one_run(args, case, selected)
        default, hia = runs["default"], runs["hia"]
        require(default["implementation_sha256"] != hia["implementation_sha256"]
                and default["installation"]["backend_sha256"] != hia["installation"]["backend_sha256"],
                "encoder identity did not change")
        for key in ("builds", "inputs", "workload_sha256", "oracle_output_sha256", "outcome", "lease_result",
                    "all_input_relation", "proof", "refutation", "rejections"):
            require(default[key] == hia[key], "differential mismatch: " + key)
        results[case] = runs
    require(sha(args.manifest.read_bytes()) == args.sha256, "manifest changed")
    report = {"status": "PASS", "source": SOURCE, "wheel_payload_sha256": PAYLOAD,
        "python": sys.version.split()[0], "z3": version("z3-solver"), "jsonschema": version("jsonschema"),
        "script_sha256": sha(Path(__file__).read_bytes()), "results": results,
        "runtime_mcp_qualified": False, "performance_superiority_claimed": False}
    save(args.output / "report.json", report)
    print("PASS", flush=True)


if __name__ == "__main__":
    main()
