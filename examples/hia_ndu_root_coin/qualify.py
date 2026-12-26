"""Qualify the root-coin Core operator through an unchanged HIA service.

Uses disposable state and real compilation, verification, native execution,
adoption and rollback. The random source and episode coordinator are absent.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback


# Frozen PARAMETERS.json keeps its original logical names and byte identities.
# Only these registered source paths migrate; every payload pin is still checked.
SOURCE_PATHS = {
    "baseline_k0.core.json": "baseline_k0.core.hepta",
    "constant_k32.core.json": "constant_k32.core.hepta",
    "root_coin.core.json": "root_coin.core.hepta",
    "root_coin.hia": "root_coin.hepta"
}


def write_json(path, value):
    data = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    with Path(path).open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--module-root", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    source = args.source_root.resolve(strict=True)
    module = args.module_root.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(source))
    # This disposable qualification selects the normal service, not a live
    # deployment's inherited producer, database or transport configuration.
    cleared = sorted(name for name in os.environ if name.startswith("HEPTA_"))
    for name in cleared:
        del os.environ[name]
    from hepta.hia_agent_service import HIAAgentService
    from tools.hia_agent_native_qualification import ToolClient, Session

    parameters = json.loads((module/"PARAMETERS.json").read_bytes())
    for name, identity in parameters["source_files"].items():
        raw = (module/SOURCE_PATHS.get(name, name)).read_bytes()
        require(len(raw) == identity["bytes"] and sha256(raw).hexdigest() == identity["sha256"], "source identity changed: " + name)
    k = parameters["candidate_threshold"]
    workload = json.loads((module/"boundary_workload.json").read_bytes())
    report = {"schema": "hepta.ndu.native-root-coin.qualification.v1", "status": "running",
              "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "parameters_sha256": sha256((module/"PARAMETERS.json").read_bytes()).hexdigest(),
              "source_policy_sha256": parameters["source_policy_sha256"],
              "threshold": k, "cleared_environment_variable_names": cleared,
              "native_execution": True, "live_services_used": False,
              "source_root": str(source), "checks": [],
              "operator_source_paths": {name: SOURCE_PATHS.get(name, name) for name in parameters["source_files"]},
              "claims": parameters["claims"]}
    started = time.monotonic()
    service = None
    temporary = tempfile.TemporaryDirectory(prefix="hia-native-root-coin-", dir=output)
    journal = (output/"tool_calls.jsonl").open("xb")

    def record(event):
        journal.write((json.dumps(event, sort_keys=True) + "\n").encode())
        journal.flush()
        os.fsync(journal.fileno())

    def admit(session, document, *, format="core-json"):
        candidate = session.import_program(document, format=format)
        checked = session.verify(candidate)
        require(all(row["status"] == "proved" for row in checked["checks"]), "Core admission not proved")
        build = session.emit(candidate, receipts=[checked["verification_receipt"]])
        encoding = session.encoding(candidate, build)
        require(all(row["status"] == "proved" for row in encoding["checks"]), "encoding check not proved")
        return {"candidate": candidate, "build": build, "receipts": [checked["verification_receipt"], encoding["verification_receipt"]],
                "core_checks": checked["checks"], "encoding_checks": encoding["checks"]}

    try:
        service = HIAAgentService(Path(temporary.name)/"state", artifact_roots=(temporary.name,))
        client = ToolClient(service.call, validate=True, journal=record)
        session = Session(client, prefix="native-root-coin/parameterized")
        session.freeze(workload, budget={"max_candidates": 8, "max_total_wall_ms": 60000})
        image = admit(session, (module/"root_coin.hepta").read_text(), format="hia-asm.v2")
        core_candidate = session.import_program(json.loads((module/"root_coin.core.hepta").read_bytes()))
        require(core_candidate["sha256"] == image["candidate"]["sha256"], "Core JSON and HIA assembly disagree")
        evaluation = session.evaluate(image["build"], image["build"], receipts=image["receipts"])
        require(evaluation["outcome"] == "unchanged" and evaluation["planned_workload_complete"] and evaluation["termination_confirmed"], "frozen native boundary evaluation incomplete")
        (output/"root_coin.so").write_bytes(session.read(image["build"]["native_artifact"]))
        measurements = session.read_json(evaluation["measurements"])
        write_json(output/"boundary_measurements.json", measurements)
        target = "native-root-coin/operator"
        adopted = client.result("hia_adopt", session.arguments(target_slot=target, expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=image["build"]["native_artifact"], evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=image["receipts"]))
        binding = {"profile": "root_coin_u32_v1", "parameters_sha256": report["parameters_sha256"], "adoption": adopted["current"], "root_policy_sha256": parameters["source_policy_sha256"]}
        owner = service.owned_slot_leases("native-root-coin/operator-boot", binding)
        owner.acquire("operator", target, expected_generation=adopted["current"]["generation"], expected_artifact=adopted["active_artifact"])
        native_rows = []
        for index, case in enumerate(workload["cases"]):
            request = {"phase": "owned-invoke-intent", "request": f"boundary/{index}", "arguments": case["arguments"]}
            record(request)
            result = owner.invoke("operator", request["request"], "root_action", case["arguments"])
            require(result["values"] == case["expected"]["values"] and result["termination_confirmed"] is True, "owned native result differs at boundary")
            native_rows.append({"arguments": case["arguments"], "expected": case["expected"], "result": result})
            record({"phase": "owned-invoke-response", "request": request["request"], "result": result})
        restore = []
        for index, threshold in enumerate((0, k, 0)):
            result = owner.invoke("operator", f"argument-restore/{index}", "root_action", [0, threshold])
            require(result["values"] == ([1] if threshold else [4]), "control argument restoration failed")
            restore.append({"threshold": threshold, "result": result})
        require(owner.release("operator")["released"], "owned lease did not release")
        require(owner.close()["closed"], "owned session did not close")
        rollback = client.result("hia_rollback", session.arguments(target_slot=target, expected_current=adopted["current"], retained_generation="0", reason="qualification restores the retained operator generation"))
        require(rollback["current"] == {"generation": "0", "epoch": "2"}, "slot rollback did not advance epoch")
        require(rollback["active_artifact"] == image["build"]["native_artifact"], "retained operator artifact changed")
        restored_owner = service.owned_slot_leases("native-root-coin/restored-boot", {**binding, "adoption": rollback["current"], "restored_threshold": 0})
        restored_owner.acquire("operator", target, expected_generation="0", expected_artifact=rollback["active_artifact"])
        restored_result = restored_owner.invoke("operator", "fresh-after-slot-rollback", "root_action", [0, 0])
        require(restored_result["values"] == [4] and restored_owner.close()["closed"], "fresh post-rollback admission failed")
        stale = client.call("hia_rollback", session.arguments(target_slot=target, expected_current=adopted["current"], retained_generation="0", reason="must reject stale epoch"), expected_status="rejected")
        report["parameterized_operator"] = {"image": image, "evaluation": evaluation, "adoption": adopted, "native_rows": native_rows, "control_argument_restore": restore, "slot_rollback": rollback, "post_rollback_result": restored_result, "stale_rollback": stale, "slot_rollback_is_same_operator_image": True, "control_argument_restore_is_not_atomic_policy_publication": True}

        # A changed policy cannot be smuggled through an equivalence-only gate.
        negative = Session(client, prefix="native-root-coin/constant-edit-refusal")
        negative_workload = {"schema": "hepta.hia.agent.workload.v1", "cases": [{"function": "root_action", "arguments": [draw], "expected": {"status": "returned", "values": [4]}} for draw in parameters["qualification_draws"]], "warmup_iterations": 0, "repetitions": 1}
        negative.freeze(negative_workload, budget={"max_candidates": 4, "max_total_wall_ms": 60000})
        baseline = admit(negative, json.loads((module/"baseline_k0.core.hepta").read_bytes()))
        candidate = admit(negative, json.loads((module/"constant_k32.core.hepta").read_bytes()))
        (output/"baseline_k0.so").write_bytes(negative.read(baseline["build"]["native_artifact"]))
        (output/"constant_k32.so").write_bytes(negative.read(candidate["build"]["native_artifact"]))
        changed = negative.evaluate(baseline["build"], candidate["build"], receipts=candidate["receipts"])
        require(changed["outcome"] == "incorrect", "behavior-changing constant edit unexpectedly accepted")
        rejected = client.call("hia_adopt", negative.arguments(target_slot="native-root-coin/constant-edit", expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=candidate["build"]["native_artifact"], evaluation_receipt=changed["evaluation_receipt"], verification_receipts=candidate["receipts"]), expected_status="rejected")
        require(rejected["error"]["code"] == "E_HIA_EVALUATION_REQUIRED", "constant edit rejected for an unexpected reason")
        require(service.inspect_slot("native-root-coin/constant-edit")["active_artifact"] is None, "rejected candidate changed slot state")
        write_json(output/"constant_edit_measurements.json", negative.read_json(changed["measurements"]))
        report["constant_edit_refusal"] = {"baseline": baseline, "candidate": candidate, "evaluation": changed, "adoption": rejected}
        report.update(status="passed", installation=service.identities, tool_call_count=len(client.records), native_boundary_calls=len(native_rows), active_leases=service.store.db.execute("SELECT COUNT(*) FROM leases WHERE active=1").fetchone()[0])
        require(report["active_leases"] == 0, "qualification leaked a lease")
    except BaseException as error:
        report.update(status="failed", error_type=type(error).__name__, error=str(error), traceback=traceback.format_exc())
        raise
    finally:
        report["elapsed_seconds"] = time.monotonic()-started
        write_json(output/"RESULT.json", report)
        if service is not None:
            service.close()
        journal.close()
        temporary.cleanup()
        print(json.dumps({"status": report["status"], "output": str(output), "seconds": report["elapsed_seconds"]}), flush=True)

if __name__ == "__main__":
    main()
