"""Qualify an explicitly pinned v9 borrowed-word release through fresh Workers."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_scalar_call_execution_scope import (
    BORROWED_PROFILES, BORROWED_RANGES, borrowed_word_execution_scope, checked_encoding_identity)
from tools.hia_agent_native_qualification import Session, ToolClient
from tools.qualify_hia_agent_scalar_call_execution import SOURCE_FILES, WorkerTransport, require, write
from tools.qualify_hia_capability_trace import checkout_identity

SOURCES = SOURCE_FILES + ("tools/qualify_hia_agent_borrowed_execution.py",
                          "examples/hia_bootstrap/machine_encoding.hepta", "docs/HIA_CHECKED_RELEASE.md")


def qualify(output, profile, manifest, pin, head):
    state, slot = output / "state", "borrowed-release"
    with borrowed_word_execution_scope(profile, encoding_manifest=str(manifest), encoding_manifest_sha256=pin):
        checkout = checkout_identity(head, required_sources=SOURCES)
        identities = installation_manifest()
        worker = WorkerTransport(output, state, identities, borrowed_profile=profile, encoding_args=(
            "--borrowed-word-encoding-manifest", str(manifest), "--borrowed-word-encoding-manifest-sha256", pin))
        client = ToolClient(worker)
        result = {"schema": "hepta.hia.agent.borrowed-word-execution-qualification.v1",
            "execution_profile": profile, "source_checkout": checkout, "installation": identities,
            "machine_encoding": checked_encoding_identity(), "runtime_mcp_qualified": False, "complete": False}

        def replay(tool, arguments):
            response = client.call(tool, arguments)
            require(client.call(tool, arguments) == response, tool + " replay changed")
            return response["result"]

        try:
            s = Session(client, prefix=slot)
            resources = s.manifest["resources"]
            release = s.read_json(resources["checked_release"])
            example = s.read_json(resources["examples"])
            require(release["available"] and release["execution_profile"] == example["execution_profile"] == profile,
                    "worker did not select the requested borrowed execution profile")
            frozen = s.freeze(example["workload"], baseline=s.artifact(example["core"]), objective=example["objective"])
            context = s.read_json(frozen["manifest"])
            require(context["acceptance_profile"] == s.profiles["checked_release"], "release selection missing")
            result["acceptance_profile"] = context["acceptance_profile"]
            c = s.import_program(example["core"])
            core = s.verify(c, base=c, claims=["core_admission", "behavior_equivalence"])
            require([row["status"] for row in core["checks"]] == ["proved", "proved"], "Core claims incomplete")
            receipts = [core["verification_receipt"]]
            build = replay("hia_emit", s.arguments(candidate=c, backend_profile=s.backend, output_kind="shared",
                codegen={"kind": "canonical", "lowering_profile": s.profiles["lowering"]}, verification_receipts=receipts))
            artifact = build["native_artifact"]
            evaluation = {"baseline_artifact": artifact, "candidate_artifact": artifact,
                          "build_receipt": build["build_receipt"]}
            # Without the exact native proof, do not start an evaluation or consume the release slot.
            denied = client.call("hia_evaluate", s.arguments(**evaluation, verification_receipts=receipts),
                                 expected_status="rejected")
            require(denied["error"]["code"] == "E_HIA_CLAIM_REQUIRED"
                    and "lowering_refinement" in denied["error"]["message"], "missing native proof did not fail closed")
            result["missing_proof_rejected"] = denied["error"]["code"]
            proof = replay("hia_verify", s.arguments(candidate=c, base_program=None, claims=["lowering_refinement"],
                validation_profile=release["native_validation_profile"], subject={"kind": "native_artifact",
                    "backend_profile": s.backend, "native_artifact": artifact, "build_receipt": build["build_receipt"]}))
            require(proof["checks"][0]["status"] == "proved", "borrowed refinement did not complete")
            receipts = [*receipts, proof["verification_receipt"]]
            evaluated = replay("hia_evaluate", s.arguments(**evaluation, verification_receipts=receipts))
            measurements = s.read_json(evaluated["measurements"])
            write(output / "measurements.json", measurements)
            require(evaluated["planned_workload_complete"] is True and evaluated["outcome"] == "unchanged",
                    "borrowed evaluation did not complete its original workload")
            normal = [measurements["native_runs"][k]["normal"] for k in ("baseline", "candidate")]
            children = {row["report"]["worker_pid"] for row in normal}
            require(len(children) == 2 and all(len(row["execution_queries"]) == 15 and row["buffer_snapshots"]
                    for row in normal), "each execution requires independent original queries and snapshots")
            adopt = replay("hia_adopt", s.arguments(target_slot=slot, expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=artifact, evaluation_receipt=evaluated["evaluation_receipt"],
                verification_receipts=receipts))
            require(adopt["current"] == {"generation": "1", "epoch": "1"}, "unexpected adopted generation")
            service = HIAAgentService(state)
            try:
                lease = service.acquire_slot(slot)
            finally:
                service.close()
            rollback = replay("hia_rollback", s.arguments(target_slot=slot, expected_current=adopt["current"],
                retained_generation="0", reason="restore retained baseline with one active lease"))
            require(rollback["current"] == {"generation": "0", "epoch": "2"}, "rollback generation differs")
            service = HIAAgentService(state)
            try:
                case = example["workload"]["cases"][0]
                actual = service.invoke_lease(lease, case["function"], case["arguments"])
                require(actual["generation"] == "1" and actual["status"] == "returned" and actual["values"] == [0],
                        "reopened lease lost its pinned generation or returned a different value")
                retained, _ = service.store.get_json(actual["execution_receipt"], kind="lease-execution-receipt")
                write(output / "lease-execution.json", retained)
                outcome = retained["outcome"]
                require(outcome["report"]["worker_pid"] not in children and len(outcome["execution_queries"]) == 15,
                        "future lease did not discharge the original obligations in its own child")
                target = actual["buffers"][-1]
                data, _ = service.store.get(target["artifact"], kind="invocation-buffer")
                expected = bytes.fromhex("0102030405060708") if profile == BORROWED_RANGES else (17).to_bytes(8, "big")
                require(data == expected, "external target bytes differ")
                service.release_slot(lease)
                try:
                    service.invoke_lease(lease, case["function"], case["arguments"])
                except AgentRejected as error:
                    require(error.code == "E_HIA_LEASE", "released lease refused for another reason")
                    result["released_lease_rejected"] = error.code
                else:
                    raise ValueError("released lease remained callable")
                require(service.inspect_slot(slot)["in_flight_leases"] == 0, "outstanding leases after release")
            finally:
                service.close()
            require(installation_manifest() == identities and checkout_identity(head, required_sources=SOURCES) == checkout,
                    "installation or source checkout changed during borrowed qualification")
            result.update(complete=True, worker_requests=worker.count, native_artifact_sha256=artifact["sha256"],
                target_buffer_sha256=sha256(data).hexdigest(), actual_owned_children=3, retained_execution_queries=45,
                replayed=["hia_emit", "hia_verify", "hia_evaluate", "hia_adopt", "hia_rollback"],
                durable_lease_reopened=True, adopted=adopt["current"], restored=rollback["current"],
                original_native_cap_ms=10000, original_memory_cap_bytes=536870912)
        finally:
            write(output / "report.json", result)
            write(output / "tool-records.json", client.records)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--borrowed-word-execution-profile", required=True, choices=BORROWED_PROFILES)
    parser.add_argument("--borrowed-word-encoding-manifest", type=Path, required=True)
    parser.add_argument("--borrowed-word-encoding-manifest-sha256", required=True)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = qualify(args.output.resolve(), args.borrowed_word_execution_profile,
                     args.borrowed_word_encoding_manifest.absolute(),
                     args.borrowed_word_encoding_manifest_sha256, args.expected_head)
    print(json.dumps({key: report[key] for key in ("execution_profile", "worker_requests", "complete")}))


if __name__ == "__main__":
    main()
